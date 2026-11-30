import pytest
from backend.app.config import settings
import backend.app.services.notify_engine as notify_engine


@pytest.fixture(autouse=True)
def configure_test_environment(monkeypatch):
    """Ensure all test suites execute with mock comms provider and reset notify instance."""
    monkeypatch.setattr(settings, "COMMS_PROVIDER", "mock")
    monkeypatch.setattr(notify_engine, "_provider_instance", None)
    yield
    monkeypatch.setattr(notify_engine, "_provider_instance", None)
