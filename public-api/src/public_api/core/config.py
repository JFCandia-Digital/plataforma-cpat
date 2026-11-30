"""Configuración de la API, leída de variables de entorno al arrancar."""

from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import Request
from pydantic import AliasChoices, Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Variables `PUBLIC_API_*`. No lee las `DB_*` del backend: si faltan las propias, la API no arranca."""

    model_config = SettingsConfigDict(env_prefix="PUBLIC_API_", frozen=True, validate_by_name=True)

    # Sin prefijo: son las mismas variables que usa el resto del monorepo.
    environment: str = Field("local", validation_alias=AliasChoices("ENVIRONMENT", "environment"))
    time_zone: str = Field("America/Santiago", validation_alias=AliasChoices("TIME_ZONE", "time_zone"))

    db_host: str
    db_port: int = 5432
    db_user: str
    db_pass: SecretStr
    db_database: str
    db_target_session_attrs: str | None = None

    db_statement_timeout_ms: int = Field(15000, gt=0)
    db_pool_size: int = Field(5, ge=1)
    db_max_overflow: int = Field(5, ge=0)
    db_pool_timeout_s: float = Field(10, gt=0)

    transacciones_anio_min: int = Field(2024, ge=2000)

    log_level: str = "INFO"
    docs_enabled: bool = True

    @field_validator("time_zone")
    @classmethod
    def time_zone_exists(cls, value: str) -> str:
        try:
            ZoneInfo(value)
        except (ZoneInfoNotFoundError, ValueError) as exc:
            raise ValueError(f"zona horaria desconocida: {value}") from exc
        return value


def get_settings(request: Request) -> Settings:
    """Dependencia: los Settings con que se creó la app."""
    settings: Settings = request.app.state.settings
    return settings
