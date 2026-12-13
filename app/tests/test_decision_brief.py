from app.app.decision_brief import build_decision_brief


def test_decision_brief_summarizes_only_returned_values():
    brief = build_decision_brief(
        "Compare spend by department",
        [
            {"department": "Engineering", "spend": 1200.0, "transaction_date": "2026-01-01"},
            {"department": "Engineering", "spend": 1800.0, "transaction_date": "2026-02-01"},
            {"department": "Sales", "spend": 900.0, "transaction_date": "2026-02-01"},
        ],
        "Finance operations",
    )
    assert brief["status"] == "ready"
    assert "3 rows" in brief["summary"]
    assert any("spend: average" in item for item in brief["observations"])
    assert any("department" in item for item in brief["observations"])
    assert brief["source"]["dataset"] == "Finance operations"


def test_decision_brief_marks_truncated_results():
    brief = build_decision_brief("Show revenue", [{"revenue": 10}], "Retail", truncated=True)
    assert any("truncated" in item for item in brief["limitations"])


def test_decision_brief_handles_empty_results():
    brief = build_decision_brief("Show revenue", None, "Retail")
    assert brief["status"] == "no_data"
    assert brief["observations"] == []
