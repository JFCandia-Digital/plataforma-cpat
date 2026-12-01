"""Reglas de registros: filtros, cursor, total solo en la primera página y conversión de fechas."""

from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import Depends

from public_api.core.config import Settings, get_settings
from public_api.core.errors import NotFound
from public_api.repositories.registros import FiltrosRegistros, PedidoPagina, RegistrosRepository
from public_api.schemas.common import CursorMeta, parse_sort
from public_api.schemas.registros import RegistroResponse, RegistrosQuery
from public_api.services import cache, cursor
from public_api.services.cache import Condiciones, Revalidacion
from public_api.services.cursor import Pagina


class RegistrosService:
    def __init__(
        self,
        repository: Annotated[RegistrosRepository, Depends()],
        settings: Annotated[Settings, Depends(get_settings)],
    ) -> None:
        self.repository = repository
        self.zona = ZoneInfo(settings.time_zone)
        self.max_age_s = settings.cache_max_age_s

    async def revalidar_listado(
        self, query: RegistrosQuery, condiciones: Condiciones, codigo_institucion: str | None = None
    ) -> Revalidacion:
        """El validador es global: los filtros (y el cursor) entran al ETag como parámetros, no a la consulta."""
        valores = await self.repository.validador_listado()
        parametros = {**query.model_dump(mode="json"), "codigo_institucion": codigo_institucion}
        return cache.revalidar(
            "registros",
            parametros,
            [valores["fecha"], valores["cantidad"], valores["instituciones"]],
            [valores["fecha"], valores["instituciones"]],
            self.zona,
            self.max_age_s,
            condiciones,
        )

    async def revalidar_registro(self, registro_id: int, condiciones: Condiciones) -> Revalidacion | None:
        """None si el registro no existe o no se publica: el endpoint sigue y `obtener` responde 404."""
        valores = await self.repository.validador_registro(registro_id)
        if valores is None:
            return None
        return cache.revalidar(
            "registro",
            {"id": registro_id},
            [valores["fecha"], valores["institucion"]],
            [valores["fecha"], valores["institucion"]],
            self.zona,
            self.max_age_s,
            condiciones,
        )

    async def listar(
        self, query: RegistrosQuery, codigo_institucion: str | None = None
    ) -> tuple[list[RegistroResponse], CursorMeta]:
        """Una página del listado. Con `codigo_institucion`, solo los registros de esa institución."""
        filtros = filtros_desde(query, codigo_institucion)
        pagina = await self.pagina(query, filtros)
        # El total solo en la primera página: con filtros sobre respuestas puede tardar ~1,5 s.
        total = None if query.cursor else await self.repository.total(filtros)
        data = [RegistroResponse.from_row(fila, self.zona) for fila in pagina.filas]
        meta = CursorMeta(limit=query.limit, count=len(data), total=total, next_cursor=pagina.next_cursor)
        return data, meta

    async def pagina(self, query: RegistrosQuery, filtros: FiltrosRegistros) -> Pagina:
        huella = cursor.huella_filtros(filtros)
        posicion = cursor.decodificar(query.cursor, query.sort, huella) if query.cursor else None
        orden = parse_sort(query.sort)
        pedido = PedidoPagina(
            filtros=filtros,
            orden=orden.campo,
            descendente=orden.descendente,
            limite=query.limit + 1,  # una de más para saber si hay página siguiente
            posicion=posicion,
        )
        filas = await self.repository.pagina(pedido)
        return cursor.armar_pagina(filas, query.limit, query.sort, huella, desempate=["id"])

    async def obtener(self, registro_id: int) -> RegistroResponse:
        fila = await self.repository.obtener(registro_id)
        if fila is None:
            raise NotFound("Registro no encontrado")
        return RegistroResponse.from_row(fila, self.zona)


def filtros_desde(query: RegistrosQuery, codigo_institucion: str | None) -> FiltrosRegistros:
    return FiltrosRegistros(
        id=query.id,
        codigo=query.codigo,
        nombre=query.nombre,
        tipo_id=query.tipo_id,
        tipo_descripcion=query.tipo_descripcion,
        estado=query.estado,
        vigencia=query.vigencia,
        usa_notificador_estado=query.usa_notificador_estado,
        requiere_otras_fuentes=query.requiere_otras_fuentes,
        pago_asociado=query.pago_asociado,
        tipo_usuario=query.tipo_usuario,
        nivel_digitalizacion=query.nivel_digitalizacion,
        tipo_expediente=query.tipo_expediente,
        interesados_acceden_expediente=query.interesados_acceden_expediente,
        firma_electronica=query.firma_electronica,
        practica_notificaciones=query.practica_notificaciones,
        requiere_documentos=query.requiere_documentos,
        medio_comunicaciones_oficiales=query.medio_comunicaciones_oficiales,
        ingreso_solicitudes=query.ingreso_solicitudes,
        codigo_institucion=codigo_institucion,
    )
