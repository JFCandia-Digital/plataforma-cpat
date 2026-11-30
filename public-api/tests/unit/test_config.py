import pytest
from pydantic import ValidationError

from public_api.core.config import Settings
from tests.conftest import make_settings

DB_VARS = {
    "HOST": "db.local",
    "USER": "cpat_public_api",
    "PASS": "secreto",
    "DATABASE": "cpat_devel",
}


def test_reads_public_api_db_vars(monkeypatch: pytest.MonkeyPatch) -> None:
    for name, value in DB_VARS.items():
        monkeypatch.setenv(f"PUBLIC_API_DB_{name}", value)

    settings = Settings()  # type: ignore[call-arg]

    assert settings.db_host == "db.local"
    assert settings.db_user == "cpat_public_api"
    assert settings.db_pass.get_secret_value() == "secreto"
    assert settings.db_port == 5432


def test_public_api_db_vars_are_required() -> None:
    with pytest.raises(ValidationError):
        Settings()  # type: ignore[call-arg]


def test_backend_db_vars_are_not_used(monkeypatch: pytest.MonkeyPatch) -> None:
    for name, value in DB_VARS.items():
        monkeypatch.setenv(f"DB_{name}", value)

    with pytest.raises(ValidationError):
        Settings()  # type: ignore[call-arg]


def test_environment_and_time_zone_have_no_prefix(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "cert")
    monkeypatch.setenv("TIME_ZONE", "UTC")

    settings = make_settings()

    assert settings.environment == "cert"
    assert settings.time_zone == "UTC"


def test_invalid_time_zone_is_rejected() -> None:
    with pytest.raises(ValidationError, match="zona horaria"):
        make_settings(time_zone="America/Atlantida")


def test_secret_is_not_shown() -> None:
    assert "test" not in repr(make_settings().db_pass)
