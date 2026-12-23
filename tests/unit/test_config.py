import pytest
from pydantic import ValidationError

from attendance.config import Settings, get_settings


def test_settings_read_environment():
    assert get_settings().app_env == "test"


def test_invalid_log_level_is_rejected(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("LOG_LEVEL", "LOUD")
    with pytest.raises(ValidationError):
        Settings()
