import logging, json
from typing import Dict, List
from backend.shared.db_connector.connector import DbConnector
from enum import Enum
from pypika import Query, Schema, Case, JoinType, Order
from pypika import PostgreSQLQuery as Query
from pypika import functions as fn
from datetime import datetime
import pytz
from backend.modules.reporte.utils.statistics_rows import index_or_none, tipo_pa_label

logger = logging.getLogger(__name__)
db = DbConnector()
PA_TYPES = ("PA", "PT", "TR")


def add_where_clause(query: str, conditions: List[str]) -> str:
    """
    Add a where clause to a given query using the and operator.

    :param query: The query to add the where clause.
    :param conditions: The conditions to add to the where clause.
    :return: The query with the where clause.
    """
    if not conditions:
        return query

    where_clause = " and ".join(conditions)
    return f"{query} where {where_clause}"


def get_available_month() -> List[int]:
    query = """
    select mes as mes_id,
    case
        when mes = 1 then 'Enero'
        when mes = 2 then 'Febrero'
        when mes = 3 then 'Marzo'
        when mes = 4 then 'Abril'
        when mes = 5 then 'Mayo'
        when mes = 6 then 'Junio'
        when mes = 7 then 'Julio'
        when mes = 8 then 'Agosto'
        when mes = 9 then 'Septiembre'
        when mes = 10 then 'Octubre'
        when mes = 11 then 'Noviembre'
        when mes = 12 then 'Diciembre'
        else 'indefinido'
    end as mes
    from  historico.historicos_procedimientos
    group by mes order by mes asc
    """
    with db as con:
        result = con.execute(query).fetchall() or []
        return [row for row in result]


def get_available_years(report_name: str) -> List[int]:
    """
    Get available years from the CPAT database. The years in which there is
    at least one period created.
    """
    if report_name == "Consolidado de transacciones":
        query = """select anio as "YEAR" from cpat.transacciones group by anio order by anio asc"""
    elif report_name == "Histórico de procedimientos administrativos y tramitaciones":
        query = """select anio as "YEAR" from  historico.historicos_procedimientos group by anio order by anio asc"""
    else:
        query = """select distinct EXTRACT(year from p.fecha_inicio)::INTEGER as "YEAR" from cpat.periodos p"""

    with db as con:
        result = con.execute(query).fetchall() or []
        return [row["YEAR"] for row in result]


def get_available_periods_brecha() -> List[int]:
    """
    Get available years from the CPAT database. The years in which there is
    at least one period created.
    """
    query = """
    select p.id, p.nombre as periodo from cpat.periodos p
    join cpat.brechas_instituciones bi on p.id = bi.id_periodo
    group by p.id, p.nombre
    order by p.id desc
    """
    with db as con:
        result = con.execute(query).fetchall() or []
        return [row for row in result]


def get_available_historic_dates() -> List[str]:
    month_info = get_available_month()
    month_map = {m["mes_id"]: m["mes"] for m in month_info}

    query = """
        SELECT anio AS "YEAR", mes AS "MONTH"
        FROM historico.historicos_procedimientos
        WHERE anio IS NOT NULL AND mes IS NOT NULL
        GROUP BY anio, mes
        ORDER BY anio DESC, mes DESC
    """
    with db as con:
        result = con.execute(query).fetchall() or []
        formatted_dates = []
        for row in result:
            year = row["YEAR"]
            month_name = month_map.get(row["MONTH"])
            if year and month_name:
                formatted_dates.append({"year": year, "month": row["MONTH"], "label": month_name})
        return formatted_dates


def get_alternative_labels(ids: List[int]) -> List[str]:
    """
    Get a single alternative labels from the CPAT database.

    :param ids: The list of alternative ids.
    :return: The list of alternative labels.

    Returns:
        List[str]: The list of alternative labels.
    """
    # logger.info(f"Getting alternative labels for ids: {ids}")
    query = """select a.labels from cpat.alternativas a where a.id_alternativa = any(%s);"""
    with db as con:
        result = con.execute(query, [ids]).fetchall() or []
        alternative_labels = [row["labels"] for row in result]
        return alternative_labels


# Create a new function that pull all the alternative labels and returns them as a dictionary
def get_alternative_labels_dict() -> Dict[int, str]:
    """
    Get all alternative labels from the CPAT database.

    :param ids: The list of alternative ids.
    :return: The list of alternative labels.
    """
    query = """select a.id_alternativa, a.labels from cpat.alternativas a;"""
    with db as con:
        result = con.execute(query).fetchall() or []
        return {row["id_alternativa"]: row["labels"] for row in result}


def get_dti_institutions():  # -> List[Dict[str, int | str]]:
    """
    Return a list of institutions (OAE) filtered by the digital transformation
    indicator (DTI).

    :return: The list of DTI institutions.
    """
    # logger.info('Getting DTI institutions')
    query = """
    select i.id as "ID", i.descripcion as "NAME", i.codigo_seguimiento as "CODE"
    from cpat.instituciones i
    where i.indicador_transformacion_digital
    and i.vigente
    order by i.id asc;
    """
    with db as con:  # don't change this line
        institutions = con.execute(query).fetchall() or []
        logger.info(f"Found {len(institutions)} DTI institutions")
        return institutions


def get_instituciones_por_id(id):
    """
    :return: lista de instituciones
    """
    query = """
            select i.id as "ID", i.descripcion as "NAME", i.codigo_seguimiento as "CODE", i.codigo as "CODIGO"
            from cpat.instituciones i
            where i.id = %s;
            """
    with db as con:
        institutions = con.execute(query, (id,)).fetchone() or []
        return institutions


def get_institutions_indicador_vigente():  # -> List[Dict[str, int | str]]:
    """
    instituciones por indicador de transformacion vigente
    """
    query = """
    select i.id as "ID", i.descripcion as "NAME", i.codigo_seguimiento as "CODE", i.codigo as "CODIGO"
    from cpat.instituciones i
    where i.indicador_transformacion_digital
    and i.vigente
    order by i.id asc;
    """

    with db as con:
        institutions = con.execute(query).fetchall() or []
        return institutions


def get_institutions_counter() -> int:
    """
    Return the total of institutions (OAE) in the CPAT database.

    :return: The total of institutions.
    """
    query = """select count(*) as "COUNT" from cpat.instituciones;"""
    with db as con:
        result = con.execute(query).fetchone() or {}
        return result.get("COUNT", 0)


def get_question_ids() -> List[int]:
    """
    Get question ids from the CPAT database.

    Example:
        >>> get_question_ids()
        [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
    """
    query = """select q.id_pregunta as "ID" from cpat.preguntas q order by q.secuencia"""
    with db as con:
        result = con.execute(query).fetchall() or []
        return [row["ID"] for row in result]


def get_total_pa_counter(oae_filter: List[int], year=None) -> Dict[str, int]:
    """
    Return the counters for the total of PAs grouped by type.

    :param oae_filter: The list of OAEs to filter.
    :param year: The year to filter.
    :return: The counters for the total of PAs grouped by type.
    """
    counters = dict.fromkeys(PA_TYPES, 0)
    query = """select pa.tipo_procedimiento, count(*) from cpat.procedimiento_administrativo pa """
    where_conditions = []
    if oae_filter:
        where_conditions.append("pa.id_institucion = any(%s)")
    if year is not None:
        where_conditions.append(f"EXTRACT(year from pa.fecha_creacion) = {year}")

    query = add_where_clause(query, where_conditions) + " group by pa.tipo_procedimiento;"
    with db as con:
        result = con.execute(query, [oae_filter]).fetchall() or []
        for counter in result:
            counters[counter["tipo_procedimiento"]] = counter.get("count", 0)

    return counters


def get_institutions_by_profile(rut: int, oae: int, profile: int) -> List[int]:
    """
    Return a list of institutions (OAE) for a given RUT and OAE.
    :param rut: The RUT to search.
    :param oae: The OAE to search.
    :param profile: The profile level.
    :return: The list of institutions.
    """
    oae_list = []
    if profile != 0:
        # logger.info('Obteniendo instituciones')
        query = """
        select i.id as "ID"
        from cpat.instituciones i
        join cpat.usuarios_instituciones_perfiles uip on uip.oae_id = i.id
        where uip.rut = %s and uip.oae_id = %s;
        """
        query_data = (rut, oae)
        if profile in {1, 7}:  # Ministerial guest / Administrator
            query = """
            select i.id as "ID"
            from cpat.instituciones i
            join cpat.usuarios_instituciones_perfiles uip on uip.oae_id = i.id or uip.oae_id = i.padre
            where uip.rut = %s and uip.oae_id = %s;
            """

        with db as con:
            institutions = con.execute(query, query_data).fetchall() or []
            for institution in institutions:
                oae_list.append(institution["ID"])

    return oae_list


def is_dti_institution(oae: int) -> bool:
    """
    Return whether an institution (OAE) is a DTI institution or not.

    :param oae: The OAE to search.
    :return: True if the OAE is a DTI institution, False otherwise.
    """
    query = """select i.indicador_transformacion_digital as "DTI" from cpat.instituciones i where i.id = %s;"""
    with db as con:
        result = con.execute(query, (oae,)).fetchone() or {}
        return result.get("DTI", False)


def resume_institution() -> List[Dict]:
    """
    Consulta que tiene en cuenta las instituciones formalizadas (estado 4)  durante el último periodo
    """
    # logger.info('Getting resume institution...')

    query_period = """
            select p1.periodo_id, p2.nombre,
                (
                    select count(*)
                    from cpat.periodos_instituciones p3
                    join cpat.periodos p4 on p3.periodo_id = p4.id
                    where p3.periodo_id = (select max(id) from cpat.periodos)
                ) as total_registros,
                (
                    select count(*)
                    from cpat.periodos_instituciones p5
                    join cpat.periodos p6 on p5.periodo_id = p6.id
                    where p5.estado in (4,5,7) and p5.periodo_id = (select max(id) from cpat.periodos)
                ) as total_completados
            from cpat.periodos_instituciones p1
            join cpat.periodos p2 on p1.periodo_id = p2.id
            where p1.periodo_id = (select max(id) from cpat.periodos)
            limit 1;
    """

    # Consulta que tiene en cuenta los tramites que cumplen según condiciones por las instituciónes
    query_digital = """
        select
            SUM (
                CASE
                    WHEN pa.digital = true THEN 1
                    ELSE 0
                END
            ) as total_pa_digital,
            SUM (
                CASE
                    WHEN pa.id is not null THEN 1
                    ELSE 0
                END
            ) as total_pa
        from cpat.procedimiento_administrativo pa
        where pa.activo = true AND pa.estado in ('Completado','Pendiente');
    """

    try:
        with db as con:
            result = con.execute(query_period).fetchall() or []
            # Realizar la transformación de salida
            esquema = [
                {
                    "indicators": [
                        {
                            "id": 0,
                            "name": f"Estado de instituciones en período {entry['nombre']}",
                            "value": entry["total_completados"],
                            "percent": (entry["total_completados"] / entry["total_registros"]) * 100
                            if entry["total_registros"] != 0
                            else 0,
                            "total": entry["total_registros"],
                        }
                    ]
                }
                for entry in result
            ]

            result2 = con.execute(query_digital).fetchone() or []
            digitalizacion = {
                "id": 1,
                "name": "Digitalización de Procedimientos Administrativos y Trámites",
                "value": result2["total_pa_digital"],
                "percent": round(result2["total_pa_digital"] / result2["total_pa"] * 100, 2)
                if result2["total_pa"] != 0
                else 0,
                "total": result2["total_pa"],
            }

            esquema[0]["indicators"].append(digitalizacion)

            # logger.info(f'Retornando esquema: {esquema}')
            return esquema
    except Exception as e:
        logger.exception(f"error resume_institution {e}")
        return []


def total_pa(oae: int = None, type_pa: list = None, isOptional: bool = False) -> int:
    """
    Se reutiliza function para lo del admin, se pasan a opcional los params para evitar duplicar código, de este modo hará una consulta general o especifica por institución
    """
    # logger.info('Entering total_pa().')

    # Change-log:
    # - 31/01/24: se refactoriza la condicion para oae_condition

    oae_condition = None

    query = """
        select pa.id_institucion , pa.id,r.id_pregunta , r.indice , r.id_alternativa, r.metadata, pa.tipo_procedimiento
            from cpat.respuestas r
        inner join cpat.procedimiento_administrativo pa
        on pa.id = r.id_procedimiento
        """

    query += f"""
        where
            r.id_alternativa in (88,  -- Nivel 5
            118, -- Identidad digital: Clave única
            117, -- Identidad digital: No utiliza mecanismo de autenticación
            140, -- Solicita datos documentos, pregunta 42, alernativa 140 (si)
            142, -- Solicita datos documentos, pregunta 42, alernativa 142 (No).  Pasa directo
            -- Expediente electrónico
            103, -- (pregunta id 28): alternativa 103 Expediente electronico
            104, -- (pregunta id 28): alternativa 104 Ambos
            -- Soporte electrónico
            181, -- alternativa Todas las etapas
            -- Indique en que forma se solicita la informacion (Pregunta id 43) 145,
            145,144,143, -- alternativa 145: Interopero electronicamente
            -- Si inreropero que medio utilizo ? (pregunta id 91)
            213, -- Utiliza pisse, alternativa 213
            -- indique si realiza notificaciones practicadas si(126)/no(127)
            126,  -- Si, alternativa 126 = si (validar otro campos)
            127,  -- No, alternativa 126 = no (pasa directo)
            --- Solo en caso de que este presenta la 126, se deben incluir las etapas y sus alternativas.
            128,129,130,  -- Pregunta 36 //Etapa Inicio, Etapa Instrucción, Etapa Finalización
            132,133,     -- Pregunta 27 Depende de la alternativa 128 Medios electronicos, ambos medios Inicio
            203, 205,      -- Pregunta 73 Depende de la alternativa 129 Medios electronicos, ambos medios Intruccion
            206,204,	  -- Pregunta 74 Depende de la alternativa 130 Medios electronicos, ambos medios Finalización
            --Datos y Documentos
            215, 218,
            248,246, 250
        ) and -- Debe haber seleccionado clave unica y/o Clave tributaria
        pa.estado in ('Pendiente','Completado')
    """

    if oae:
        oae_condition = "AND pa.id_institucion = any(%s)"
        query += oae_condition

    # logger.info(f'Query to be executed: {query}')

    with db as con:
        result = None
        if oae:
            result = con.execute(query, [oae]).fetchall() or {}
        else:
            result = con.execute(query).fetchall() or {}

        # #Filtro por PA
        resto = filter_by_procedure(result, type_pa)

        # #Filtro nivel 5
        resto = filter_by_alternativa(result, [88], resto.keys())

        # Filtro No utiliza mecanismo de autenticación  o clave unica, 117 y 118
        resto = filter_by_alternativa(result, [118, 117], resto.keys())

        # Filtrar el expediente electronico, debe
        if not isOptional:
            resto = filter_by_alternativa(result, [103, 104], resto.keys())
            # logger.info(f'Expe. Electronico: {resto}')

        # Filtrar los que tienen soporte electronico
        resto = filter_by_alternativa(result, [181], resto.keys())
        # logger.info(f'Soporte electro: {resto}')
        """
        Filtro por si notifico electronicamente. Si no notifico entonces
        paso la validación, no se filtran PA. Si es si, se valida que la pregunta
        Indique en que etapa notifica se valida.
        El mismo set de PA que llegan en este punto se van en 2 sets.
        * Filtro notificaciones: si = 126 y no = 127
        """
        # Los que no notifican electronicamente
        no_notifico = filter_by_alternativa(result, [127], resto.keys())
        # logger.info(f'No notifico: {no_notifico}')

        """
        se validan los controles inicio, instrucción y finalización que cada
        uno de ellos sean las opciones "ambos medios y solo medios electronicos"
        """
        si_notifico = filter_by_alternativa(result, [126], resto.keys())
        # logger.info(f'Si notifico: {si_notifico}')
        """
        Esquema de id de alternativas, El orden cardinal es:
        pregunta:
        [ is_pregunta, alternativa_ambas, altenativas_solo_medios ]
        """
        universo = check_opciones_iif(result, si_notifico)

        no_notifico.update(universo)
        # logger.info(f'Merged: {no_notifico}')
        # logger.info('========================================')
        """
        Solicita datos o documentos de otros organismos
        Si no solicita, entonces no se valida los medios.
        So se solicita, se debe verificar que interopere electronicamente
        """

        # Opcion no solicito documentos
        no_solicito = filter_by_alternativa(result, [142], resto.keys())
        # logger.info(f'Datos y Doc, No: {no_solicito}')
        # Opcion si solicito documentos. Este pasa otros filtros adicionales.
        si_solicito = filter_by_alternativa(result, [140], resto.keys())
        # logger.info(f'Datos y Doc, No: {no_solicito}')
        """
        Verificamos que todos los controles son interopero electronicamente. Si no se
        cumplen todas las condiciones el PA no pasa el filtro. Por lo que no se
        harán las siguienes validaciones
        """
        interop_elect = check_opciones(result, si_solicito)
        set_datos = {}
        if len(interop_elect) != 0:
            """
            De los que solicitan documentos validar que sean pisse, y esten llenos los dos
            campos siguientes.
            """
            usan_pisee = filter_by_alternativa(result, [213], interop_elect.keys())  # 213- Utiliza PISEE
            # logger.info(f'Uso Pisse: {usan_pisee}')
            """Verificar que la alternativa 216 contenga datos"""

            inst_pisee = check_seleccione_inst_pisee(result, [215], usan_pisee)  # 215 - Usuario completad el dato
            # logger.info(f'Institucion pisse: {inst_pisee}')

            set_datos = check_seleccione_inst_pisee(result, [218], inst_pisee)  # 218 - Usuario completad el dato
            # logger.info(f'set de datos: {inst_pisee}')

        no_solicito.update(set_datos)
        # logger.info(f'Merge: {no_solicito}')
        if not isOptional:
            envio_coms = filter_by_alternativa(
                result, [248, 246, 250], no_solicito.keys()
            )  # 246 - Doc digital, 248 - Doc propio y Digital . 250 - No considera
            result = len(envio_coms.keys())
        else:
            result = len(no_solicito.keys())

        return result


def filter_by_procedure(data_set, alt: list, keys: list = None) -> dict:
    if keys is None:
        return {item["id"]: True for item in data_set if item["tipo_procedimiento"] in alt}
    return {item["id"]: True for item in data_set if item["tipo_procedimiento"] in alt and item["id"] in keys}


def filter_by_alternativa(data_set, alt: list, keys: list = None) -> dict:
    if keys is None:
        return {item["id"]: True for item in data_set if item["id_alternativa"] in alt}
    return {item["id"]: True for item in data_set if item["id_alternativa"] in alt and item["id"] in keys}

    # TODO: A Revisar


def check_opciones_iif(result, si_notifico):
    esquema = {
        "Inicio": [128, 132, 133],  # 128 - Etapa de Inicio, 132 - Solo medios electronicos, 133 - Ambos medios
        "Instruccion": [
            129,
            203,
            205,
        ],  # 129 - Etapa de Instruccion, 203 - Solo medios electronicos, 205 - Ambos medios
        "finalizacion": [
            130,
            206,
            204,
        ],  # 130 - Etapa de finalizacion, 204 - Solo medios electronicos, 206 - Ambos medios
    }

    universo = filter_by_alternativa(result, [128, 132, 133], si_notifico.keys())
    for label, alt in esquema.items():
        # Solo seleccionan si inicio, instrucción, o finalización
        cumplen = filter_by_alternativa(result, [alt[0]], si_notifico.keys())
        if len(cumplen.items()) > 0:
            opciones_ok = filter_by_alternativa(result, alt[1:], si_notifico.keys())
            # logger.info(f'{label} -> {opciones_ok}')
            universo = {k: v for k, v in universo.items() if k in opciones_ok.keys()}  # Se eliminan Id que no cumplen
            # logger.info(f'Cumplen: {cumplen}')
    return universo


def check_seleccione_inst_pisee(data_set, id_alt, usan_pisee):
    # logger.info('check_seleccione_inst_pisee')
    def check_contenido(metadata):
        data = json.loads(metadata)
        # logger.info(data)
        if "texto_libre" in data and data["texto_libre"]:
            return True
        else:
            return False

    return {
        item["id"]: True
        for item in data_set
        if item["id_alternativa"] in id_alt and item["id"] in usan_pisee and check_contenido(item["metadata"])
    }


# TODO: A Revisar
def check_opciones(data_set, keys):
    """
    #Seleccionar todas las multiples respuestas del primer control: interopero, no interopero o manual.
    #Descartar el registro si no son todas interopero. Pregunta 43, alternavitas:
    # 145:  Interopero
    # 144: Manual
    # 143: No interopero
    """
    eliminar = {item["id"]: True for item in data_set if item["id_alternativa"] in [144, 143] and item["id"] in keys}
    # logger.info(f'Eliminar {eliminar}')
    for k, v in eliminar.items():
        keys.pop(k)  # eliminar keys desde la lista de candidatos
    # logger.info(keys)
    return keys


class TiposTramites(Enum):
    PA = "Procedimientos administrativos"
    OT = "Otras tramitaciones"
    TPA = "Total de procedimientos administrativos y otras tramitaciones"
    PAD = "Procedimientos administrativos digitales"
    OTD = "Otras tramitaciones digitales"
    TPAD = "Total de procedimientos administrativos y otras tramitaciones digitales"


class TipoMecanismoAD(Enum):
    NRAD = "No se requiere autenticar digitalmente al usuario"
    NUMA = "No utiliza mecanismo de autenticación"
    UCT = "Utiliza Clave Tributaria"
    UCU = "Utiliza ClaveÚnica"
    UMAP = "Utiliza un mecanismo de autenticación propio"
    UMAPA = "Utiliza un mecanismo de autenticación propio aprobado por SGD"


def get_estadisticas(id_institucion=None):
    """
    Return un listado de indicadores.
    :param id_institucion: id de institucion a consultar por defecto vacia.
    :return: resultado de indicadores.
    """

    # logger.info('Obteniendo estadisticas')
    query_data = id_institucion if id_institucion is not None else None
    query = """
    select
        SUM (
            CASE
                WHEN pa.tipo_procedimiento in ('PA','PT') THEN 1
                ELSE 0
            END
        ) as PA,
        SUM (
            CASE
                WHEN pa.tipo_procedimiento in ('TR')THEN 1
                ELSE 0
            END
        ) as OT,
        SUM (
            CASE
                WHEN pa.tipo_procedimiento in ('PA','PT','TR') THEN 1
                ELSE 0
            END
        ) as TPA,
        SUM (
            CASE
                WHEN (pa.tipo_procedimiento in ('PA','PT')) and (pa.digital = true) THEN 1
                ELSE 0
            END
        ) as PAD,
        SUM (
            CASE
                WHEN (pa.tipo_procedimiento in ('TR')) and (pa.digital = true) THEN 1
                ELSE 0
            END
        ) as OTD,
        SUM (
            CASE
                WHEN (pa.tipo_procedimiento in ('PA','PT','TR')) and (pa.digital = true) THEN 1
                ELSE 0
            END
        ) as TPAD
    from cpat.procedimiento_administrativo pa
    where pa.activo = true AND pa.estado in ('Completado','Pendiente')
    """
    if query_data is not None:
        query += f" and pa.id_institucion = %s"

    with db as con:
        if query_data is None:
            resultado = con.execute(query).fetchone()
        else:
            resultado = con.execute(query, (query_data,)).fetchone()
    if resultado is not None:
        nominas = []
        nominas_values = {}
        digitales = []
        items = {}
        for key, value in resultado.items():
            tipo_tramite = key.upper()
            if (
                tipo_tramite == TiposTramites.PA.name
                or tipo_tramite == TiposTramites.OT.name
                or tipo_tramite == TiposTramites.TPA.name
            ):
                nominas.append({"name": TiposTramites[tipo_tramite].value, "value": value, "percent": None})
                nominas_values.update({TiposTramites[tipo_tramite].value: value})
            else:
                digitales.append({"name": TiposTramites[tipo_tramite].value, "value": value, "percent": None})

        for item in digitales:
            if item["value"] == 0:
                item.update({"percent": 0})
            elif item["value"] is not None:
                valor = nominas_values[item["name"].replace(" digitales", "")]
                divisor = valor if valor is not None and valor > 0 else 1
                porcentaje = round((item["value"] * 100) / divisor, 2) if valor is not None and valor != 0 else 1
                item.update({"percent": porcentaje})

        resultado_salida = {
            "items": [
                {"id": 1, "name": "Nómina", "view": "general", "indicators": nominas.copy()},
                {"id": 2, "name": "Digitalización", "view": "general", "indicators": digitales.copy()},
            ]
        }
    else:
        resultado_salida = {"items": []}

    return resultado_salida


def get_status_institution(oae=None, profile=None):
    query = """select * from cpat.f_estado_institucion(%s, %s);"""
    query_data = (oae, profile)
    with db as con:
        result = con.execute(query, query_data).fetchone()
        return result.get("f_estado_institucion", False)


def get_statictis_general(oae_id):

    # querys
    querys = querys_statistics()
    query_statistics = querys["query_statistics"]
    query_interop = querys["query_interop"]
    query_trx = querys["query_trx"]
    query_trx_anios = querys["query_trx_anios"]
    query_etapas_notificador = querys["query_etapas_notificador"]

    # lambdas
    generar_key = lambda row: "Nulos" if row is None else row
    estructura_base = lambda lista: [0 for i in lista]
    estructura_barras = lambda lista, cantidad: [
        {"label": item, "data": [0] * cantidad, "backgroundColor": colores[index]} for index, item in enumerate(lista)
    ]

    # labels
    labels = labels_struct_statistics(oae_id)
    registros_lbl_ = labels["registros_lbl_"]
    registros_lbl = labels["registros_lbl"]
    avance_lbl = labels["avance_lbl"]
    comunicaciones_lbl = labels["comunicaciones_lbl"]
    tipo_expediente_lbl = labels["tipo_expediente_lbl"]
    acceso_expediente_lbl = labels["acceso_expediente_lbl"]
    solicitudes_lbl = labels["solicitudes_lbl"]
    notificaciones_lbl = labels["notificaciones_lbl"]
    medios_notificacion_lbl = labels["medios_notificacion_lbl"]
    mecanismo_auth_lbl = labels["mecanismo_auth_lbl"]
    interop_datos_requeridos_lbl = labels["interop_datos_requeridos_lbl"]
    interop_estado_interoperabilidad_lbl = labels["interop_estado_interoperabilidad_lbl"]
    interop_datos_documentos_lbl = labels["interop_datos_documentos_lbl"]
    interop_medio_interopera_lbl = labels["interop_medio_interopera_lbl"]
    trx_canales_fecha_lbl = labels["trx_canales_fecha_lbl"]
    trx_canales_lbl = labels["trx_canales_lbl"]
    trx_anios_lbl = labels["trx_anios_lbl"]
    etapas_notificador_lbl = labels["etapas_notificador_lbl"]
    expediente_lbl = labels["expediente_lbl"]

    # definiciones
    colores = ["#6929C4", "#000070", "#009D9A", "#90F09A", "#90E6F0", "#4CD398", "#984CD3"]
    parametro = ["", str(oae_id), ""]
    meses = {
        "1": "Ene",
        "2": "Feb",
        "3": "Mar",
        "4": "Abr",
        "5": "May",
        "6": "Jun",
        "7": "Jul",
        "8": "Ago",
        "9": "Sep",
        "10": "Oct",
        "11": "Nov",
        "12": "Dic",
    }
    cantidad_registros = 0

    # estructuras totales
    total_registros = estructura_base(registros_lbl_)
    total_avance_dig = estructura_barras(registros_lbl_, len(avance_lbl))
    total_comunicacion = estructura_barras(registros_lbl, len(comunicaciones_lbl))
    total_tipo_expediente = estructura_barras(registros_lbl, len(tipo_expediente_lbl))
    total_acceso_expediente = estructura_barras(registros_lbl, len(acceso_expediente_lbl))
    total_solicitudes = estructura_barras(registros_lbl, len(solicitudes_lbl))
    total_notificaciones = estructura_base(notificaciones_lbl)
    total_medios_notificacion = estructura_barras(registros_lbl, len(medios_notificacion_lbl))
    total_mecanismos_auth = estructura_barras(registros_lbl, len(mecanismo_auth_lbl))
    total_datos_requeridos = estructura_base(interop_datos_requeridos_lbl)
    total_estado_interoperabilidad_lbl = estructura_barras(registros_lbl, len(interop_estado_interoperabilidad_lbl))
    total_interop_datos_documentos_lbl = estructura_barras(registros_lbl, len(interop_datos_documentos_lbl))
    total_medio_inter_lbl = estructura_barras(registros_lbl, len(interop_medio_interopera_lbl))
    total_etapas_notificador = estructura_barras(registros_lbl, len(etapas_notificador_lbl))
    total_expediente = estructura_barras(registros_lbl, len(expediente_lbl))

    try:
        with db as con:
            data = con.execute(query_statistics, (parametro,)).fetchall() or []

            for item in data:
                tipo_registro = item.get("tipo_registro") if item else None
                tipo_key = generar_key(tipo_pa_label(tipo_registro))
                index_registros = index_or_none(registros_lbl_, tipo_key)
                if index_registros is None:
                    continue
                index_tipo = index_registros
                # Cifras Generales - Total registros y avance de difitalizacion
                total_registros[index_registros] += 1

                # avance
                nivel_digitalizacion = item["nivel_digitalizacion"]
                if nivel_digitalizacion:
                    index_nivel = index_or_none(avance_lbl, generar_key(nivel_digitalizacion))
                    if index_nivel is not None:
                        total_avance_dig[index_tipo]["data"][index_nivel] += 1

                if not tipo_registro is None and tipo_registro != "Otra Tramitación":
                    # notificaciones
                    notificaciones = item["notificaciones"]
                    if item["notificaciones"]:
                        index_notificaciones = index_or_none(notificaciones_lbl, generar_key(notificaciones))
                        if index_notificaciones is not None:
                            total_notificaciones[index_notificaciones] += 1

                    # interop ingreso datos requeridos
                    datos_documentos_en_oae = item["datos_documentos_en_oae"]
                    if datos_documentos_en_oae:
                        index_datos_requeridos = index_or_none(
                            interop_datos_requeridos_lbl, generar_key(datos_documentos_en_oae)
                        )
                        if index_datos_requeridos is not None:
                            total_datos_requeridos[index_datos_requeridos] += 1

                        # estado interop
                        if datos_documentos_en_oae == "Sí":
                            # estado interop
                            estado_interop = item["estado_interop"]
                            if estado_interop:
                                index_estado_interop = index_or_none(
                                    interop_estado_interoperabilidad_lbl, generar_key(estado_interop)
                                )
                                if index_estado_interop is not None:
                                    total_estado_interoperabilidad_lbl[index_tipo]["data"][index_estado_interop] += 1

                    # nivel digitalización
                    # mecanismos
                    if tipo_registro == "Procedimiento administrativo de función específica":
                        cantidad_registros += 1
                        index_tipo_fe = index_or_none(registros_lbl, tipo_pa_label(tipo_registro))
                        if index_tipo_fe is not None:
                            if item["autenticacion_no_utiliza"]:
                                index_auth = index_or_none(mecanismo_auth_lbl, TipoMecanismoAD.NUMA.value)
                                if index_auth is not None:
                                    total_mecanismos_auth[index_tipo_fe]["data"][index_auth] += 1

                            if item["autenticacion_claveunica"]:
                                index_auth = index_or_none(mecanismo_auth_lbl, TipoMecanismoAD.UCU.value)
                                if index_auth is not None:
                                    total_mecanismos_auth[index_tipo_fe]["data"][index_auth] += 1

                            if item["autenticacion_clave_tributaria"]:
                                index_auth = index_or_none(mecanismo_auth_lbl, TipoMecanismoAD.UCT.value)
                                if index_auth is not None:
                                    total_mecanismos_auth[index_tipo_fe]["data"][index_auth] += 1

                            if item["autenticacion_mecanismo_propio"]:
                                index_auth = index_or_none(mecanismo_auth_lbl, TipoMecanismoAD.UMAP.value)
                                if index_auth is not None:
                                    total_mecanismos_auth[index_tipo_fe]["data"][index_auth] += 1

                            if item["autenticacion_mecanismo_propio_aprobado"]:
                                index_auth = index_or_none(mecanismo_auth_lbl, TipoMecanismoAD.UMAPA.value)
                                if index_auth is not None:
                                    total_mecanismos_auth[index_tipo_fe]["data"][index_auth] += 1

                            if item["autenticacion_no_requiere"]:
                                index_auth = index_or_none(mecanismo_auth_lbl, TipoMecanismoAD.NRAD.value)
                                if index_auth is not None:
                                    total_mecanismos_auth[index_tipo_fe]["data"][index_auth] += 1

                    # comunicación
                    medio_comunicaciones_oficiales_oae = item["medio_comunicaciones_oficiales_oae"]
                    if medio_comunicaciones_oficiales_oae:
                        index_comunicacion = index_or_none(
                            comunicaciones_lbl, generar_key(medio_comunicaciones_oficiales_oae)
                        )
                        if index_comunicacion is not None:
                            total_comunicacion[index_tipo]["data"][index_comunicacion] += 1

                    # tipo expediente
                    tipo_expediente = item["tipo_expediente"]
                    if tipo_expediente:
                        index_expediente = index_or_none(tipo_expediente_lbl, generar_key(tipo_expediente))
                        if index_expediente is not None:
                            total_tipo_expediente[index_tipo]["data"][index_expediente] += 1

                    if tipo_expediente == "Expediente con documentos en formato electrónico":
                        # expendiente
                        index_expediente = (
                            expediente_lbl.index("Cumple")
                            if (
                                item["exp_elect_digi_doc"]
                                and item["exp_elect_repo_doc"]
                                and item["exp_elect_meta_doc"]
                                and item["exp_elect_meta_exp"]
                                and item["exp_elect_gestor_exp"]
                                and item["exp_elect_traza_exp"]
                            )
                            else expediente_lbl.index("No Cumple")
                        )

                        total_expediente[index_registros]["data"][index_expediente] += 1

                        # acceso
                        acceso_expediente = item["acceso_expediente"]
                        if acceso_expediente:
                            index_acceso = index_or_none(acceso_expediente_lbl, generar_key(acceso_expediente))
                            if index_acceso is not None:
                                total_acceso_expediente[index_tipo]["data"][index_acceso] += 1

                    # medios_utilizados_en_etapas
                    estado_notificacion = item["estado_notificacion"]
                    if estado_notificacion:
                        index_medios_ntf = index_or_none(medios_notificacion_lbl, generar_key(estado_notificacion))
                        if index_medios_ntf is not None:
                            total_medios_notificacion[index_tipo]["data"][index_medios_ntf] += 1

                    # ingreso solicitudes
                    inicio_solicitud = item["inicio_solicitud"]
                    if inicio_solicitud:
                        index_solicitudes = index_or_none(solicitudes_lbl, generar_key(inicio_solicitud))
                        if index_solicitudes is not None:
                            total_solicitudes[index_tipo]["data"][index_solicitudes] += 1

            data_interop = con.execute(query_interop, (parametro,)).fetchall() or []
            for item_interop in data_interop:
                tipo_registro_interop = item_interop["tipo_registro"]

                if not tipo_registro_interop is None and tipo_registro_interop != "Otra Tramitación":
                    index_interop_registro = index_or_none(
                        registros_lbl, generar_key(tipo_pa_label(item_interop["tipo_registro"]))
                    )
                    if index_interop_registro is None:
                        continue

                    # medios requeridos interop
                    medios = item_interop["medios"]
                    if medios:
                        index_interop_datos_doc = index_or_none(interop_datos_documentos_lbl, generar_key(medios))
                        if index_interop_datos_doc is not None:
                            total_interop_datos_documentos_lbl[index_interop_registro]["data"][
                                index_interop_datos_doc
                            ] += 1

                    # medios utilizados interop
                    medio_interop = item_interop["medio_interop"]
                    if medio_interop:
                        index_interop_medio_interop = index_or_none(
                            interop_medio_interopera_lbl, generar_key(medio_interop)
                        )
                        if index_interop_medio_interop is not None:
                            total_medio_inter_lbl[index_interop_registro]["data"][index_interop_medio_interop] += 1

            # transacciones
            total_transacciones = estructura_barras(trx_canales_lbl, len(trx_canales_fecha_lbl))
            data_transacciones = (
                con.execute(
                    query_trx,
                    (
                        str(oae_id),
                        str(oae_id),
                    ),
                ).fetchall()
                or []
            )

            for item_transaccion in data_transacciones:
                mes = item_transaccion.get("mes") if item_transaccion else None
                mes_nombre = meses.get(str(mes))
                if not mes_nombre:
                    continue
                item_mes = f"{mes_nombre} {item_transaccion['anio']}"
                index_canal_fecha = index_or_none(trx_canales_fecha_lbl, item_mes)
                index_canal = index_or_none(trx_canales_lbl, generar_key(item_transaccion.get("canal")))
                if index_canal_fecha is None or index_canal is None:
                    continue
                total_transacciones[index_canal]["data"][index_canal_fecha] += item_transaccion["cantidad"]

            # trx por años
            total_transacciones_anio = estructura_barras(trx_canales_lbl, len(trx_anios_lbl))
            trx_anios_instance = con.execute(query_trx_anios, (str(oae_id),)).fetchall() or []

            for item_trx_anio in trx_anios_instance:
                anio = item_trx_anio.get("anio") if item_trx_anio else None
                index_trx_anio = index_or_none(trx_anios_lbl, anio)
                if index_trx_anio is None:
                    try:
                        index_trx_anio = trx_anios_lbl.index(int(anio))
                    except (TypeError, ValueError):
                        continue
                index_trx_canal = index_or_none(trx_canales_lbl, generar_key(item_trx_anio.get("canal")))
                if index_trx_canal is None:
                    continue
                total_transacciones_anio[index_trx_canal]["data"][index_trx_anio] += item_trx_anio["cantidad"]

            # etapas_notificador
            etapas_notificador_instance = con.execute(query_etapas_notificador, (str(oae_id),)).fetchall() or []

            for item_etapa_notificador in etapas_notificador_instance:
                if item_etapa_notificador["tipo_procedimiento"] != "Otra Tramitación":
                    index_etapa = index_or_none(etapas_notificador_lbl, item_etapa_notificador["labels"])
                    tipo_etapa = item_etapa_notificador.get("tipo_procedimiento")
                    index_etapa_tipo = index_or_none(
                        registros_lbl,
                        tipo_pa_label(tipo_etapa) if tipo_etapa else None,
                    )
                    if index_etapa is None or index_etapa_tipo is None:
                        continue
                    total_etapas_notificador[index_etapa_tipo]["data"][index_etapa] = item_etapa_notificador["count"]

        estadisticas_data = {
            "cifras_generales": {
                "total_registros": format_primitive(registros_lbl_, total_registros, colores, len(registros_lbl)),
                "avance_digitalizacion": {"labels": avance_lbl, "datasets": total_avance_dig},
            },
            "estandar_ley": {
                "comunicaciones_oficiales": {"labels": comunicaciones_lbl, "datasets": total_comunicacion},
                "expediente_administrativo": {
                    "tipo_expediente": {"labels": tipo_expediente_lbl, "datasets": total_tipo_expediente},
                    "acceso_expediente": {"labels": acceso_expediente_lbl, "datasets": total_acceso_expediente},
                },
                "expediente_electronico": {"labels": expediente_lbl, "datasets": total_expediente},
                "mecanismo_autenticacion_digital": {"labels": mecanismo_auth_lbl, "datasets": total_mecanismos_auth},
                "notificaciones": {
                    "requiere_notificaciones": format_primitive(
                        notificaciones_lbl, total_notificaciones, colores, len(notificaciones_lbl)
                    ),
                    "medios_utilizados_en_etapas": {
                        "labels": medios_notificacion_lbl,
                        "datasets": total_medios_notificacion,
                    },
                    "etapas_notificador": {"labels": etapas_notificador_lbl, "datasets": total_etapas_notificador},
                },
                "ingreso_solicitudes": {"labels": solicitudes_lbl, "datasets": total_solicitudes},
                "interoperabilidad": {
                    "datos_documentos_requeridos": {
                        "labels": interop_datos_requeridos_lbl,
                        "datasets": total_datos_requeridos,
                    },
                    "estado_interoperabilidad": {
                        "labels": interop_estado_interoperabilidad_lbl,
                        "datasets": total_estado_interoperabilidad_lbl,
                    },
                    "medios_datos_documentos_requeridos": {
                        "labels": interop_datos_documentos_lbl,
                        "datasets": total_interop_datos_documentos_lbl,
                    },
                    "medio_interopera_electronicamente": {
                        "labels": interop_medio_interopera_lbl,
                        "datasets": total_medio_inter_lbl,
                    },
                },
            },
            "transacciones": {
                "trx_anual": {"labels": trx_canales_fecha_lbl, "datasets": total_transacciones},
                "trx_mensual": {"labels": trx_anios_lbl, "datasets": total_transacciones_anio},
            },
        }
    except Exception as e:
        logger.error(f"error: {e}")
        return {"message": f"Error {e}"}, 500
    return estadisticas_data, 200


def format_primitive(labels, data, colors, index):
    return {"labels": labels, "datasets": data, "backgroundColor": [item for item in colors[:index]]}


def querys_statistics():
    query_statistics = """select * from cpat.f_nomina_pa(%s) where activo = true
        and estado_registro in ('Completado','Pendiente')"""

    query_interop = "select * from cpat.f_documentos_requeridos(%s);"

    query_trx = """
        select anio,
            mes,
            c.canal,
            MAKE_DATE(anio, mes, 1),
            SUM(CASE WHEN (cantidad > 0) THEN t.cantidad ELSE 0 END) as cantidad
        from cpat.transacciones t join cpat.canales c on t.canal = c.id
        where oae = %s
        and (MAKE_DATE(anio, mes, 1)) >= ((select MAKE_DATE(anio, mes, 1) as fecha_tr from cpat.transacciones t
                                        where oae = %s
                                        order by t.anio desc, t.mes desc limit 1) - INTERVAL '11 months')
        group by t.anio, t.mes, c.canal
        order by t.anio, t.mes, c.canal
    """

    query_trx_anios = """
        select anio, c.canal,
        SUM(CASE WHEN (cantidad > 0) THEN t.cantidad ELSE 0 END) as cantidad
        from cpat.transacciones t
        join cpat.canales c on t.canal = c.id
        where oae = %s
        and anio >= EXTRACT(YEAR FROM CURRENT_DATE) - 2
        group by t.anio, c.canal
    """

    query_etapas_notificador = """
        select
        CASE
            WHEN pa.tipo_procedimiento::text = 'PA'::text THEN 'Procedimiento administrativo de función común'::text
            WHEN pa.tipo_procedimiento::text = 'PT'::text THEN 'Procedimiento administrativo de función específica'::text
            WHEN pa.tipo_procedimiento::text = 'TR'::text THEN 'Otra Tramitación'::text
            ELSE NULL::text
        END AS tipo_procedimiento,
        a.labels,
        count(1)
        from cpat.procedimientos_integraciones pi
        join cpat.procedimiento_administrativo pa on pi.id_procedimiento = pa.id
        join cpat.alternativas a on a.id_alternativa = pi.id_alternativa::int
        where pa.id_institucion = %s
        and pi.activo = true
        group by pa.tipo_procedimiento, a.id_alternativa
    """

    return {
        "query_statistics": query_statistics,
        "query_interop": query_interop,
        "query_trx": query_trx,
        "query_trx_anios": query_trx_anios,
        "query_etapas_notificador": query_etapas_notificador,
    }


def labels_struct_statistics(oae_id=None):
    # query
    query_labels = (
        "select * from cpat.alternativas a "
        "where a.id_pregunta in (23, 101, 28, 29, 33, 35, 107, 42, 43, 91, 36) "
        "order by id_pregunta, labels asc"
    )

    query_ultima_transaccion = """select MAKE_DATE(anio, mes, 1) as fecha_tr from cpat.transacciones t where oae = %s
        order by t.anio desc, t.mes desc limit 1 """

    # transacciones
    query_canales = """select * from cpat.canales where id_pregunta = '27'"""

    # labels y colores
    avance_lbl = []
    comunicaciones_lbl = []
    tipo_expediente_lbl = []
    acceso_expediente_lbl = []
    mecanismo_auth_lbl = []
    solicitudes_lbl = []
    notificaciones_lbl = []
    interop_datos_requeridos_lbl = []
    interop_datos_documentos_lbl = []
    interop_medio_interopera_lbl = []
    etapas_notificador_lbl = []

    registros_lbl = ["PA de función común", "PA de función específica"]
    # "Otra Tramitación"]
    registros_lbl_ = ["PA de función común", "PA de función específica", "Otra Tramitación"]

    medios_notificacion_lbl = ["Medios electrónicos", "Medios físicos"]
    interop_estado_interoperabilidad_lbl = [
        "No interopera electrónicamente",
        "Interoperabilidad electrónica parcial",
        "Interopera electrónicamente",
        "Interopera electrónicamente a través de la RIE",
    ]

    expediente_lbl = ["Cumple", "No Cumple"]

    # generar labels 12 meses
    nombres_meses = {
        "1": "Ene",
        "2": "Feb",
        "3": "Mar",
        "4": "Abr",
        "5": "May",
        "6": "Jun",
        "7": "Jul",
        "8": "Ago",
        "9": "Sep",
        "10": "Oct",
        "11": "Nov",
        "12": "Dic",
    }

    with db as con:
        data_labels = con.execute(query_labels).fetchall() or []

        for item_lbl in data_labels:
            id_pregunta = item_lbl["id_pregunta"]

            if id_pregunta == 23:
                avance_lbl.append(item_lbl["labels"])

            elif id_pregunta == 101:
                comunicaciones_lbl.append(item_lbl["labels"])

            elif id_pregunta == 28:
                tipo_expediente_lbl.append(item_lbl["labels"])

            elif id_pregunta == 29:
                acceso_expediente_lbl.append(item_lbl["labels"])

            elif id_pregunta == 33:
                label = item_lbl["labels"].replace(
                    " (este caso sólo aplica cuando se puede realizar digitalmente "
                    "la transacción, pero no es obligatorio que un usuario se "
                    "autentique, como en el caso de algunas denuncias anónimas)",
                    "",
                )
                mecanismo_auth_lbl.append(label)

            elif id_pregunta == 35:
                notificaciones_lbl.append(item_lbl["labels"])

            elif id_pregunta == 107:
                solicitudes_lbl.append(item_lbl["labels"])

            elif id_pregunta == 42:
                interop_datos_requeridos_lbl.append(item_lbl["labels"])

            elif id_pregunta == 43:
                interop_datos_documentos_lbl.append(item_lbl["labels"])

            elif id_pregunta == 91:
                interop_medio_interopera_lbl.append(item_lbl["labels"])

            elif id_pregunta == 36:
                etapas_notificador_lbl.append(item_lbl["labels"])

        # transacciones
        # trx_meses_
        data_fecha_transacciones = con.execute(query_ultima_transaccion, (str(oae_id),))
        fecha_transaccion_row = data_fecha_transacciones.fetchone()
        fecha_hoy = fecha_transaccion_row["fecha_tr"] if fecha_transaccion_row else datetime.now()
        mes_actual = fecha_hoy.month
        anio_actual = fecha_hoy.year
        resultados_por_mes = []

        for i in range(11, -1, -1):
            total_meses = (anio_actual * 12 + (mes_actual - 1)) - i
            anio_n = total_meses // 12
            mes_n = (total_meses % 12) + 1
            resultados_por_mes.append(f"{nombres_meses[str(mes_n)]} {anio_n}")

        trx_canales_fecha_lbl = resultados_por_mes
        data_canales = con.execute(query_canales).fetchall() or []
        trx_canales_lbl = [item_canales["canal"] for item_canales in data_canales]

        anio_actual = datetime.now().year
        trx_anios_lbl = list(range(anio_actual - 2, anio_actual + 1))

    return {
        "avance_lbl": avance_lbl,
        "registros_lbl": registros_lbl,
        "registros_lbl_": registros_lbl_,
        "medios_notificacion_lbl": medios_notificacion_lbl,
        "comunicaciones_lbl": comunicaciones_lbl,
        "tipo_expediente_lbl": tipo_expediente_lbl,
        "acceso_expediente_lbl": acceso_expediente_lbl,
        "mecanismo_auth_lbl": mecanismo_auth_lbl,
        "solicitudes_lbl": solicitudes_lbl,
        "notificaciones_lbl": notificaciones_lbl,
        "interop_datos_requeridos_lbl": interop_datos_requeridos_lbl,
        "interop_estado_interoperabilidad_lbl": interop_estado_interoperabilidad_lbl,
        "interop_datos_documentos_lbl": interop_datos_documentos_lbl,
        "interop_medio_interopera_lbl": interop_medio_interopera_lbl,
        "trx_canales_fecha_lbl": trx_canales_fecha_lbl,
        "trx_canales_lbl": trx_canales_lbl,
        "trx_anios_lbl": trx_anios_lbl,
        "etapas_notificador_lbl": etapas_notificador_lbl,
        "expediente_lbl": expediente_lbl,
    }


def get_mes_anio_brecha_instituciones(periodo, id):
    query = (
        "SELECT COALESCE(TO_CHAR(fecha_creacion, 'MM_YYYY'), 'MM_YYYY') as mes_anio "
        "from cpat.brechas_instituciones "
        "where id_periodo = %s and id_institucion = %s"
    )
    parametro = (int(periodo), int(id))
    data = None
    try:
        with db.get_conn() as con, con.cursor() as cur:
            cur.execute(query, parametro)
            row = cur.fetchone()
            if row:
                data = row["mes_anio"]
    except Exception as e:
        logging.error(e)

    return data or "EE_EEEE"
