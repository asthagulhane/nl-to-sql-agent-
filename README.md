# QueryMind — Governed Analytics Agent

QueryMind is a FastAPI application that converts natural-language analytics questions into bounded, read-only SQL. Generated SQL is treated as an untrusted proposal: the application authenticates the caller, applies role-aware controls, validates the query, executes it against a read-only SQLite connection, limits returned rows, masks restricted values, and records audit events.

> **Status:** software-engineering portfolio project. The current implementation uses SQLite and process-local rate limiting; it is not yet a multi-tenant production service.

## Request lifecycle

1. Authenticate the caller using server-configured API keys and map the key to a role.
2. Validate the question and apply request rate limits.
3. Retrieve relevant schema context and approved semantic definitions.
4. Generate a SQLite read query through the configured Groq model.
5. Validate the SQL candidate and apply role-aware database authorization.
6. Execute through a read-only connection with a timeout and bounded result fetch.
7. Mask restricted values, return structured results, and append an audit event.

## Engineering capabilities

- FastAPI API and browser UI
- API-key authentication with viewer / analyst / admin role mapping
- Per-process request rate limiting
- Read-only SQLite connections and database authorizer
- SQL candidate validation and bounded execution
- Query timeout and maximum result-row controls
- Role-aware result masking
- FAISS + sentence-transformers schema retrieval (lazy-loaded)
- LLM-assisted SQL correction for eligible execution failures
- JSONL audit trail and security-event feed
- Pytest API and security tests
- Allowlisted multi-domain demo data packs for HR, retail, finance, and customer operations
- Domain-aware business glossary with approved definitions and synonym matching
- Evidence-backed decision briefs computed from authorized, masked query results
- Lightweight automatic category/metric charts in the React workspace
- Bounded Isolation Forest anomaly screening with minimum-sample and truncation caveats
- Multi-domain SQL result-equivalence regression cases
- Deterministic synthetic retail analytics data pack (customers, orders, products, support, sessions)
- Configurable SQLite database path via `QUERYMIND_DATABASE_PATH`
- GitHub Actions workflow and Docker packaging

## Architecture

```text
Browser / API client
        |
        v
FastAPI routes
        |
        +--> API-key authentication --> Role mapping
        +--> Request validation + rate limiting
        |
        v
Query orchestration
        |
        +--> Schema retrieval (FAISS / embeddings)
        +--> Semantic definitions
        +--> Groq SQL generation / correction
        |
        v
SQL validation + governance
        |
        +--> Read-only SQLite connection
        +--> Database authorizer
        +--> Query timeout + row cap
        |
        v
Result masking --> Evidence-backed decision brief
        |
        +--> Bounded anomaly screening (Isolation Forest)
        |
        v
      JSON response
        |
        +--> Audit log / security events
```

## Technology

- Python 3.11, FastAPI, SQLite
- Groq model API
- FAISS, sentence-transformers
- React 19, TypeScript, Vite and responsive CSS
- pytest, GitHub Actions, Docker

## Run locally

Run commands from the repository root.

1. Create the local environment file:

   ```powershell
   Copy-Item app/.env.example app/.env
   ```

2. Edit `app/.env` with your Groq API key and separate long random API keys for the roles you want to use. Never commit or share this file.

3. Install dependencies:

   ```powershell
   python -m pip install -r app/requirements.txt
   ```

4. Run tests:

   ```powershell
   python -m pytest -q app/tests
   ```

5. Start the API:

   ```powershell
   python -m uvicorn app.main:app --host 127.0.0.1 --port 8010 --env-file app/.env
   ```

6. To serve the React dashboard from FastAPI locally, run `cd frontend; npm install; npm run build:api; cd ..` before starting the API. This builds the app and copies it into `app/frontend_dist`; otherwise `/ui` falls back to the legacy HTML interface. For hot reload, run the API in one terminal and `cd frontend; npm run dev` in another, then open [http://127.0.0.1:5173](http://127.0.0.1:5173). Vite proxies API requests to port 8000. Open [http://127.0.0.1:8010/ui](http://127.0.0.1:8010/ui) when using the built dashboard. The Docker image builds the React frontend and seeds all four demo databases automatically. The liveness endpoint is [http://127.0.0.1:8010/health](http://127.0.0.1:8010/health); dependency readiness is [http://127.0.0.1:8010/ready](http://127.0.0.1:8010/ready).

### Example PowerShell API request

```powershell
$headers = @{ "X-API-Key" = "YOUR_VIEWER_API_KEY" }
$body = @{ question = "Show employee names" } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8010/query -Headers $headers -ContentType "application/json" -Body $body
```

## Excel and BI export

The authenticated `POST /query` endpoint supports JSON (default) and CSV output. Use `?format=csv` to download the same governed query results as an Excel-friendly UTF-8 CSV:

```powershell
$headers = @{ "X-API-Key" = $env:QUERYMIND_VIEWER_API_KEY }
$body = @{ question = "Show monthly revenue by region" } | ConvertTo-Json
Invoke-WebRequest -Method Post -Uri "http://127.0.0.1:8010/query?format=csv" -Headers $headers -ContentType "application/json" -Body $body -OutFile "querymind-results.csv"
```

CSV export uses the same authenticated query pipeline, role-based database authorization, result masking, row cap, and audit event as JSON output. Spreadsheet formula-like text is escaped to reduce CSV formula-injection risk. The export is a practical Excel/Power BI/Tableau ingestion path; it is not a native connector or scheduled BI refresh integration.

## Real-world retail analytics demo

Generate a reproducible synthetic retail database and point QueryMind at it:

```powershell
python app/demo/seed_retail_demo.py
$env:QUERYMIND_DATABASE_PATH = (Resolve-Path app/demo/retail_analytics.db).Path
python -m uvicorn app.main:app --host 127.0.0.1 --port 8010 --env-file app/.env
```

The dataset contains customers, products, orders, order items, support tickets, and web sessions, plus governed KPI views for order revenue, customer lifecycle, product performance, channel conversion, and support quality. It is synthetic and intended for engineering demonstrations. Example business use cases include monthly revenue, product margin, repeat purchase, inactive-customer analysis, channel conversion, and support quality. See [the retail demo guide](app/demo/README.md) for sample questions and a Power BI / Tableau workflow. Native BI connectors and scheduled refresh are not implemented yet.

## Docker

Build and run:

```bash
docker build -t querymind .
docker run --rm -p 8000:8000 --env-file app/.env querymind
```

The image runs as a non-root user. Review the Dockerfile and [SECURITY.md](SECURITY.md) before exposing the service.

## Verification

Run `python -m pytest -q app/tests` locally. GitHub Actions is intended to run the same suite on pushes and pull requests. Passing tests do not, by themselves, establish production readiness or load capacity.

## Security boundaries and future work

See [SECURITY.md](SECURITY.md). Before production use, the project needs deployment-grade secret management, HTTPS, shared rate limiting across workers, persistent/shared security-event storage, monitoring, backup and recovery, and load testing. The sample database and local configuration are for development and demonstration.


## Multi-domain demo datasets

QueryMind supports a server-side allowlist of demo datasets. The browser sends a dataset ID; it never supplies a database path. The API resolves IDs to known files and executes through the existing read-only SQLite connection and role-based authorizer.

Generate the synthetic domain databases from the repository root:

```powershell
python app/demo/seed_domain_demos.py
python app/demo/seed_retail_demo.py
```

This creates HR, finance, customer-operations, and retail demo databases under `app/demo/`. The records are deterministic synthetic data and contain no real people or customer records. The original `app/sample.db` remains untouched for legacy API requests that omit `dataset_id`.

The UI lists only datasets whose database files exist. If the generators have not been run, the corresponding domain will not appear in the selector.


Run the multi-domain LLM-backed regression suite after generating all four datasets:

```powershell
python app/regression/run_regression.py
```

The suite compares generated-query results with verified SQL results for HR, retail, finance and customer operations, and includes a role-based salary-access denial case. It uses your configured Groq credentials and is not part of offline CI.
