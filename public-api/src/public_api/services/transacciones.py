"""Reglas de transacciones: elegir cómo llamar a la función, validar el año, y paginar."""

from datetime import datetime
from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import Depends

from public_api.core.config import Settings, get_settings
from public_api.core.errors import BadRequest, NotFound
from public_api.repositories.transacciones import (
    TIPO_MUNICIPIOS,
    TIPO_NIVEL_CENTRAL,
    BusquedaInstitucion,
    ConsultaTransacciones,
    FiltrosTransacciones,
    LlamadaFuncion,
    PedidoTransacciones,
    TransaccionesRepository,
)
from public_api.schemas.common import CursorMeta, parse_sort
from public_api.schemas.transacciones import TransaccionesQuery, TransaccionResponse
from public_api.services import cache, cursor
from public_api.services.cache import Condiciones, Revalidacion


class TransaccionesService:
    def __init__(
        self,
        repository: Annotated[TransaccionesRepository, Depends()],
        settings: Annotated[Settings, Depends(get_settings)],
    ) -> None:
        self.repository = repository
        self.anio_min = settings.transacciones_anio_min
        self.zona = ZoneInfo(settings.time_zone)
        self.max_age_s = settings.cache_max_age_s

    async def revalidar(self, query: TransaccionesQuery, condiciones: Condiciones) -> Revalidacion:
        # Primero el año: un año fuera de rango es 400, nunca 304.
        self.validar_anio(query.anio)
        valores = await self.repository.validador(query.anio)
        return cache.revalidar(
            "transacciones",
            query.model_dump(mode="json"),
            [
                valores[nombre]
                for nombre in ("transacciones", "cantidad", "registros", "instituciones", "periodo", "estados")
            ],
            [valores["transacciones"], valores["registros"], valores["instituciones"]],
            self.zona,
            self.max_age_s,
            condiciones,
        )

    async def listar(self, query: TransaccionesQuery) -> tuple[list[TransaccionResponse], CursorMeta]:
        self.validar_anio(query.anio)
        consulta = await self.armar_consulta(query)
        huella = cursor.huella_filtros(consulta)
        posicion = cursor.decodificar(query.cursor, query.sort, huella) if query.cursor else None
        orden = parse_sort(query.sort)
        filas = await self.repository.pagina(
            PedidoTransacciones(
                consulta=consulta,
                orden=orden.campo,
                descendente=orden.descendente,
                limite=query.limit + 1,  # una de más para saber si hay página siguiente
                posicion=posicion,
            )
        )
        pagina = cursor.armar_pagina(filas, query.limit, query.sort, huella, desempate=["id", "canal"])
        total = None if query.cursor else (filas[0]["total_filas"] if filas else 0)
        data = [TransaccionResponse.from_row(fila, query.anio) for fila in pagina.filas]
        meta = CursorMeta(limit=query.limit, count=len(data), total=total, next_cursor=pagina.next_cursor)
        return data, meta

    def validar_anio(self, anio: int) -> None:
        anio_actual = datetime.now(self.zona).year
        if not self.anio_min <= anio <= anio_actual:
            raise BadRequest(
                f"No hay datos publicados para {anio}",
                errors=[{"parameter": "anio", "message": f"Debe estar entre {self.anio_min} y {anio_actual}"}],
            )

    async def armar_consulta(self, query: TransaccionesQuery) -> ConsultaTransacciones:
        """Elige una de las tres formas de llamar a la función según los parámetros que vinieron."""
        filtros = FiltrosTransacciones(
            nombre=query.nombre, estado=query.estado, canal=query.canal, vigencia_canal=query.vigencia_canal
        )
        viene_institucion = query.codigo_institucion is not None or query.nombre_institucion is not None
        viene_registro = query.id is not None or query.codigo is not None
        if viene_institucion or viene_registro:
            return await self.consulta_de_una_institucion(query, filtros)
        if query.tipo_institucion is None:
            raise BadRequest(
                "Falta `tipo_institucion`, una institución (`codigo_institucion`, `nombre_institucion`) o un registro "
                "(`id`, `codigo`). `nombre` solo filtra el resultado: no identifica un registro.",
                errors=[{"parameter": "tipo_institucion", "message": "Obligatorio sin institución ni registro"}],
            )
        tipo = TIPO_NIVEL_CENTRAL if query.tipo_institucion == "Nivel central" else TIPO_MUNICIPIOS
        return ConsultaTransacciones(LlamadaFuncion(tipo, 0, query.anio), filtros)

    async def consulta_de_una_institucion(
        self, query: TransaccionesQuery, filtros: FiltrosTransacciones
    ) -> ConsultaTransacciones:
        """1) el registro, si vino; 2) su institución o la pedida; 3) la función para esa institución."""
        codigo_del_registro = None
        if query.id is not None or query.codigo is not None:
            registro = await self.repository.buscar_registro(query.id, query.codigo)
            if registro is None:
                raise NotFound("Registro no encontrado")
            codigo_del_registro = registro["codigo_institucion"]
            filtros = FiltrosTransacciones(**{**vars(filtros), "id_registro": registro["id"]})
        encontradas = await self.repository.buscar_instituciones(
            BusquedaInstitucion(
                codigo=query.codigo_institucion,
                nombre=query.nombre_institucion,
                codigo_del_registro=codigo_del_registro,
            )
        )
        if not encontradas:
            raise NotFound("Institución no encontrada")
        if len(encontradas) > 1:
            raise BadRequest(
                "`nombre_institucion` coincide con más de una institución: usa `codigo_institucion`",
                errors=[{"parameter": "nombre_institucion", "message": "Coincide con más de una institución"}],
            )
        llamada = LlamadaFuncion(TIPO_NIVEL_CENTRAL, encontradas[0]["id"], query.anio)
        return ConsultaTransacciones(llamada, filtros)
