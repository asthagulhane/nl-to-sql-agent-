import sqlite3

from app.demo.seed_retail_demo import build_database
from app.app.llm_service import get_schema


def test_retail_demo_generator_creates_reproducible_analytics_schema(tmp_path):
    database_path = tmp_path / "retail_demo.db"
    counts = build_database(database_path)

    assert counts["customers"] == 600
    assert counts["products"] == 60
    assert counts["orders"] == 5000
    assert counts["support_tickets"] == 900
    assert counts["web_sessions"] == 8000
    assert counts["order_items"] >= counts["orders"]

    connection = sqlite3.connect(database_path)
    try:
        violations = connection.execute("PRAGMA foreign_key_check").fetchall()
        assert violations == []

        views = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'view'"
            )
        }
        assert views == {
            "vw_order_revenue",
            "vw_customer_lifecycle",
            "vw_product_performance",
            "vw_channel_conversion",
            "vw_support_quality",
        }

        assert connection.execute(
            "SELECT COUNT(*) FROM vw_customer_lifecycle"
        ).fetchone()[0] == 600
        assert connection.execute(
            "SELECT COUNT(*) FROM vw_product_performance"
        ).fetchone()[0] > 0

        schema = get_schema(str(database_path))
        assert "View 'vw_order_revenue'" in schema
        assert "View 'vw_customer_lifecycle'" in schema
        assert "View 'vw_product_performance'" in schema
        assert "View 'vw_channel_conversion'" in schema
        assert "View 'vw_support_quality'" in schema
        revenue = connection.execute(
            """
            SELECT ROUND(SUM(oi.quantity * oi.unit_price *
                (1 - oi.discount_pct)), 2)
            FROM orders AS o
            JOIN order_items AS oi ON oi.order_id = o.order_id
            WHERE o.status = 'completed'
            """
        ).fetchone()[0]
        assert revenue > 0
    finally:
        connection.close()
