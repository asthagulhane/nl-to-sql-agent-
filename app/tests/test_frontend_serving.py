from fastapi.testclient import TestClient

import app.main as main


def test_ui_serves_built_react_frontend_when_available(monkeypatch, tmp_path):
    frontend_dir = tmp_path / "frontend_dist"
    frontend_dir.mkdir()
    index_file = frontend_dir / "index.html"
    index_file.write_text(
        '<!doctype html><html><body><div id="root">QueryMind React</div></body></html>',
        encoding="utf-8",
    )
    monkeypatch.setattr(main, "FRONTEND_DIST_PATH", frontend_dir)

    response = TestClient(main.app).get("/ui")

    assert response.status_code == 200
    assert "QueryMind React" in response.text


def test_ui_falls_back_to_legacy_frontend_when_build_is_missing(monkeypatch, tmp_path):
    monkeypatch.setattr(main, "FRONTEND_DIST_PATH", tmp_path / "missing-dist")
    legacy_file = tmp_path / "legacy.html"
    legacy_file.write_text("<html>Legacy QueryMind</html>", encoding="utf-8")
    monkeypatch.setattr(main, "FRONTEND_PATH", legacy_file)

    response = TestClient(main.app).get("/ui")

    assert response.status_code == 200
    assert "Legacy QueryMind" in response.text
