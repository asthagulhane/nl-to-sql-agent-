from pathlib import Path

import pytest

from app.app import datasets


def test_hr_dataset_resolves_to_allowlisted_demo_database(tmp_path, monkeypatch):
    monkeypatch.setattr(datasets, "DEMO_DIR", tmp_path)
    hr_database = tmp_path / "hr_analytics.db"
    hr_database.touch()
    dataset = datasets.resolve_dataset("hr", "unused-default.db")
    assert dataset["domain"] == "hr"
    assert dataset["db_path"] == str(hr_database.resolve())
    assert "salary" not in dataset


def test_legacy_request_keeps_operator_configured_database(tmp_path):
    configured = tmp_path / "operator-selected.db"
    configured.touch()
    dataset = datasets.resolve_dataset(None, configured)
    assert dataset["id"] == "configured"
    assert dataset["db_path"] == str(configured.resolve())


def test_unknown_dataset_is_rejected():
    with pytest.raises(ValueError, match="Unknown dataset"):
        datasets.resolve_dataset("../../secrets", "sample.db")


def test_missing_demo_dataset_is_not_listed(tmp_path, monkeypatch):
    monkeypatch.setattr(datasets, "DEMO_DIR", tmp_path)
    available = datasets.list_available_datasets(tmp_path / "missing.db")
    assert available == []
    assert all("db_path" not in item for item in available)


def test_available_catalog_never_exposes_filesystem_paths(tmp_path, monkeypatch):
    monkeypatch.setattr(datasets, "DEMO_DIR", tmp_path)
    (tmp_path / "hr_analytics.db").touch()
    available = datasets.list_available_datasets(tmp_path / "unused.db")
    assert [item["id"] for item in available] == ["hr"]
    assert all("db_path" not in item for item in available)
