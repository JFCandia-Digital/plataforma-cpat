import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from public_api.core.config import IDLE_TIMEOUT_ALB_S, Settings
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

    settings = Settings()

    assert settings.db_host == "db.local"
    assert settings.db_user == "cpat_public_api"
    assert settings.db_pass.get_secret_value() == "secreto"
    assert settings.db_port == 5432


def test_public_api_db_vars_are_required() -> None:
    with pytest.raises(ValidationError):
        Settings()


def test_backend_db_vars_are_not_used(monkeypatch: pytest.MonkeyPatch) -> None:
    for name, value in DB_VARS.items():
        monkeypatch.setenv(f"DB_{name}", value)

    with pytest.raises(ValidationError):
        Settings()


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


def test_force_https_on_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    for name, value in DB_VARS.items():
        monkeypatch.setenv(f"PUBLIC_API_DB_{name}", value)

    assert Settings().force_https is True
    monkeypatch.setenv("FORCE_HTTPS", "false")
    assert Settings().force_https is False


def test_cors_lists_are_comma_separated() -> None:
    settings = make_settings(cors_allowed_origins="https://a.cl, https://b.cl")

    assert settings.cors_allowed_origins == ["https://a.cl", "https://b.cl"]
    assert settings.cors_allowed_headers == ["Accept", "Accept-Language", "Content-Language", "X-Request-ID"]


def test_cors_lists_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PUBLIC_API_CORS_ALLOWED_ORIGINS", "https://web.postman.co,https://go.postman.co")
    monkeypatch.setenv("PUBLIC_API_CORS_ALLOWED_HEADERS", "*")

    settings = make_settings()

    assert settings.cors_allowed_origins == ["https://web.postman.co", "https://go.postman.co"]
    assert settings.cors_allowed_headers == ["*"]


def test_cors_wildcard_origin_is_rejected() -> None:
    with pytest.raises(ValidationError, match="orígenes"):
        make_settings(cors_allowed_origins="*")


@pytest.mark.parametrize(("environment", "valido"), [("local", True), ("test", True), ("production", False)])
def test_cors_wildcard_headers_only_in_development(environment: str, valido: bool) -> None:
    if valido:
        assert make_settings(environment=environment, cors_allowed_headers="*").cors_allowed_headers == ["*"]
    else:
        with pytest.raises(ValidationError, match="desarrollo"):
            make_settings(environment=environment, cors_allowed_headers="*")


def test_request_timeout_must_exceed_statement_timeout() -> None:
    with pytest.raises(ValidationError, match="REQUEST_TIMEOUT_S"):
        make_settings(request_timeout_s=10, db_statement_timeout_ms=15000)
    assert make_settings(request_timeout_s=20, db_statement_timeout_ms=15000).request_timeout_s == 20


def test_request_timeout_below_alb_idle_timeout() -> None:
    with pytest.raises(ValidationError):
        make_settings(request_timeout_s=60)


@pytest.mark.parametrize("valor", ["60", "60/fortnight", "muchas/minute"])
def test_invalid_rate_limit_is_rejected(valor: str) -> None:
    with pytest.raises(ValidationError, match="límite inválido"):
        make_settings(rate_limit_default=valor)


def test_rate_limit_storage_must_be_async() -> None:
    with pytest.raises(ValidationError, match="async"):
        make_settings(rate_limit_storage_uri="redis://cpat-redis:6379/1")


@pytest.mark.parametrize("environment", ["cert", "staging", "production"])
def test_memory_rate_limit_storage_rejected_outside_development(environment: str) -> None:
    with pytest.raises(ValidationError, match="Redis"):
        make_settings(environment=environment, rate_limit_enabled=True)

    redis = make_settings(
        environment=environment, rate_limit_enabled=True, rate_limit_storage_uri="async+redis://redis:6379/1"
    )
    assert redis.rate_limit_storage_uri.get_secret_value() == "async+redis://redis:6379/1"


def test_rate_limit_storage_uri_is_not_printed() -> None:
    settings = make_settings(rate_limit_storage_uri="async+redis://:clave-secreta@redis:6379/1")

    assert "clave-secreta" not in repr(settings)


DOCKERFILE = Path(__file__).resolve().parents[2] / "Dockerfile"
# Lo que Kubernetes espera entre SIGTERM y SIGKILL si el Deployment no dice otra cosa (terminationGracePeriodSeconds).
GRACIA_KUBERNETES_S = 30


def opcion_del_cmd(nombre: str) -> int:
    linea = next(linea for linea in DOCKERFILE.read_text().splitlines() if linea.startswith("CMD "))
    cmd = json.loads(linea.removeprefix("CMD "))
    return int(cmd[cmd.index(nombre) + 1])


def test_uvicorn_keeps_idle_connections_longer_than_the_alb() -> None:
    """Si uvicorn las cerrara antes, el ALB reutilizaría una conexión ya cerrada: 502."""
    assert opcion_del_cmd("--timeout-keep-alive") > IDLE_TIMEOUT_ALB_S


def test_graceful_shutdown_waits_for_a_request_and_ends_before_kubernetes_kills_the_pod() -> None:
    apagado = opcion_del_cmd("--timeout-graceful-shutdown")

    assert make_settings().request_timeout_s < apagado < GRACIA_KUBERNETES_S
