"""Repositorios falsos: devuelven filas fijas y guardan lo que el service les pidió."""

from datetime import datetime
from typing import Any

from public_api.repositories.instituciones import FiltrosInstituciones
from public_api.repositories.instituciones import PedidoPagina as PedidoInstituciones
from public_api.repositories.paginacion import Posicion
from public_api.repositories.preguntas_respuestas import FiltrosPreguntas
from public_api.repositories.registros import FiltrosRegistros, PedidoPagina
from public_api.repositories.transacciones import PedidoTransacciones

MESES = (
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
)

# Hora de Chile, como la guarda la base: 2026-11-16 11:35:03 en Santiago es 14:35:03 GMT (verano, UTC-3).
FECHA_DATOS = datetime(2026, 11, 16, 11, 35, 3)
LAST_MODIFIED = "Mon, 16 Nov 2026 14:35:03 GMT"


def fila_pregunta(**overrides: Any) -> dict[str, Any]:
    fila: dict[str, Any] = {
        "id_pregunta": 15,
        "pregunta": "¿Tiene pago asociado?",
        "seccion": "identificacion",
        "descripcion_api": "Indique si hay pago",
        "aplicacion": "pa_tramite",
        "alternativas": [
            {"id_pregunta": 15, "id_alternativa": 61, "alternativa": "Sí", "descripcion": None},
            {"id_pregunta": 15, "id_alternativa": 62, "alternativa": "No", "descripcion": "No hay cobro"},
        ],
    }
    fila.update(overrides)
    return fila


class FakePreguntasRepository:
    def __init__(self, filas: list[dict[str, Any]], huella: str = "md5-1") -> None:
        self.filas = filas
        self.filtros: FiltrosPreguntas | None = None
        self.huella = huella
        self.validaciones = 0
        self.consultas = 0

    async def listar(self, filtros: FiltrosPreguntas) -> list[dict[str, Any]]:
        self.filtros = filtros
        self.consultas += 1
        return self.filas

    async def validador(self) -> dict[str, Any]:
        self.validaciones += 1
        return {"huella": self.huella, "fecha": FECHA_DATOS}


INSTITUCION = {
    "id": 604,
    "codigo": "PE-SUP-00604",
    "nombre": "Superintendencia de Educación Superior",
    "nivel": "nivel_central",
    "codigo_ministerio": "PE-MIN-00539",
    "ministerio": "Ministerio de Educación",
}


def fila_registro(**overrides: Any) -> dict[str, Any]:
    """Una fila de cpat.v_registros, con valores de ejemplo."""
    fila: dict[str, Any] = {
        "id": 1,
        "codigo": "TR-SUP00604-00001",
        "tipo_procedimiento": {"id": "TR", "descripcion": "Otra Tramitación"},
        "id_codificador": None,
        "institucion": dict(INSTITUCION),
        "nomina": {
            "caracterizacion": [
                {
                    "id_pregunta": 2,
                    "pregunta": "Nombre",
                    "alternativas": [{"id_alternativa": None, "alternativa": "Solicitud de prueba"}],
                },
                {
                    "id_pregunta": 42,
                    "pregunta": "¿Requiere documentos?",
                    "alternativas": [{"id_alternativa": 140, "alternativa": "Sí"}],
                },
            ],
            "notificaciones": [
                {
                    "respuestas": [
                        {
                            "id_pregunta": 36,
                            "pregunta": "Etapa",
                            "alternativas": [{"id_alternativa": 150, "alternativa": "Etapa de inicio"}],
                        }
                    ]
                }
            ],
            "interop": None,
            "marco_normativo": None,
        },
        "fecha_creacion": "2023-11-10T15:39:20-03:00",
        "fecha_actualizacion": "2024-12-11T15:58:28-03:00",
        "vigencia": "vigente",
        "fecha_fin_vigencia": None,
        "estado": "Completado",
    }
    fila.update(overrides)
    return fila


def valor_de_orden(fila: dict[str, Any], orden: str) -> Any:
    return fila["institucion"]["nombre"] if orden == "nombre_institucion" else fila[orden]


def va_despues(valor: Any, id_: int, descendente: bool, posicion: Posicion) -> bool:
    """La misma regla que `keyset_condition`, en Python."""
    (id_posicion,) = posicion.desempate
    if posicion.valor is None:
        return valor is None and bool(id_ > id_posicion)
    if valor is None:
        return True
    if valor == posicion.valor:
        return bool(id_ > id_posicion)
    return bool(valor < posicion.valor if descendente else valor > posicion.valor)


class FakeRegistrosRepository:
    """Ordena y pagina en memoria con las mismas reglas que el SQL: NULL al final y desempate por id."""

    def __init__(self, filas: list[dict[str, Any]], cantidad: int | None = None) -> None:
        self.filas = filas
        self.pedidos: list[PedidoPagina] = []
        self.totales: list[FiltrosRegistros] = []
        self.cantidad = len(filas) if cantidad is None else cantidad
        self.validaciones = 0
        self.textos = "md5-textos"  # huella de los textos del formulario

    def ordenadas(self, pedido: PedidoPagina) -> list[dict[str, Any]]:
        con_valor = [f for f in self.filas if valor_de_orden(f, pedido.orden) is not None]
        sin_valor = [f for f in self.filas if valor_de_orden(f, pedido.orden) is None]
        con_valor.sort(key=lambda f: f["id"])
        con_valor.sort(key=lambda f: valor_de_orden(f, pedido.orden), reverse=pedido.descendente)
        return con_valor + sorted(sin_valor, key=lambda f: f["id"])

    async def pagina(self, pedido: PedidoPagina) -> list[dict[str, Any]]:
        self.pedidos.append(pedido)
        filas = self.ordenadas(pedido)
        if pedido.posicion is not None:
            posicion = pedido.posicion
            filas = [
                f for f in filas if va_despues(valor_de_orden(f, pedido.orden), f["id"], pedido.descendente, posicion)
            ]
        return [{**f, "valor_orden": valor_de_orden(f, pedido.orden)} for f in filas[: pedido.limite]]

    async def total(self, filtros: FiltrosRegistros) -> int:
        self.totales.append(filtros)
        return len(self.filas)

    async def obtener(self, registro_id: int) -> dict[str, Any] | None:
        return next((f for f in self.filas if f["id"] == registro_id), None)

    async def validador_listado(self) -> dict[str, Any]:
        self.validaciones += 1
        return {
            "fecha": FECHA_DATOS,
            "cantidad": self.cantidad,
            "instituciones": datetime(2026, 9, 30, 22, 8, 33),
            "textos": self.textos,
        }

    async def validador_registro(self, registro_id: int) -> dict[str, Any] | None:
        self.validaciones += 1
        if not any(f["id"] == registro_id for f in self.filas):
            return None
        return {"fecha": FECHA_DATOS, "institucion": datetime(2026, 9, 30, 22, 8, 33), "textos": self.textos}


def fila_transaccion(**overrides: Any) -> dict[str, Any]:
    """Una fila de cpat.f_transacciones_api, más las dos columnas que agrega el SELECT del repositorio."""
    fila: dict[str, Any] = {
        "institucion": dict(INSTITUCION),
        "id": 6,
        "codigo": "TR-SUP00604-00032",
        "nombre": "Solicitud de Acceso a la Información Pública (Ley 20.285)",
        "canal": "digital",
        "vigencia_canal": "vigente",
        "meses": [{"mes": mes, "cantidad": 10} for mes in MESES],
        "total": 120,
        "vigencia": "vigente",
        "estado": "Pendiente",
        "valor_orden": "Superintendencia de Educación Superior",
        "total_filas": 1,
    }
    fila.update(overrides)
    return fila


class FakeTransaccionesRepository:
    def __init__(self, filas: list[dict[str, Any]], instituciones: list[dict[str, Any]] | None = None) -> None:
        self.filas = filas
        self.instituciones = instituciones if instituciones is not None else [{"id": 604, "codigo": "PE-SUP-00604"}]
        self.pedidos: list[PedidoTransacciones] = []
        self.busquedas: list[str] = []
        self.estados = "md5-estados"
        self.validaciones: list[int] = []

    async def buscar_instituciones(self, codigo: str) -> list[dict[str, Any]]:
        self.busquedas.append(codigo)
        return self.instituciones

    async def pagina(self, pedido: PedidoTransacciones) -> list[dict[str, Any]]:
        self.pedidos.append(pedido)
        return self.filas[: pedido.limite]

    async def validador(self, anio: int) -> dict[str, Any]:
        self.validaciones.append(anio)
        return {
            "transacciones": datetime(2025, 3, 13, 8, 52, 52),
            "cantidad": 140500,
            "registros": FECHA_DATOS,
            "instituciones": datetime(2026, 9, 30, 22, 6, 36),
            "periodo": 27,
            "estados": self.estados,
        }


def fila_institucion(**overrides: Any) -> dict[str, Any]:
    """Una fila de `publicables` (repositories/instituciones.py), con valores de ejemplo."""
    fila: dict[str, Any] = {**INSTITUCION, "sigla": "SES", "vigencia": "vigente"}
    fila.update(overrides)
    return fila


class FakeInstitucionesRepository:
    """Filtra, ordena y pagina en memoria con las mismas reglas que el SQL: NULL al final y desempate por id."""

    def __init__(self, filas: list[dict[str, Any]]) -> None:
        self.filas = filas
        self.pedidos: list[PedidoInstituciones] = []
        self.totales: list[FiltrosInstituciones] = []
        self.huella = "md5-instituciones"
        self.validaciones: list[int | None] = []

    def filtradas(self, filtros: FiltrosInstituciones) -> list[dict[str, Any]]:
        def igual(valor: str | None, filtro: str) -> bool:
            return valor is not None and valor.strip().lower() == filtro.strip().lower()

        filas = self.filas
        if filtros.codigo is not None:
            filas = [f for f in filas if igual(f["codigo"], filtros.codigo)]
        if filtros.nivel is not None:
            filas = [f for f in filas if f["nivel"] == filtros.nivel]
        if filtros.vigencia is not None:
            filas = [f for f in filas if f["vigencia"] == filtros.vigencia]
        if filtros.codigo_ministerio is not None:
            filas = [f for f in filas if igual(f["codigo_ministerio"], filtros.codigo_ministerio)]
        return filas

    def ordenadas(self, pedido: PedidoInstituciones) -> list[dict[str, Any]]:
        filas = self.filtradas(pedido.filtros)
        con_valor = [f for f in filas if f[pedido.orden] is not None]
        sin_valor = [f for f in filas if f[pedido.orden] is None]
        con_valor.sort(key=lambda f: f["id"])
        con_valor.sort(key=lambda f: f[pedido.orden], reverse=pedido.descendente)
        return con_valor + sorted(sin_valor, key=lambda f: f["id"])

    async def pagina(self, pedido: PedidoInstituciones) -> list[dict[str, Any]]:
        self.pedidos.append(pedido)
        filas = self.ordenadas(pedido)
        if pedido.posicion is not None:
            posicion = pedido.posicion
            filas = [f for f in filas if va_despues(f[pedido.orden], f["id"], pedido.descendente, posicion)]
        return [{**f, "valor_orden": f[pedido.orden]} for f in filas[: pedido.limite]]

    async def total(self, filtros: FiltrosInstituciones) -> int:
        self.totales.append(filtros)
        return len(self.filtradas(filtros))

    async def obtener(self, id_institucion: int) -> dict[str, Any] | None:
        return next((f for f in self.filas if f["id"] == id_institucion), None)

    async def validador(self, id_institucion: int | None = None) -> dict[str, Any]:
        self.validaciones.append(id_institucion)
        cantidad = len(self.filas) if id_institucion is None else sum(f["id"] == id_institucion for f in self.filas)
        return {"huella": self.huella, "fecha": FECHA_DATOS, "cantidad": cantidad}
