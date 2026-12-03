# QueryMind — Presentation and live-demo guide

## 60-second project pitch

QueryMind is a governed natural-language analytics agent. A user asks a business question in plain English; the service retrieves relevant database schema context, asks an LLM to propose SQL, validates that proposal, and executes it through a read-only SQLite connection with role-aware controls. The user can inspect the SQL, reasoning, result rows, and export governed results to CSV for Excel or downstream BI work.

The core engineering idea is that generated SQL is an untrusted proposal. The backend—not the model—enforces access and execution policy.

## Demo dataset

Generate the reproducible synthetic retail database:

```powershell
python app/demo/seed_retail_demo.py
```

The generator creates 600 customers, 60 products, 5,000 orders, at least one order item per order, 900 support tickets, and 8,000 web sessions. It also creates five semantic KPI views: order revenue, customer lifecycle, product performance, channel conversion, and support quality. These are synthetic demo records, not real customer data or company results.

## Run the complete local demo

From the repository root:

```powershell
Copy-Item app/.env.example app/.env
python -m pip install -r app/requirements.txt
python app/demo/seed_retail_demo.py
$env:QUERYMIND_DATABASE_PATH = (Resolve-Path app/demo/retail_analytics.db).Path
```

Add a valid Groq API key and distinct long random role keys to `app/.env`. Never commit that file.

Build and launch the dashboard:

```powershell
Set-Location frontend
npm install
npm run build
Set-Location ..
python -m uvicorn app.main:app --host 127.0.0.1 --port 8010 --env-file app/.env
```

Open `http://127.0.0.1:8010/ui`. The API health endpoint is `/health`; dependency readiness is `/ready`.

## Suggested live walkthrough

1. Open Command center. Show the backend status, readiness checks, and the API-key authentication panel.
2. Authenticate with a viewer or analyst key. Explain that the server maps the key to a role; the browser does not choose its own permissions.
3. Open Intelligence studio and ask: "Show monthly revenue by month for completed orders." Review the generated SQL, reasoning, confidence (when returned), and result table.
4. Export the results as CSV. Explain that the export follows the same authentication, masking, auditing, and row-limit pipeline as JSON.
5. Open Security center. Show the effective role and read-only/query/row-limit controls. Admin-only telemetry requires an admin key.
6. Open Observability and Evaluation Lab. Explain that these pages display backend data when available; an evaluation report is not fabricated when no report has been generated.

## Request lifecycle

```text
Natural-language question
  -> API-key authentication and role mapping
  -> input validation and rate limit
  -> schema retrieval + approved semantic context
  -> LLM proposes SQL
  -> SQL validation and SQLite authorizer
  -> read-only execution, timeout and row cap
  -> role-aware masking
  -> JSON or Excel-friendly CSV response
  -> audit event and operational telemetry
```

## Current implementation vs. future work

Implemented in this portfolio MVP: FastAPI API, React/TypeScript dashboard, API-key role mapping, read-only SQLite execution, SQL safety controls, row limits, result masking, schema retrieval, LLM SQL generation/correction, audit/security endpoints, readiness checks, deterministic retail demo data, semantic views, CSV export, tests, Docker packaging, and GitHub Actions.

Not yet represented as completed: production multi-tenant isolation, distributed rate limiting, PostgreSQL execution adapter, native Power BI/Tableau connector, scheduled BI refresh, production deployment, external monitoring, and independent penetration/load testing. The dashboard includes clearly labelled workspaces for capabilities that are planned or data-dependent; do not present those as shipped features.

## Test and source links

- Run backend tests: `python -m pytest -q app/tests`
- Build frontend: `cd frontend; npm run build`
- Repository: https://github.com/asthagulhane/nl-to-sql-agent-
- Working branch: https://github.com/asthagulhane/nl-to-sql-agent-/tree/feature/querymind-enterprise-frontend
- CI: https://github.com/asthagulhane/nl-to-sql-agent-/actions

Describe this as a production-oriented engineering MVP / hackathon demo, not as a deployed, enterprise-certified production service.
