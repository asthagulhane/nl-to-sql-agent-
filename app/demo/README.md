# Retail analytics demo data

QueryMind includes a deterministic, synthetic retail dataset generator so the project can demonstrate business analytics beyond the starter employee table.

## Generate the dataset

From the repository root:

```powershell
python app/demo/seed_retail_demo.py
```

This rebuilds `app/demo/retail_analytics.db` with synthetic customers, products, orders, order items, support tickets, and web sessions. The generator uses a fixed seed so the dataset is reproducible. It contains no real customer records.

## Point QueryMind at the demo database

PowerShell:

```powershell
$env:QUERYMIND_DATABASE_PATH = (Resolve-Path app/demo/retail_analytics.db).Path
python -m uvicorn app.main:app --host 127.0.0.1 --port 8010 --env-file app/.env
```

Set `QUERYMIND_DATABASE_PATH` in the deployment environment when running in Docker or another host. Mount the generated database read-only into the container. QueryMind opens the configured SQLite database in read-only mode.

## Business questions to demonstrate

- Which regions generated the highest net revenue from completed orders?
- Show monthly revenue and order volume for the last 12 months.
- Which product categories have the highest gross margin?
- What are the top 10 products by units sold?
- Which customers have not placed an order in the last 90 days?
- Compare conversion rates by acquisition channel and device.
- Which support ticket categories have the lowest satisfaction scores?
- Compare repeat-customer revenue with first-time-customer revenue.

Revenue should be calculated from order-item quantity, unit price, and discount. For recognized revenue, filter to completed orders and make the status definition explicit. These are synthetic records for engineering demos, not a forecast or a representation of a real company.

## Suggested BI workflow

1. Run a governed QueryMind question and review the generated SQL and returned rows.
2. Export or retrieve the approved aggregate results through the API.
3. Build a Power BI or Tableau dashboard for revenue, margin, repeat purchase, and support quality.
4. Keep the raw synthetic database and any BI extracts clearly labelled as demo data.

A native Power BI/Tableau connector and scheduled refresh pipeline are separate integration work; this dataset generator does not claim those integrations already exist.
