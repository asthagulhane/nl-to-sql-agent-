"""Allowlisted dataset catalog for QueryMind.

Dataset identifiers are public labels, never filesystem paths supplied by clients.
All query execution still uses the existing read-only SQLite security boundary.
"""
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEMO_DIR = PROJECT_ROOT / "app" / "demo"

DATASET_SPECS = {
    "hr": {
        "name": "Workforce analytics",
        "domain": "hr",
        "description": "Employee, department and workforce information.",
        "filename": "hr_analytics.db",
        "tables": ["employees", "attendance", "performance_reviews"],
    },
    "retail": {
        "name": "Retail performance",
        "domain": "retail",
        "description": "Orders, products, customers and support operations.",
        "filename": "retail_analytics.db",
        "tables": ["customers", "products", "orders", "order_items", "support_tickets", "web_sessions", "vw_order_revenue", "vw_customer_lifecycle", "vw_product_performance", "vw_channel_conversion", "vw_support_quality"],
    },
    "finance": {
        "name": "Finance operations",
        "domain": "finance",
        "description": "Synthetic transactions, budgets and cost-centre performance.",
        "filename": "finance_analytics.db",
        "tables": ["transactions", "department_budgets"],
    },
    "customer_ops": {
        "name": "Customer operations",
        "domain": "customer_ops",
        "description": "Customer segments, support tickets and service quality.",
        "filename": "customer_ops.db",
        "tables": ["customers", "support_tickets"],
    },
}


def resolve_dataset(dataset_id: str | None, default_db_path: str | Path) -> dict[str, Any]:
    """Resolve a client dataset ID to a known, existing database file."""
    if dataset_id is None:
        configured_path = Path(default_db_path).resolve()
        configured_name = configured_path.name.lower()
        configured_domain = "retail" if configured_name == "retail_analytics.db" else "hr"
        return {
            "id": "configured",
            "name": "Configured database",
            "domain": configured_domain,
            "description": "The database configured by the server operator.",
            "db_path": str(configured_path),
            "tables": [],
        }

    key = dataset_id.strip().lower()
    if key not in DATASET_SPECS:
        raise ValueError("Unknown dataset. Choose one of the available datasets.")

    spec = DATASET_SPECS[key]
    db_path = DEMO_DIR / spec["filename"]
    db_path = db_path.resolve()

    if not db_path.is_file():
        raise FileNotFoundError(f"The {spec['name']} dataset has not been generated yet.")

    return {
        "id": key,
        "name": spec["name"],
        "domain": spec["domain"],
        "description": spec["description"],
        "db_path": str(db_path),
        "tables": list(spec["tables"]),
    }


def list_available_datasets(default_db_path: str | Path) -> list[dict[str, Any]]:
    """Return safe public metadata for datasets whose database files exist."""
    available = []
    for dataset_id in DATASET_SPECS:
        try:
            item = resolve_dataset(dataset_id, default_db_path)
        except (ValueError, FileNotFoundError):
            continue
        available.append({key: value for key, value in item.items() if key != "db_path"})
    return available
