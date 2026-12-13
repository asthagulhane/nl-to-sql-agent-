import sqlite3

from app.app import datasets
from app.demo import seed_domain_demos, seed_retail_demo


def test_all_demo_seeders_create_expected_domain_databases(tmp_path, monkeypatch):
    monkeypatch.setattr(seed_domain_demos, "OUTPUT_DIR", tmp_path)
    monkeypatch.setattr(datasets, "DEMO_DIR", tmp_path)

    hr_counts = seed_domain_demos.build_hr()
    finance_counts = seed_domain_demos.build_finance()
    customer_counts = seed_domain_demos.build_customer_ops()
    retail_counts = seed_retail_demo.build_database(tmp_path / "retail_analytics.db")

    assert hr_counts["employees"] == 250
    assert finance_counts["transactions"] == 3000
    assert customer_counts["customers"] == 800
    assert retail_counts["orders"] == 5000

    available = datasets.list_available_datasets(tmp_path / "unused.db")
    assert {item["id"] for item in available} == {"hr", "retail", "finance", "customer_ops"}
    assert all("db_path" not in item for item in available)

    with sqlite3.connect(tmp_path / "hr_analytics.db") as connection:
        assert connection.execute("SELECT COUNT(*) FROM attendance").fetchone()[0] == 2000
    with sqlite3.connect(tmp_path / "finance_analytics.db") as connection:
        assert connection.execute("SELECT COUNT(*) FROM department_budgets").fetchone()[0] == 60
    with sqlite3.connect(tmp_path / "customer_ops.db") as connection:
        assert connection.execute("SELECT COUNT(*) FROM support_tickets").fetchone()[0] == 2200
    with sqlite3.connect(tmp_path / "retail_analytics.db") as connection:
        assert connection.execute("SELECT COUNT(*) FROM vw_order_revenue").fetchone()[0] > 0
