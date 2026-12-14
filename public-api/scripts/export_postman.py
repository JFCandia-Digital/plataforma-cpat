"""Genera postman/cpat-public-api.postman_collection.json (Postman v2.1) desde openapi/openapi.json.

Las rutas, los parámetros y las descripciones salen de la spec; las requests de ejemplo y sus tests se definen
aquí. Correr después de `just public-api-openapi`: `uv run python scripts/export_postman.py`.
"""

import json
from pathlib import Path
from typing import Any

RAIZ = Path(__file__).resolve().parents[1]
SPEC = RAIZ / "openapi" / "openapi.json"
SALIDA = RAIZ / "postman" / "cpat-public-api.postman_collection.json"

# Valores reales de la base local (cpat_devel, leídos en solo lectura con el rol de la API). `Registros > Por
# institución (id)` lista los de `id_institucion` y vuelve a guardar `id`, `codigo` y `codigo_institucion` desde su
# primera fila.
VARIABLES = {
    "base_url": "http://localhost:8001",
    "anio": "2025",
    "id": "22855",
    "codigo": "PA-AGN00597-00001",
    "codigo_institucion": "PE-AGN-00597",
    "id_institucion": "597",
    "id_pregunta": "42",
    "id_alternativa": "140",
    # Los llenan los tests al correr la colección.
    "cursor": "",
    "etag": "",
    "ids_primera_pagina": "[]",
    "tx_id": "",
    "tx_canal": "",
    "tx_vigencia_canal": "",
}

DESCRIPCION = """Colección de la API pública del CPAT, generada desde openapi/openapi.json con \
scripts/export_postman.py.

**Cómo usarla**

1. Con Postman web, instala y elige el **Browser Agent** (o el Desktop Agent): sin él, Postman web no llega a \
`localhost`. En local, el compose ya permite los orígenes de Postman web (CORS).
2. Corre primero **Registros > Por institución (id)**: guarda `cursor`, `etag` y los datos de la primera fila. \
Luego **Transacciones > Por institución (id)**, que guarda el registro y canal que usan las requests \
siguientes de esa carpeta. Correr la colección completa en orden con el Runner hace lo mismo.
3. En el Runner, pon un **delay de ~300 ms** entre requests: la API limita a 60 solicitudes por minuto por IP \
(20 en transacciones) y responde 429 al pasarse.

Todas las requests mandan `X-Client-Id: postman` (opcional; identifica, no autentica). La URL base está en la \
variable `base_url`."""

# --- tests (JavaScript de Postman) ---

TEST_REQUEST_ID = 'pm.test("trae X-Request-ID", () => pm.response.to.have.header("X-Request-ID"));'


def test_status(status: int) -> str:
    return f'pm.test("status {status}", () => pm.response.to.have.status({status}));'


TEST_CURSOR = """const cuerpo = pm.response.json();
pm.test("envoltorio data/meta/links", () => {
    pm.expect(cuerpo.data).to.be.an("array");
    pm.expect(cuerpo.meta).to.include.keys("limit", "count", "total", "next_cursor");
    pm.expect(cuerpo.links).to.include.keys("self", "next");
    pm.expect(cuerpo.meta.count).to.eql(cuerpo.data.length);
});"""

TEST_PROBLEM = """pm.test("application/problem+json", () => {
    pm.expect(pm.response.headers.get("Content-Type")).to.include("application/problem+json");
});
pm.test("status del cuerpo igual al HTTP", () => pm.expect(pm.response.json().status).to.eql(pm.response.code));"""

TEST_TRANSACCIONES = """pm.test("filas con la forma de la función y sin campos ocultos", () => {
    const ocultos = ["anio", "validado_autoridad", "validado_ctd", "tipo_institucion", "detalle_tipo_institucion",
        "grupo_ltd", "sigla", "region", "tipologia_subdere", "estado_transaccion_id", "clasificacion_bid",
        "afecta_ltd", "seguimiento_ltd", "codigo_institucion", "nombre_institucion", "nivel_institucion",
        "id_registro", "codigo_registro", "nombre_registro", "estado_registro", "canal_transaccional",
        "estado_transaccion"];
    pm.expect(cuerpo.meta.anio).to.eql(Number(pm.collectionVariables.get("anio")));
    cuerpo.data.forEach((fila) => {
        pm.expect(Object.keys(fila.institucion).sort()).to.eql(
            ["codigo", "codigo_ministerio", "id", "ministerio", "nivel", "nombre"]);
        pm.expect(fila).to.include.keys("id", "codigo", "nombre", "canal", "meses", "total", "vigencia");
        pm.expect(["vigente", "no_vigente"]).to.include(fila.vigencia);
        ocultos.forEach((campo) => pm.expect(fila).to.not.have.property(campo));
    });
});"""


def test_todas(descripcion: str, condicion: str) -> str:
    """Que todas las filas de `data` cumplan `condicion` (una expresión JS sobre `fila`)."""
    return f'pm.test("{descripcion}", () => cuerpo.data.forEach((fila) => pm.expect({condicion}).to.be.true));'


# --- armado de la colección ---


def operaciones(spec: dict[str, Any]) -> dict[str, tuple[str, dict[str, Any]]]:
    """operationId → (ruta, operación)."""
    return {op["operationId"]: (ruta, op) for ruta, ops in spec["paths"].items() for op in ops.values()}


def url(ruta: str, query: list[dict[str, Any]]) -> dict[str, Any]:
    ruta_postman = (
        ruta.replace("{registro_id}", "{{id}}")
        .replace("{codigo_institucion}", "{{codigo_institucion}}")
        .replace("{id_institucion}", "{{id_institucion}}")
    )
    activos = "&".join(f"{p['key']}={p['value']}" for p in query if not p.get("disabled"))
    return {
        "raw": "{{base_url}}" + ruta_postman + (f"?{activos}" if activos else ""),
        "host": ["{{base_url}}"],
        "path": [parte for parte in ruta_postman.split("/") if parte],
        "query": query,
    }


def request(
    nombre: str,
    ruta: str,
    query: dict[str, str] | list[dict[str, Any]] | None = None,
    tests: list[str] | None = None,
    **opciones: Any,
) -> dict[str, Any]:
    """Una request con su test. `opciones`: `metodo`, `headers`, `descripcion` y `pre` (script previo)."""
    if isinstance(query, dict):
        query = [{"key": clave, "value": valor} for clave, valor in query.items()]
    headers = [{"key": "X-Client-Id", "value": "postman"}]
    headers += [{"key": clave, "value": valor} for clave, valor in opciones.get("headers", {}).items()]
    eventos = [{"listen": "test", "script": {"type": "text/javascript", "exec": "\n".join(tests or []).split("\n")}}]
    if "pre" in opciones:
        eventos.insert(
            0, {"listen": "prerequest", "script": {"type": "text/javascript", "exec": opciones["pre"].split("\n")}}
        )
    return {
        "name": nombre,
        "event": eventos,
        "request": {
            "method": opciones.get("metodo", "GET"),
            "header": headers,
            "url": url(ruta, query or []),
            "description": opciones.get("descripcion", ""),
        },
    }


def carpeta(nombre: str, descripcion: str, items: list[dict[str, Any]]) -> dict[str, Any]:
    return {"name": nombre, "description": descripcion, "item": items}


def parametros_desactivados(operacion: dict[str, Any], activos: dict[str, str]) -> list[dict[str, Any]]:
    """Todos los filtros de query de la spec, en Params: los de `activos` encendidos, el resto apagados."""
    query = []
    for parametro in operacion["parameters"]:
        if parametro.get("in") != "query":
            continue
        nombre = parametro["name"]
        ejemplos = parametro.get("schema", {}).get("examples") or parametro.get("examples") or [""]
        valor = activos.get(nombre, str(ejemplos[0]) if not isinstance(ejemplos, dict) else "")
        query.append(
            {
                "key": nombre,
                "value": valor,
                "description": parametro.get("description", ""),
                "disabled": nombre not in activos,
            }
        )
    return query


def registros(ops: dict[str, tuple[str, dict[str, Any]]]) -> dict[str, Any]:
    # No hay listado de todos los registros: la carpeta parte por los de una institución (por id).
    ruta, por_id = ops["listar_registros_de_institucion_por_id"]
    ruta_detalle, detalle = ops["obtener_registro"]
    ruta_institucion, institucion = ops["listar_registros_de_institucion"]
    guardar = """const fila = cuerpo.data[0];
pm.test("primera página con total", () => pm.expect(cuerpo.meta.total).to.be.a("number"));
pm.collectionVariables.set("cursor", cuerpo.meta.next_cursor);
pm.collectionVariables.set("etag", pm.response.headers.get("ETag"));
pm.collectionVariables.set("ids_primera_pagina", JSON.stringify(cuerpo.data.map((f) => f.id)));
pm.collectionVariables.set("id", fila.id);
pm.collectionVariables.set("codigo", fila.codigo);
pm.collectionVariables.set("codigo_institucion", fila.institucion.codigo);"""
    de_la_institucion = test_todas(
        "todas son de la institución",
        'String(fila.institucion.id) === String(pm.collectionVariables.get("id_institucion"))',
    )
    siguiente = """pm.test("total en null fuera de la primera página", () => pm.expect(cuerpo.meta.total).to.be.null);
pm.test("no repite ids de la primera página", () => {
    const anteriores = JSON.parse(pm.collectionVariables.get("ids_primera_pagina"));
    cuerpo.data.forEach((fila) => pm.expect(anteriores).to.not.include(fila.id));
});"""

    def filtro(nombre: str, params: dict[str, str], condicion: str) -> dict[str, Any]:
        return request(
            nombre,
            ruta,
            {"limit": "100", **params},
            [
                test_status(200),
                TEST_CURSOR,
                de_la_institucion,
                test_todas(f"todas cumplen {', '.join(params)}", condicion),
            ],
        )

    return carpeta(
        "Registros",
        por_id["description"],
        [
            request(
                "Por institución (id)",
                ruta,
                parametros_desactivados(por_id, {"limit": "100"}),
                [test_status(200), TEST_CURSOR, de_la_institucion, guardar],
                descripcion="Los registros de `id_institucion`. Todos los filtros de la spec están en Params, "
                "apagados. Guarda el cursor, el ETag y los datos de la primera fila para las demás requests.",
            ),
            request(
                "Página siguiente",
                ruta,
                {"limit": "100", "cursor": "{{cursor}}"},
                [test_status(200), TEST_CURSOR, siguiente],
            ),
            request(
                "Revalidación (304)",
                ruta,
                {"limit": "100"},
                [test_status(304)],
                headers={"If-None-Match": "{{etag}}"},
                descripcion="Con el ETag de Listar: si nada cambió, 304 sin cuerpo.",
            ),
            filtro("Por tipo_id", {"tipo_id": "PA"}, 'fila.tipo_procedimiento.id === "PA"'),
            filtro(
                "Por id_pregunta e id_alternativa",
                {"id_pregunta": "{{id_pregunta}}", "id_alternativa": "{{id_alternativa}}"},
                "fila.nomina.caracterizacion.some((r) => String(r.id_pregunta) === "
                'String(pm.collectionVariables.get("id_pregunta")) && r.alternativas.some((a) => '
                'String(a.id_alternativa) === String(pm.collectionVariables.get("id_alternativa"))))',
            ),
            request(
                "Detalle por id",
                ruta_detalle,
                tests=[
                    test_status(200),
                    'pm.test("es el registro pedido", () => pm.expect(String(pm.response.json().data.id))'
                    '.to.eql(String(pm.collectionVariables.get("id"))));',
                ],
                descripcion=detalle["description"],
            ),
            request(
                "Por institución (código)",
                ruta_institucion,
                {"limit": "100"},
                [
                    test_status(200),
                    TEST_CURSOR,
                    test_todas(
                        "todas son de la institución",
                        'fila.institucion.codigo === pm.collectionVariables.get("codigo_institucion")',
                    ),
                ],
                descripcion=institucion["description"],
            ),
        ],
    )


def transacciones(ops: dict[str, tuple[str, dict[str, Any]]]) -> dict[str, Any]:
    # Como en registros: la institución va en la ruta, por id o por código.
    ruta, por_id = ops["listar_transacciones_de_institucion_por_id"]
    ruta_codigo, por_codigo = ops["listar_transacciones_de_institucion"]
    guardar = """const fila = cuerpo.data[0];
pm.test("la institución tiene filas", () => pm.expect(cuerpo.data.length).to.be.above(0));
pm.collectionVariables.set("tx_id", fila.id);
pm.collectionVariables.set("tx_canal", fila.canal);
pm.collectionVariables.set("tx_vigencia_canal", fila.vigencia_canal);"""
    de_la_institucion = test_todas(
        "todas son de la institución",
        'String(fila.institucion.id) === String(pm.collectionVariables.get("id_institucion"))',
    )
    del_codigo = test_todas(
        "todas son de la institución",
        'fila.institucion.codigo === pm.collectionVariables.get("codigo_institucion")',
    )

    def tx(
        nombre: str, ruta_tx: str, params: dict[str, str] | list[dict[str, Any]], *extra: str, descripcion: str = ""
    ) -> dict[str, Any]:
        return request(
            nombre,
            ruta_tx,
            {"anio": "{{anio}}", **params} if isinstance(params, dict) else params,
            [test_status(200), TEST_CURSOR, TEST_TRANSACCIONES, *extra],
            descripcion=descripcion,
        )

    return carpeta(
        "Transacciones",
        por_id["description"],
        [
            tx(
                "Por institución (id)",
                ruta,
                parametros_desactivados(por_id, {"anio": "{{anio}}"}),
                de_la_institucion,
                guardar,
                descripcion="Las transacciones de `id_institucion` en `anio`. Todos los filtros de la spec están en "
                "Params, apagados. Guarda el registro y el canal de la primera fila para las siguientes.",
            ),
            tx(
                "Por institución (código)",
                ruta_codigo,
                {},
                del_codigo,
                descripcion=por_codigo["description"],
            ),
            tx(
                "Por código de registro",
                ruta_codigo,
                {"codigo": "{{codigo}}"},
                del_codigo,
                test_todas("todas son del registro", 'fila.codigo === pm.collectionVariables.get("codigo")'),
            ),
            tx(
                "Por id de registro, canal y vigencia_canal",
                ruta,
                {"id": "{{tx_id}}", "canal": "{{tx_canal}}", "vigencia_canal": "{{tx_vigencia_canal}}"},
                'pm.test("trae la fila pedida", () => pm.expect(cuerpo.data.length).to.be.above(0));',
                test_todas(
                    "todas son de ese registro y canal",
                    'String(fila.id) === String(pm.collectionVariables.get("tx_id")) '
                    '&& fila.canal === pm.collectionVariables.get("tx_canal")',
                ),
            ),
        ],
    )


def preguntas(ops: dict[str, tuple[str, dict[str, Any]]]) -> dict[str, Any]:
    ruta, listar = ops["listar_preguntas_respuestas"]
    sin_cursor = """const cuerpo = pm.response.json();
pm.test("sin paginación: data y meta.total, sin links", () => {
    pm.expect(cuerpo.data).to.be.an("array");
    pm.expect(cuerpo).to.not.have.property("links");
    pm.expect(cuerpo.meta.total).to.eql(cuerpo.data.length);
});
pm.test("tipo_registro y alternativas son listas", () => cuerpo.data.forEach((fila) => {
    pm.expect(fila.tipo_registro).to.be.an("array");
    pm.expect(fila.alternativas).to.be.an("array");
}));"""

    def pregunta(nombre: str, params: dict[str, str], *extra: str) -> dict[str, Any]:
        return request(nombre, ruta, params, [test_status(200), sin_cursor, *extra])

    return carpeta(
        "Preguntas y respuestas",
        listar["description"],
        [
            pregunta("Listar", {}),
            pregunta(
                "Por id_pregunta",
                {"id_pregunta": "{{id_pregunta}}"},
                'pm.test("una pregunta", () => pm.expect(cuerpo.data.length).to.eql(1));',
            ),
            pregunta(
                "Por sección y tipo de registro",
                {"seccion": "datos_y_documentos_requeridos", "tipo_registro": "Otra Tramitación"},
                test_todas("todas las ve Otra Tramitación", 'fila.tipo_registro.includes("Otra Tramitación")'),
            ),
            pregunta("Búsqueda q", {"q": "pago"}),
        ],
    )


def instituciones(ops: dict[str, tuple[str, dict[str, Any]]]) -> dict[str, Any]:
    ruta, listar = ops["listar_instituciones"]
    ruta_detalle, detalle = ops["obtener_institucion"]
    forma = """pm.test("instituciones con sus campos", () => cuerpo.data.forEach((fila) => {
    pm.expect(Object.keys(fila)).to.eql(
        ["id", "codigo", "nombre", "sigla", "nivel", "codigo_ministerio", "ministerio", "vigencia"]);
    pm.expect(["municipalidad", "nivel_central"]).to.include(fila.nivel);
    pm.expect(["vigente", "no_vigente"]).to.include(fila.vigencia);
}));"""

    def filtro(nombre: str, params: dict[str, str], condicion: str) -> dict[str, Any]:
        return request(
            nombre,
            ruta,
            {"limit": "100", **params},
            [test_status(200), TEST_CURSOR, forma, test_todas(f"todas cumplen {', '.join(params)}", condicion)],
        )

    return carpeta(
        "Instituciones",
        listar["description"],
        [
            request(
                "Listar",
                ruta,
                parametros_desactivados(listar, {"limit": "100"}),
                [test_status(200), TEST_CURSOR, forma],
                descripcion="Las instituciones validadas por la autoridad. Todos los filtros de la spec están en "
                "Params, apagados.",
            ),
            filtro("Por nivel", {"nivel": "municipalidad"}, 'fila.nivel === "municipalidad"'),
            filtro("Por vigencia", {"vigencia": "no_vigente"}, 'fila.vigencia === "no_vigente"'),
            request(
                "Detalle por id",
                ruta_detalle,
                tests=[
                    test_status(200),
                    'pm.test("es la institución pedida", () => pm.expect(String(pm.response.json().data.id))'
                    '.to.eql(String(pm.collectionVariables.get("id_institucion"))));',
                ],
                descripcion=detalle["description"],
            ),
        ],
    )


def errores(ops: dict[str, tuple[str, dict[str, Any]]]) -> dict[str, Any]:
    ruta, _ = ops["listar_registros_de_institucion_por_id"]
    alterar = """// Cambia el final del cursor guardado: deja de ser válido.
const cursor = pm.collectionVariables.get("cursor") || "eyJ4IjoxfQ";
pm.variables.set("cursor_alterado", cursor.slice(0, -6) + "AAAAAA");"""
    return carpeta(
        "Errores esperados",
        "Cada error sale como application/problem+json (RFC 9457), con `status` igual al HTTP.",
        [
            request("404 registro inexistente", "/api/v1/registros/2147483647", tests=[test_status(404), TEST_PROBLEM]),
            request(
                "404 institución inexistente",
                "/api/v1/instituciones/2147483647",
                tests=[test_status(404), TEST_PROBLEM],
            ),
            request("404 ruta inexistente", "/api/v1/no-existe", tests=[test_status(404), TEST_PROBLEM]),
            request("422 con ?page=", ruta, {"page": "2"}, [test_status(422), TEST_PROBLEM]),
            request("422 límite fuera de rango", ruta, {"limit": "500"}, [test_status(422), TEST_PROBLEM]),
            request(
                "400 cursor alterado",
                ruta,
                {"limit": "100", "cursor": "{{cursor_alterado}}"},
                [
                    test_status(400),
                    TEST_PROBLEM,
                    'pm.test("apunta al cursor", () => pm.expect(pm.response.json().errors[0].parameter)'
                    '.to.eql("cursor"));',
                ],
                pre=alterar,
            ),
            request(
                "405 método no permitido",
                ruta,
                tests=[
                    test_status(405),
                    TEST_PROBLEM,
                    'pm.test("Allow: GET", () => pm.expect(pm.response.headers.get("Allow")).to.eql("GET"));',
                ],
                metodo="POST",
            ),
        ],
    )


def operacion() -> dict[str, Any]:
    return carpeta(
        "Operación",
        "Probes y spec. No están en la spec (salvo /openapi.json, que es la spec misma).",
        [
            request("/health", "/health", tests=[test_status(200)]),
            request("/ready", "/ready", tests=[test_status(200)]),
            request(
                "/openapi.json",
                "/openapi.json",
                tests=[
                    test_status(200),
                    'pm.test("es OpenAPI 3", () => pm.expect(pm.response.json().openapi).to.match(/^3\\./));',
                ],
            ),
        ],
    )


def coleccion(spec: dict[str, Any]) -> dict[str, Any]:
    ops = operaciones(spec)
    return {
        "info": {
            "name": spec["info"]["title"],
            "description": DESCRIPCION,
            "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json",
            "version": spec["info"]["version"],
        },
        "event": [{"listen": "test", "script": {"type": "text/javascript", "exec": [TEST_REQUEST_ID]}}],
        "variable": [{"key": clave, "value": valor} for clave, valor in VARIABLES.items()],
        "item": [registros(ops), transacciones(ops), preguntas(ops), instituciones(ops), errores(ops), operacion()],
    }


def main() -> None:
    spec = json.loads(SPEC.read_text(encoding="utf-8"))
    SALIDA.parent.mkdir(exist_ok=True)
    SALIDA.write_text(json.dumps(coleccion(spec), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Escrita: {SALIDA}")


if __name__ == "__main__":
    main()
