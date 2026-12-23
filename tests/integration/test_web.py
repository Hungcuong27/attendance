import pytest
from fastapi.testclient import TestClient

from attendance.config import get_settings
from attendance.main import create_app


@pytest.mark.parametrize(("env", "status"), [("local", 200), ("production", 404)])
def test_page_is_hidden_in_production(monkeypatch: pytest.MonkeyPatch, env, status):
    monkeypatch.setenv("APP_ENV", env)
    get_settings.cache_clear()
    assert TestClient(create_app()).get("/").status_code == status
