"""Configuración de la API, leída de variables de entorno al arrancar."""

from typing import Annotated, Self
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import Request
from limits import parse
from pydantic import AliasChoices, Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

# Versión del contrato (info.version de la spec, y parte de cada ETag). No es la versión del paquete.
API_VERSION = "1.0.0"

# Headers que un navegador puede mandar en una petición CORS. Postman web agrega otros (Cache-Control,
# Postman-Token…): para eso, en local, PUBLIC_API_CORS_ALLOWED_HEADERS=*.
# X-Client-Id identifica al consumidor; If-None-Match e If-Modified-Since son los de la caché condicional (304).
CORS_HEADERS_POR_DEFECTO = [
    "Accept",
    "Accept-Language",
    "Content-Language",
    "X-Request-ID",
    "X-Client-Id",
    "If-None-Match",
    "If-Modified-Since",
]
AMBIENTES_DE_DESARROLLO = {"local", "test"}
# El ALB corta las conexiones inactivas a los 60 s por defecto: el tope por petición tiene que ser menor.
IDLE_TIMEOUT_ALB_S = 60


def separar_por_coma(value: object) -> object:
    """`a, b` → `["a", "b"]`. Con `NoDecode`, pydantic-settings no intenta leer la variable como JSON."""
    if isinstance(value, str):
        return [parte.strip() for parte in value.split(",") if parte.strip()]
    return value


class Settings(BaseSettings):
    """Variables `PUBLIC_API_*`. No lee las `DB_*` del backend: si faltan las propias, la API no arranca."""

    model_config = SettingsConfigDict(env_prefix="PUBLIC_API_", frozen=True, validate_by_name=True)

    # Sin prefijo: son las mismas variables que usa el resto del monorepo.
    environment: str = Field("local", validation_alias=AliasChoices("ENVIRONMENT", "environment"))
    time_zone: str = Field("America/Santiago", validation_alias=AliasChoices("TIME_ZONE", "time_zone"))
    force_https: bool = Field(True, validation_alias=AliasChoices("FORCE_HTTPS", "force_https"))
    otel_sdk_disabled: bool = Field(True, validation_alias=AliasChoices("OTEL_SDK_DISABLED", "otel_sdk_disabled"))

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

    request_timeout_s: float = Field(20, gt=0, lt=IDLE_TIMEOUT_ALB_S)
    cors_allowed_origins: Annotated[list[str], NoDecode] = []
    cors_allowed_headers: Annotated[list[str], NoDecode] = CORS_HEADERS_POR_DEFECTO

    # Límite por IP, compartido entre pods en Redis. Formato de `limits`: "60/minute", "1000/hour"…
    rate_limit_enabled: bool = True
    rate_limit_default: str = "60/minute"
    rate_limit_transacciones: str = "20/minute"
    # Puede traer la clave de Redis: SecretStr evita que se imprima en logs o errores.
    rate_limit_storage_uri: SecretStr = SecretStr("async+memory://")

    # Segundos que un cliente o un proxy puede reutilizar una respuesta sin preguntar (Cache-Control: max-age).
    cache_max_age_s: int = Field(300, ge=0)
    cache_max_age_preguntas_s: int = Field(86400, ge=0)  # preguntas-respuestas casi no cambia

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

    @field_validator("cors_allowed_origins", "cors_allowed_headers", mode="before")
    @classmethod
    def split_comma_list(cls, value: object) -> object:
        return separar_por_coma(value)

    @field_validator("cors_allowed_origins")
    @classmethod
    def origins_are_explicit(cls, value: list[str]) -> list[str]:
        if "*" in value:
            raise ValueError("CORS: `*` no se acepta en los orígenes; lista cada origen")
        return value

    @field_validator("rate_limit_default", "rate_limit_transacciones")
    @classmethod
    def rate_limit_is_valid(cls, value: str) -> str:
        try:
            parse(value)
        except ValueError as exc:
            raise ValueError(f"límite inválido: {value!r} (ejemplo: 60/minute)") from exc
        return value

    @field_validator("rate_limit_storage_uri")
    @classmethod
    def storage_is_async(cls, value: SecretStr) -> SecretStr:
        if not value.get_secret_value().startswith("async+"):
            raise ValueError("RATE_LIMIT_STORAGE_URI tiene que ser async (async+redis://… o async+memory://)")
        return value

    @model_validator(mode="after")
    def check_combinations(self) -> Self:
        # El statement_timeout corta antes las consultas; el tope por petición cubre lo demás.
        if self.request_timeout_s * 1000 <= self.db_statement_timeout_ms:
            raise ValueError("REQUEST_TIMEOUT_S tiene que ser mayor que DB_STATEMENT_TIMEOUT_MS")
        if "*" in self.cors_allowed_headers and self.environment not in AMBIENTES_DE_DESARROLLO:
            raise ValueError("CORS: `*` en los headers solo se acepta en desarrollo (local o test)")
        # En memoria, cada pod cuenta por separado: con N pods el límite real sería N veces el configurado.
        en_memoria = self.rate_limit_storage_uri.get_secret_value().startswith("async+memory://")
        if self.rate_limit_enabled and en_memoria and self.environment not in AMBIENTES_DE_DESARROLLO:
            raise ValueError("RATE_LIMIT_STORAGE_URI: fuera de local y test se necesita Redis (async+redis://…)")
        return self


def get_settings(request: Request) -> Settings:
    """Dependencia: los Settings con que se creó la app."""
    settings: Settings = request.app.state.settings
    return settings
