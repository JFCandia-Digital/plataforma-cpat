"""Las reglas de capas del plan, verificadas leyendo los imports de cada archivo (con `ast`, sin ejecutarlo).

| Capa           | No puede importar                                              |
|----------------|----------------------------------------------------------------|
| api/           | repositories, sqlalchemy (salvo el tipo de la conexión)        |
| services/      | api, db, sqlalchemy; de fastapi solo `Depends`                 |
| repositories/  | services, api, schemas; de fastapi solo `Depends`              |
| db/            | api, services, repositories, schemas                           |
| schemas/       | sqlalchemy, db, repositories, services, api, fastapi           |
| core/          | api, services, repositories, db, schemas                       |

Además, de public_api cada capa solo importa lo de `PERMITIDOS_INTERNOS` (services también `core.config`).
"""

import ast
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[2] / "src" / "public_api"

PROHIBIDOS = {
    "api": ["public_api.repositories", "sqlalchemy"],
    "services": ["public_api.api", "public_api.db", "sqlalchemy"],
    "repositories": ["public_api.services", "public_api.api", "public_api.schemas"],
    "db": ["public_api.api", "public_api.services", "public_api.repositories", "public_api.schemas"],
    "schemas": [
        "sqlalchemy",
        "public_api.db",
        "public_api.repositories",
        "public_api.services",
        "public_api.api",
        "fastapi",
    ],
    "core": ["public_api.api", "public_api.services", "public_api.repositories", "public_api.db", "public_api.schemas"],
}

# /health y /ready no tienen negocio: usan el engine directo.
EXCEPCIONES_API = {"health.py"}
# La capa api puede nombrar el tipo de la conexión (para Depends).
PERMITIDOS_API = {"sqlalchemy.ext.asyncio"}


def imports_de(path: Path) -> list[tuple[str, list[str]]]:
    """(módulo, nombres importados) de cada import del archivo."""
    tree = ast.parse(path.read_text())
    found: list[tuple[str, list[str]]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.extend((alias.name, []) for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            found.append((node.module, [alias.name for alias in node.names]))
    return found


def archivos(capa: str) -> list[Path]:
    return sorted((SRC / capa).rglob("*.py"))


def es_o_cuelga_de(modulo: str, prefijo: str) -> bool:
    return modulo == prefijo or modulo.startswith(prefijo + ".")


@pytest.mark.parametrize("capa", list(PROHIBIDOS))
def test_capa_no_importa_lo_prohibido(capa: str) -> None:
    errores = []
    for path in archivos(capa):
        if capa == "api" and path.name in EXCEPCIONES_API:
            continue
        for modulo, _ in imports_de(path):
            if capa == "api" and modulo in PERMITIDOS_API:
                continue
            if any(es_o_cuelga_de(modulo, prohibido) for prohibido in PROHIBIDOS[capa]):
                errores.append(f"{path.relative_to(SRC)} importa {modulo}")
    assert errores == []


@pytest.mark.parametrize("capa", ["services", "repositories"])
def test_de_fastapi_solo_depends(capa: str) -> None:
    errores = []
    for path in archivos(capa):
        for modulo, nombres in imports_de(path):
            if es_o_cuelga_de(modulo, "fastapi") and (modulo != "fastapi" or set(nombres) - {"Depends"}):
                errores.append(f"{path.relative_to(SRC)} importa {modulo}: {nombres}")
    assert errores == []


def test_nadie_importa_backend() -> None:
    errores = [
        f"{path.relative_to(SRC)} importa {modulo}"
        for path in sorted(SRC.rglob("*.py"))
        for modulo, _ in imports_de(path)
        if es_o_cuelga_de(modulo, "backend")
    ]
    assert errores == []


def test_solo_db_tables_define_tablas() -> None:
    con_tablas = {path.relative_to(SRC).as_posix() for path in SRC.rglob("*.py") if "sa.table(" in path.read_text()}
    assert con_tablas <= {"db/tables.py"}


def test_solo_ready_usa_sql_de_texto() -> None:
    con_texto = {
        path.relative_to(SRC).as_posix()
        for path in SRC.rglob("*.py")
        for modulo, nombres in imports_de(path)
        if (modulo == "sqlalchemy" and "text" in nombres) or "sa.text(" in path.read_text()
    }
    assert con_texto <= {"api/health.py"}


# --- reglas de "Capas" que dependen de qué parte de public_api.core / db se importa ---

# Lo único de public_api que cada capa puede importar fuera de sí misma. Las capas sin entrada no se restringen así.
PERMITIDOS_INTERNOS = {
    # Los services reciben Settings con Depends y el ETag usa API_VERSION (core.config), además de los errores.
    "services": ["public_api.repositories", "public_api.schemas", "public_api.core.errors", "public_api.core.config"],
    "repositories": ["public_api.db"],
    "db": ["public_api.core.config"],
    "schemas": [],
    "api": ["public_api.services", "public_api.schemas", "public_api.core", "public_api.db.session"],
    "core": [],
}


@pytest.mark.parametrize("capa", list(PERMITIDOS_INTERNOS))
def test_capa_solo_importa_lo_permitido_de_public_api(capa: str) -> None:
    propios = f"public_api.{capa}"
    errores = []
    for path in archivos(capa):
        if capa == "api" and path.name in EXCEPCIONES_API:
            continue
        for modulo, _ in imports_de(path):
            if not es_o_cuelga_de(modulo, "public_api") or es_o_cuelga_de(modulo, propios):
                continue
            if not any(es_o_cuelga_de(modulo, permitido) for permitido in PERMITIDOS_INTERNOS[capa]):
                errores.append(f"{path.relative_to(SRC)} importa {modulo}")
    assert errores == []


@pytest.mark.parametrize("capa", ["services", "repositories", "schemas", "db"])
def test_sin_starlette(capa: str) -> None:
    """Sin `Request` ni `Response` por la puerta de atrás: el service recibe los headers como texto."""
    errores = [
        f"{path.relative_to(SRC)} importa {modulo}"
        for path in archivos(capa)
        for modulo, _ in imports_de(path)
        if es_o_cuelga_de(modulo, "starlette")
    ]
    assert errores == []


def test_db_de_fastapi_solo_request() -> None:
    """`get_connection(request)` vive en db/session.py: es lo que `api` usa con Depends."""
    errores = [
        f"{path.relative_to(SRC)} importa {modulo}: {nombres}"
        for path in archivos("db")
        for modulo, nombres in imports_de(path)
        if es_o_cuelga_de(modulo, "fastapi") and (modulo != "fastapi" or set(nombres) - {"Request"})
    ]
    assert errores == []


def test_errores_con_apierror_no_httpexception() -> None:
    """Solo core/errors.py nombra HTTPException (para convertir los 404/405 de Starlette en Problem)."""
    con_http = {path.relative_to(SRC).as_posix() for path in SRC.rglob("*.py") if "HTTPException" in path.read_text()}
    assert con_http <= {"core/errors.py"}
