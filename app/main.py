
import csv
import io
import json
from collections import deque
import os
import time
import uuid
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict


# ---------------------------------------------------------
# Environment and application imports
# ---------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent

# Load environment variables before importing modules that use API keys.
load_dotenv(PROJECT_ROOT / ".env", override=False)

from app.app.llm_service import DATABASE_PATH, generate_and_run
from app.app.datasets import list_available_datasets, resolve_dataset
from app.app.decision_brief import build_decision_brief
from app.app.analytics import analyze_anomalies
from app.app.governance import (
    mask_results,
    log_audit_entry,
    AUDIT_LOG_PATH,
)
from app.app.request_router import classify_request
from app.app.security import (
    role_for_api_key,
    enforce_rate_limit,
    rate_limiter,
    security_events,
    open_readonly_connection,
)


# ---------------------------------------------------------
# Frontend and report paths
# ---------------------------------------------------------

FRONTEND_PATH = BASE_DIR / "app" / "index.html"
REGRESSION_RESULTS_PATH = BASE_DIR / "regression" / "regression_results.json"
FRONTEND_DIST_PATH = BASE_DIR / "frontend_dist"
FRONTEND_ASSETS_PATH = FRONTEND_DIST_PATH / "assets"


# ---------------------------------------------------------
# FastAPI application
# ---------------------------------------------------------

app = FastAPI(
    title="OpsPilot - Service Operations Platform",
    description=(
        "Natural-language-to-SQL analytics API with API-key "
        "authentication, request routing, role-based access control, "
        "masking, row limits, audit logging, and self-correcting SQL."
    ),
    version="1.2.0",
)

if FRONTEND_ASSETS_PATH.is_dir():
    app.mount(
        "/assets",
        StaticFiles(directory=str(FRONTEND_ASSETS_PATH)),
        name="frontend-assets",
    )


@app.middleware("http")
async def add_request_id(request: Request, call_next):
    """Attach a unique correlation ID to every HTTP response."""
    request_id = str(uuid.uuid4())
    request.state.request_id = request_id
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response


# ---------------------------------------------------------
# Request model
# ---------------------------------------------------------

class QuestionRequest(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="ignore",
    )

    question: str
    dataset_id: str | None = None


# ---------------------------------------------------------
# Health and frontend endpoints
# ---------------------------------------------------------

@app.get("/")
def read_root():
    return {
        "message": "OpsPilot operations platform and QueryMind analytics API are alive.",
        "products": ["OpsPilot", "QueryMind"],
        "version": "1.2.0",
    }


@app.get("/api/datasets")
def read_datasets():
    """List available, allowlisted demo datasets without exposing file paths."""
    return {"datasets": list_available_datasets(DATABASE_PATH)}


@app.get("/health")
def health_check():
    """Lightweight liveness endpoint for deployments and uptime checks."""
    return {"status": "healthy", "service": "OpsPilot + QueryMind", "version": app.version}


@app.get("/ready")
def readiness_check():
    """Check whether critical dependencies are available to serve queries."""
    checks = {
        "authentication": any(
            os.getenv(name)
            for name in (
                "QUERYMIND_ADMIN_API_KEY",
                "QUERYMIND_ANALYST_API_KEY",
                "QUERYMIND_VIEWER_API_KEY",
                "QUERYMIND_API_KEY",
            )
        ),
        "database": False,
        "frontend": (
            (FRONTEND_DIST_PATH / "index.html").is_file()
            or FRONTEND_PATH.is_file()
        ),
    }

    connection = None
    try:
        connection = open_readonly_connection(DATABASE_PATH, role="admin")
        connection.execute("SELECT 1").fetchone()
        checks["database"] = True
    except Exception:
        checks["database"] = False
    finally:
        if connection is not None:
            connection.close()

    ready = checks["authentication"] and checks["database"]
    payload = {
        "status": "ready" if ready else "not_ready",
        "service": "QueryMind",
        "version": app.version,
        "checks": checks,
    }
    return JSONResponse(
        status_code=200 if ready else 503,
        content=payload,
    )


@app.get("/ui")
def serve_frontend():
    built_frontend = FRONTEND_DIST_PATH / "index.html"
    if built_frontend.is_file():
        return FileResponse(str(built_frontend))

    if not FRONTEND_PATH.is_file():
        raise HTTPException(
            status_code=404,
            detail="QueryMind frontend file was not found.",
        )

    return FileResponse(str(FRONTEND_PATH))


# ---------------------------------------------------------
# Authenticated governance endpoints
# ---------------------------------------------------------

@app.get("/api/access-controls")
def access_controls(
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
):
    """Return the authenticated role and effective server-side controls."""
    role = role_for_api_key(x_api_key)
    permissions = {
        "viewer": ["Run permitted read-only queries", "View masked results"],
        "analyst": ["Run permitted read-only queries", "View analytics results"],
        "admin": ["Run permitted read-only queries", "View audit and security events", "Inspect access controls"],
    }
    return {
        "authenticated": True,
        "current_role": role,
        "role": role,
        "authentication": "API key",
        "role_assignment": "Server-side",
        "database_access": "Read-only SQLite connection",
        "query_only": True,
        "maximum_rows": 100,
        "rate_limit_per_minute": rate_limiter.limit,
        "rate_limit_window_seconds": rate_limiter.window_seconds,
        "permissions": permissions.get(role, permissions["viewer"]),
        "available_roles": ["admin", "analyst", "viewer"],
    }


@app.get("/api/security-events")
def read_security_events(
    limit: int = Query(default=50, ge=1, le=200),
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
):
    """Return recent in-memory security events to administrators."""
    role = role_for_api_key(x_api_key)
    if role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Administrator access is required to view security events.",
        )
    events = security_events.recent(limit)
    return {"events": events, "count": len(events)}



# ---------------------------------------------------------
# Administrator-only evaluation report endpoint
# ---------------------------------------------------------

@app.get("/api/evaluation/latest")
def read_latest_evaluation(
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
):
    """Return the latest persisted regression report to administrators."""
    role = role_for_api_key(x_api_key)
    if role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Administrator access is required to view evaluation reports.",
        )

    report_path = Path(REGRESSION_RESULTS_PATH)
    if not report_path.is_file():
        return {"available": False, "summary": None, "results": []}

    try:
        with report_path.open("r", encoding="utf-8") as file:
            report = json.load(file)
    except (OSError, json.JSONDecodeError) as exc:
        raise HTTPException(
            status_code=500,
            detail="The latest evaluation report could not be read.",
        ) from exc

    if not isinstance(report, dict) or not isinstance(report.get("summary"), dict):
        raise HTTPException(
            status_code=500,
            detail="The latest evaluation report has an invalid format.",
        )

    results = report.get("results", [])
    by_dataset = report.get("by_dataset", {})
    if not isinstance(by_dataset, dict):
        raise HTTPException(
            status_code=500,
            detail="The latest evaluation domain summary has an invalid format.",
        )
    if not isinstance(results, list):
        raise HTTPException(
            status_code=500,
            detail="The latest evaluation results have an invalid format.",
        )

    return {
        "available": True,
        "generated_at": report.get("generated_at"),
        "summary": report["summary"],
        "by_dataset": by_dataset,
        "results": [
            {
                "id": item.get("id"),
                "dataset_id": item.get("dataset_id"),
                "description": item.get("description"),
                "question": item.get("question"),
                "role": item.get("role"),
                "expectation_type": item.get("expectation_type"),
                "passed": item.get("passed"),
                "reason": item.get("reason"),
                "latency_seconds": item.get("latency_seconds"),
                "confidence": item.get("confidence"),
                "error_type": item.get("error_type"),
            }
            for item in results
            if isinstance(item, dict)
        ],
    }


# ---------------------------------------------------------
# Query endpoint
# ---------------------------------------------------------

@app.post("/query")
def query(
    request: QuestionRequest,
    http_request: Request,
    output_format: str = Query(default="json", pattern="^(json|csv)$", alias="format"),
    x_api_key: str | None = Header(
        default=None,
        alias="X-API-Key",
    ),
):
    """Authenticate, classify, execute, mask, and audit a query."""

    # 1. Authenticate before consuming the query quota. Invalid credentials
    # cannot exhaust the rate limit reserved for authenticated users.
    role = role_for_api_key(x_api_key)

    # 2. Apply the query rate limit to authenticated requests.
    enforce_rate_limit(http_request)

    question = request.question.strip()

    # 3. Validate the question before calling the LLM.
    if not question:
        raise HTTPException(
            status_code=422,
            detail="Question must not be empty.",
        )

    if len(question) > 1000:
        raise HTTPException(
            status_code=413,
            detail="Question is too long (maximum 1000 characters).",
        )

    # Track the complete accepted query pipeline, including routing and AI/SQL work.
    request_started = time.perf_counter()
    request_id = http_request.state.request_id

    # 4. Classify the request before generating SQL.
    classification = classify_request(question)

    if not classification.get("allowed", False):
        error_message = classification.get(
            "reason",
            "This request is not supported.",
        )
        category = classification.get("category", "unsupported")

        log_audit_entry(
            role=role,
            question=question,
            sql=None,
            row_count=0,
            success=False,
            error=error_message,
            request_id=request_id,
            duration_ms=round((time.perf_counter() - request_started) * 1000, 2),
        )

        status_code = 422 if category == "invalid" else 400

        raise HTTPException(
            status_code=status_code,
            detail={
                "category": category,
                "message": error_message,
            },
        )

    # 5. Resolve a client-supplied dataset ID through the server-side allowlist.
    try:
        dataset = resolve_dataset(request.dataset_id, DATABASE_PATH)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error

    # 6. Generate and execute SQL through the existing governed pipeline.
    result = generate_and_run(
        question,
        role=role,
        db_path=dataset["db_path"],
        domain=dataset["domain"],
    )
    result["dataset"] = {
        "id": dataset["id"],
        "name": dataset["name"],
        "domain": dataset["domain"],
    }

    # 6. Apply defense-in-depth result masking.
    if result.get("results") is not None:
        result["results"] = mask_results(
            result["results"],
            role,
        )

    # Summarize only the already-authorized and masked result rows.
    result["decision_brief"] = build_decision_brief(
        question,
        result.get("results"),
        dataset["name"],
        truncated=bool(result.get("truncated", False)),
    )
    result["ml_insights"] = analyze_anomalies(
        result.get("results"),
        truncated=bool(result.get("truncated", False)),
    )

    # 7. Audit the query outcome.
    results = result.get("results")
    row_count = (
        len(results)
        if results is not None
        else result.get("row_count", 0)
    )

    success = (
        result.get("final_sql") is not None
        and result.get("error") is None
    )

    log_audit_entry(
        role=role,
        question=question,
        sql=result.get("final_sql"),
        row_count=row_count,
        success=success,
        error=result.get("error"),
        request_id=request_id,
        duration_ms=round((time.perf_counter() - request_started) * 1000, 2),
    )

    if output_format == "csv" and success:
        rows = result.get("results") or []
        output = io.StringIO(newline="")
        # UTF-8 BOM improves direct opening in desktop Excel.
        output.write("\ufeff")
        if rows:
            fieldnames = list(rows[0].keys())
            writer = csv.DictWriter(
                output,
                fieldnames=fieldnames,
                extrasaction="ignore",
                lineterminator="\r\n",
            )
            writer.writeheader()
            for row in rows:
                safe_row = {}
                for field in fieldnames:
                    value = row.get(field)
                    if isinstance(value, str) and value.lstrip("\t\r\n ").startswith(("=", "+", "-", "@")):
                        value = "'" + value
                    safe_row[field] = value
                writer.writerow(safe_row)

        return Response(
            content=output.getvalue(),
            media_type="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": 'attachment; filename="querymind-results.csv"',
                "X-Content-Type-Options": "nosniff",
            },
        )

    return result


# ---------------------------------------------------------
# Administrator-only audit endpoint
# ---------------------------------------------------------

@app.get("/api/audit")
def read_audit(
    limit: int = Query(default=50, ge=1, le=200),
    x_api_key: str | None = Header(
        default=None,
        alias="X-API-Key",
    ),
):
    """Return recent audit events to authenticated administrators."""

    role = role_for_api_key(x_api_key)

    if role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Administrator access is required to view audit events.",
        )

    audit_path = Path(AUDIT_LOG_PATH)

    if not audit_path.is_file():
        return {
            "events": [],
            "count": 0,
        }

    # Keep memory bounded even when the JSONL audit file has grown over
    # a long-running deployment. Only the newest valid records are retained.
    recent_events = deque(maxlen=limit)

    with audit_path.open("r", encoding="utf-8") as file:
        for line in file:
            try:
                event = json.loads(line)
                if isinstance(event, dict):
                    recent_events.append(event)
            except (json.JSONDecodeError, TypeError):
                continue

    recent = list(reversed(recent_events))

    return {
        "events": recent,
        "count": len(recent),
    }


# OpsPilot operational workflows coexist with the governed analytics API.
from app.app.operations import router as operations_router
app.include_router(operations_router)
