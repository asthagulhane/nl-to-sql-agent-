import sqlite3

from app.demo.seed_retail_demo import build_database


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
