"""Repositorios falsos: devuelven filas fijas y guardan lo que el service les pidió."""

from datetime import datetime
from typing import Any

from public_api.repositories.paginacion import Posicion
from public_api.repositories.preguntas_respuestas import FiltrosPreguntas
from public_api.repositories.registros import FiltrosRegistros, PedidoPagina
from public_api.repositories.transacciones import BusquedaInstitucion, PedidoTransacciones
from public_api.schemas.transacciones import MESES

# Hora de Chile, como la guarda la base: 2026-11-16 11:35:03 en Santiago es 14:35:03 GMT (verano, UTC-3).
FECHA_DATOS = datetime(2026, 11, 16, 11, 35, 3)
LAST_MODIFIED = "Mon, 16 Nov 2026 14:35:03 GMT"


def fila_pregunta(**overrides: Any) -> dict[str, Any]:
    fila: dict[str, Any] = {
        "id_pregunta": 15,
        "pregunta": "¿Tiene pago asociado?",
        "seccion": "identificacion",
        "llave_api": "pago_asociado",
        "descripcion_api": "Indique si hay pago",
        "busqueda_api": True,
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


def fila_registro(**overrides: Any) -> dict[str, Any]:
    """Una fila de cpat.v_registros (sin validado_autoridad), con valores de ejemplo."""
    fila: dict[str, Any] = {
        "institucion": {
            "codigo": "PE-MUN-00230",
            "nombre": "Municipalidad de Papudo",
            "nivel": "Municipalidad",
            "codigo_ministerio": "PE-PRE-00000",
            "ministerio": "Presidente",
        },
        "id": 1,
        "codigo": "PA-0001",
        "nombre": "Patente de alcoholes",
        "tipo_procedimiento": {"id": "TR", "descripcion": "Otra Tramitación"},
        "soporte_electronico": "Sí",
        "descripcion": "Descripción",
        "area_responsable": None,
        "cargo_responsable": None,
        "tipo_inicio": None,
        "acto_inicio": None,
        "acto_termino": None,
        "producto_institucional": None,
        "numero_ley": None,
        "url_ley": None,
        "requiere_otras_fuentes": "Sí",
        "otras_fuentes_normativas": [[{"tipo": "Ley"}, {"nombre": "Ley 19.925"}, {"url": "https://bcn.cl/x"}]],
        "pago_asociado": "Sí",
        "tipo_usuario": None,
        "segmento_usuarios": None,
        "disponibilidad": None,
        "nivel_digitalizacion": None,
        "fecha_digitalizacion": "2020",
        "ingreso_solicitudes": None,
        "canales_transaccionales": ["Canal presencial"],
        "tipo_expediente": None,
        "interesados_acceden_expediente": None,
        "caracteristicas_expediente": None,
        "url_tramite": None,
        "url_ficha_chileatiende": None,
        "cantidad_plataformas": None,
        "alcance_plataformas": None,
        "origen_plataformas": None,
        "autenticacion_usuarios": None,
        "autenticacion_funcionarios": None,
        "firma_electronica": None,
        "practica_notificaciones": None,
        "etapas_notificacion": [{"etapa": "Etapa de inicio", "medio": "Ambos medios"}],
        "usa_notificador_estado": None,
        "requiere_documentos": "Sí",
        "documentos_requeridos": [
            [{"interopera": "No"}, {"documento": "No se encuentra certificado"}, {"documento": "Resolución Sanitaria"}]
        ],
        "requiere_documento_notarial": None,
        "documento_notarial_nombre": None,
        "medio_comunicaciones_oficiales": None,
        "fecha_creacion": "2024-10-24 18:07:19",
        "fecha_actualizacion": "2024-11-07 10:53:20",
        "vigencia": "Vigente",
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
        return {"fecha": FECHA_DATOS, "cantidad": self.cantidad, "instituciones": datetime(2026, 9, 30, 22, 8, 33)}

    async def validador_registro(self, registro_id: int) -> dict[str, Any] | None:
        self.validaciones += 1
        if not any(f["id"] == registro_id for f in self.filas):
            return None
        return {"fecha": FECHA_DATOS, "institucion": datetime(2026, 9, 30, 22, 8, 33)}


def fila_transaccion(**overrides: Any) -> dict[str, Any]:
    """Una fila tal como la devuelve el SELECT del repositorio de transacciones (ya renombrada)."""
    fila: dict[str, Any] = {
        "institucion": {
            "codigo": "PE-AGN-00600",
            "nombre": "Agencia",
            "nivel": "Nivel central",
            "ministerio": "Ministerio",
            "codigo_ministerio": "PE-MIN-00531",
        },
        "estado": "Pendiente",
        "id": 3090,
        "codigo": "TR-AGN00600-00026",
        "nombre": "Postulación al Fondo Chile",
        "vigencia_canal": "Vigente",
        "canal": "Canal digital",
        **{mes: "10" for mes in MESES},
        "total": "120",
        "estado_transaccion": "Informa transacciones",
        "valor_orden": "Agencia",
        "total_filas": 1,
    }
    fila.update(overrides)
    return fila


class FakeTransaccionesRepository:
    def __init__(
        self,
        filas: list[dict[str, Any]],
        registro: dict[str, Any] | None = None,
        instituciones: list[dict[str, Any]] | None = None,
    ) -> None:
        self.filas = filas
        self.registro = registro
        self.instituciones = instituciones if instituciones is not None else [{"id": 600, "codigo": "PE-AGN-00600"}]
        self.pedidos: list[PedidoTransacciones] = []
        self.busquedas: list[BusquedaInstitucion] = []
        self.estados = "md5-estados"
        self.validaciones: list[int] = []

    async def buscar_registro(self, registro_id: int | None, codigo: str | None) -> dict[str, Any] | None:
        return self.registro

    async def buscar_instituciones(self, busqueda: BusquedaInstitucion) -> list[dict[str, Any]]:
        self.busquedas.append(busqueda)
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
