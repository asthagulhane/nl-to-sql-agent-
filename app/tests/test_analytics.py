from app.app.analytics import analyze_anomalies


def test_anomaly_screening_flags_a_clear_numeric_outlier():
    rows = [{"department": "Operations", "monthly_cost": 100.0 + (index % 3)} for index in range(20)]
    rows[-1]["monthly_cost"] = 25000.0
    result = analyze_anomalies(rows)
    assert result["status"] == "signals_found"
    assert "monthly_cost" in result["columns_analyzed"]
    assert result["flagged_count"] >= 1
    assert "not proof" in result["caveat"]


def test_anomaly_screening_requires_enough_numeric_observations():
    result = analyze_anomalies([{"amount": 10.0}, {"amount": 11.0}])
    assert result["status"] == "insufficient_data"
    assert result["anomalies"] == []


def test_anomaly_screening_ignores_identifier_columns():
    rows = [{"record_id": index, "category": "A"} for index in range(20)]
    result = analyze_anomalies(rows)
    assert result["columns_analyzed"] == []
    assert result["status"] == "insufficient_data"


def test_anomaly_screening_discloses_truncated_result_sample():
    rows = [{"amount": 100.0 + (index % 4)} for index in range(20)]
    result = analyze_anomalies(rows, truncated=True)
    assert "truncated" in result["caveat"]
