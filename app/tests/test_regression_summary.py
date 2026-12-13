from app.regression.run_regression import summarize_by_dataset


def test_regression_summary_reports_pass_rate_per_domain():
    results = [
        {"dataset_id": "hr", "passed": True},
        {"dataset_id": "hr", "passed": False},
        {"dataset_id": "retail", "passed": True},
        {"dataset_id": "finance", "passed": True},
        {"dataset_id": "finance", "passed": True},
    ]
    summary = summarize_by_dataset(results)
    assert summary["hr"] == {"total": 2, "passed": 1, "failed": 1, "pass_rate": 50.0}
    assert summary["retail"]["pass_rate"] == 100.0
    assert summary["finance"]["pass_rate"] == 100.0
