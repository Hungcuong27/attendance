import pytest

from attendance.config import get_settings


@pytest.fixture(autouse=True)
def test_settings(monkeypatch: pytest.MonkeyPatch):
    """Environment variables win over .env, so tests never use local values."""
    values = {
        "APP_ENV": "test",
        "DATABASE_URL": "sqlite://",
        "ADMIN_API_KEY": "test-admin-key-0123456789",
        "WORKPLACE_LATITUDE": "21.0285",
        "WORKPLACE_LONGITUDE": "105.8542",
        "WORKPLACE_RADIUS_M": "150",
        "MAX_GPS_ERROR_M": "100",
        "DUPLICATE_MINUTES": "5",
        "MATCH_THRESHOLD": "0.3",
        "MATCH_THRESHOLD_MASKED": "0.4",
        "LIVENESS_THRESHOLD": "0.5",
        "LEARNING_MODE": "observe",
        "LEARNING_MIN_SCORE": "0.5",
        "LEARNING_MIN_LIVENESS": "0.9",
        "LEARNING_MAX_SIMILARITY": "0.8",
        "LEARNING_MAX_TEMPLATES": "10",
    }
    for name, value in values.items():
        monkeypatch.setenv(name, value)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
