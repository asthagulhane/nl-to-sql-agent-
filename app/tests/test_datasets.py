from pathlib import Path

import pytest

from app.app.datasets import list_available_datasets, resolve_dataset


def test_default_hr_dataset_resolves_to_configured_database():
    sample_database = Path(__file__).resolve().parents[1] / "sample.db"
    hr_database = Path(__file__).resolve().parents[1] / "demo" / "hr_analytics.db"
    hr_database.parent.mkdir(parents=True, exist_ok=True)
    hr_database.touch(exist_ok=True)
    dataset = resolve_dataset("hr", sample_database)
    assert dataset["domain"] == "hr"
    assert dataset["db_path"] == str(hr_database.resolve())
    assert "salary" not in dataset  # catalog metadata does not expose row data


def test_unknown_dataset_is_rejected():
    with pytest.raises(ValueError, match="Unknown dataset"):
        resolve_dataset("../../secrets", "sample.db")


def test_missing_demo_dataset_is_not_listed(tmp_path):
    datasets = list_available_datasets(tmp_path / "missing.db")
    assert datasets == []
    assert all("db_path" not in item for item in datasets)


def test_available_catalog_never_exposes_filesystem_paths():
    sample_database = Path(__file__).resolve().parents[1] / "sample.db"
    datasets = list_available_datasets(sample_database)
    assert datasets
    assert datasets[0]["id"] == "hr"
    assert all("db_path" not in item for item in datasets)
