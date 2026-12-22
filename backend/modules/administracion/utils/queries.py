import json
from pypika import PostgreSQLQuery as Query, Table, Order, CustomFunction, functions as fn
from pypika.functions import Cast

from backend.modules.administracion.utils.logger import logger_decorator
from backend.modules.administracion.utils.tables import Tables

import logging

logger = logging.getLogger(__name__)

now = CustomFunction("NOW")


class Queries(Tables):
    @logger_decorator
    def select_query(self, table: Table, select: str = "*", where: list = [], order_by: dict = {}, limit=None) -> str:
        """
        Metodo para hacer una query basica de Select
        """
        query = Query.from_(table).select(select)
        query = self._add_clauses(query=query, where=where)
        for order, dir in order_by.items():
            query = query.orderby(order, order=dir)
        if limit:
            query.limit(limit)

        logger.info(f"String query: {query.get_sql()}")
        return query.get_sql()

    @logger_decorator
    def insert_query(self, table: Table, columns: tuple, values: tuple, returning: bool = False) -> str:
        """
        Metodo para hacer una query basica de Insert
        """
        query = Query.into(table).columns(columns).insert(values)
        query = self._add_clauses(query=query, returning=returning)
        return query.get_sql()

    @logger_decorator
    def insert_many_query(self, table: Table, columns: tuple, values: list[tuple]) -> str:
        """
        Metodo para hacer una query basica de varios Insert a la vez
        """
        query = Query.into(table).columns(columns)
        for value in values:
            query = query.insert(value)
        return query.get_sql()

    @logger_decorator
    def update_query(self, table: Table, values: list, where: list = [], returning: bool = False) -> str:
        """
        Metodo para hacer una query basica de Update
        """
        query = Query.update(table)
        for value in values:
            query = query.set(value[0], value[1])
        query = self._add_clauses(query=query, where=where, returning=returning)
        return query.get_sql()

    @logger_decorator
    def delete_query(self, table: Table, where: list, returning: bool = False) -> str:
        """
        Metodo para hacer una query basica de Delete
        """
        query = Query.from_(table).delete()
        query = self._add_clauses(query=query, where=where, returning=returning)
        return query.get_sql()

    def _add_clauses(self, query: Query, where: list = [], returning=False) -> Query:
        for clause in where:
            query = query.where(clause)
        if returning:
            query = query.returning("*")
        return query

    # INSTITUCIONES
    @logger_decorator
    def get_insituciones(self, oae_id, ministerio):
        oaes_i = Table("instituciones", schema=self.cpat, alias="i")
        oaes_j = Table("instituciones", schema=self.cpat, alias="j")

        query = (
            Query.from_(oaes_i)
            .select(
                oaes_i.id,
                oaes_i.codigo,
                oaes_i.descripcion,
                oaes_i.fecha_inicio,
                oaes_i.tipo,
                oaes_i.padre.as_("padre_id"),
                oaes_j.codigo.as_("padre_codigo"),
                oaes_j.descripcion.as_("padre_descripcion"),
                oaes_i.sigla,
                oaes_i.indicador_transformacion_digital,
                oaes_i.vigente,
                oaes_i.fecha_actualizacion,
            )
            .left_join(oaes_j)
            .on(oaes_i.padre == oaes_j.id)
            .where(oaes_i.vigente == True)
            .orderby(oaes_i.descripcion)
        )
        if oae_id:
            query = query.where(oaes_i.id == oae_id)
        else:
            if ministerio == "si":
                query = query.where(oaes_i.tipo == "Ministerio")
            elif ministerio == "no":
                query = query.where(oaes_i.tipo != "Ministerio")
        return query.get_sql()

    # PERFILES
    @logger_decorator
    def get_profiles_query(self, profile_id: int, module_id: int = None) -> str:
        """
        Metodo para obtener una query de perfiles en una institucion
        """
        query = (
            Query.from_(self.profiles)
            .select(
                self.profiles.id,
                self.profiles.etiqueta,
                self.profiles.descripcion,
                self.modules.id.as_("modulo_id"),
                self.modules.modulo,
                self.access.ver,
                self.access.agregar,
                self.access.editar,
                self.access.borrar,
                self.access.eliminar,
                self.access.validar_enviar,
                self.access.descargar,
                self.routes.politicas,
                self.modules.mostrar,
            )
            .join(self.access)
            .on(self.profiles.id == self.access.perfil_id)
            .join(self.modules)
            .on(self.access.modulo_id == self.modules.id)
            .join(self.routes)
            .on(self.modules.id == self.routes.modulo_id)
            .orderby(self.profiles.id)
            .orderby(self.modules.id)
        )
        if profile_id:
            query = query.where(self.profiles.id == profile_id)
        if module_id:
            query = query.where(self.access.modulo_id == module_id)
        return query.get_sql()

    @logger_decorator
    def get_rut_profile(self, rut, oae):
        return (
            Query.from_(self.users_inst_prof)
            .select(self.profiles.id)
            .select(self.profiles.descripcion)
            .join(self.profiles)
            .on(self.profiles.id == self.users_inst_prof.perfil_id)
            .where(self.users_inst_prof.rut == rut)
            .where(self.users_inst_prof.oae_id == oae)
            .orderby(self.profiles.id)
            .get_sql()
        )

    # USUARIOS
    @logger_decorator
    def get_user_permissions_query(self, rut: int, params: dict) -> str:
        """
        Metodo para obtener una query haciendo un join de las tablas usuarios,
        instituciones y perfiles
        """
        query = (
            Query.from_(self.users)
            .left_join(self.users_inst_prof)
            .on(self.users.rut == self.users_inst_prof.rut)
            .left_join(self.profiles)
            .on(self.users_inst_prof.perfil_id == self.profiles.id)
            .left_join(self.oaes)
            .on(self.users_inst_prof.oae_id == self.oaes.id)
            .orderby(self.users.rut)
            .orderby(self.oaes.descripcion)
            .orderby(self.profiles.id)
        )
        if rut:
            query = (
                query.select(
                    self.users.rut,
                    self.users.digito_verificador,
                    self.users.nombres,
                    self.users.apellidos,
                    self.users.correo,
                    self.users.estado,
                    self.users_inst_prof.primer_ingreso,
                    self.users.fecha_creacion,
                    self.users.fecha_actualizacion,
                    self.oaes.descripcion.as_("oae"),
                    self.oaes.id.as_("oae_id"),
                    self.profiles.nombre.as_("perfil"),
                    self.profiles.id.as_("perfil_id"),
                    self.profiles.etiqueta.as_("perfil_etiqueta"),
                    self.access.ver.as_("r"),
                    self.access.agregar.as_("w"),
                    self.access.editar.as_("p"),
                    self.access.borrar.as_("d"),
                    self.access.eliminar.as_("e"),
                    self.access.validar_enviar.as_("ve"),
                    self.access.descargar.as_("de"),
                    self.routes.politicas,
                )
                .left_join(self.access)
                .on(self.profiles.id == self.access.perfil_id)
                .left_join(self.modules)
                .on(self.access.modulo_id == self.modules.id)
                .left_join(self.routes)
                .on(self.modules.id == self.routes.modulo_id)
                .where(self.users.rut == rut)
            )
        else:
            query = query.select(
                self.users.rut,
                self.users.nombres,
                self.users.apellidos,
                self.users.correo,
                self.users.estado,
                self.users.fecha_creacion,
                self.users.fecha_actualizacion,
                self.oaes.descripcion.as_("oae"),
                self.oaes.id.as_("oae_id"),
                self.profiles.etiqueta.as_("perfil_etiqueta"),
                self.profiles.nombre.as_("perfil"),
                self.profiles.id.as_("perfil_id"),
            )
        if params.get("oae_id"):
            query = query.where(self.oaes.id == params["oae_id"])
        if params.get("perfil_id"):
            query = query.where(self.profiles.id == params["perfil_id"])
        return query.get_sql()

    # CORREOS
    @logger_decorator
    def get_profile_mails_query(self, profile_id: int, oae_id: int) -> str:
        """
        Metodo para obtener una query para obtener los correos de todos los
        usuarios con un perfil_id
        """
        return (
            Query.from_(self.users)
            .join(self.users_inst_prof)
            .on(self.users.rut == self.users_inst_prof.rut)
            .where(self.users_inst_prof.perfil_id == profile_id)
            .where(self.users_inst_prof.oae_id == oae_id)
            .select(self.users.correo)
            .get_sql()
        )

    # PERIODOS
    @logger_decorator
    def get_period(self, date: str) -> str:
        return (
            Query.from_(self.periods)
            .select(
                self.periods.id.as_("periodo_id"),
                self.periods.nombre.as_("nombre_periodo"),
                self.periods.fecha_inicio,
                self.periods.fecha_fin,
                self.periods.habilitado.as_("periodo_abierto"),
                self.periods.excepcion,
                self.periods.creador,
                self.periods.descripcion,
                self.periods.perfil_cierre,
                self.periods.transacciones,
            )
            .where(self.periods.fecha_inicio < date)
            .limit(1)
            .orderby(self.periods.fecha_fin, order=Order.desc)
            .get_sql()
        )

    @logger_decorator
    def get_period_oaes_query(self, period_id: int) -> str:
        return (
            Query.from_(self.periods_oaes)
            .select(
                self.periods.id.as_("periodo_id"),
                self.periods.nombre.as_("nombre_periodo"),
                self.oaes.id.as_("oae_id"),
                self.oaes.descripcion.as_("oae"),
                self.oaes.ministerio_seguimiento.as_("ministerio"),
                self.periods_state.estado,
                self.periods_state.id.as_("estado_id"),
                self.periods_oaes.habilitado,
            )
            .join(self.periods)
            .on(self.periods.id == self.periods_oaes.periodo_id)
            .join(self.oaes)
            .on(self.oaes.id == self.periods_oaes.oae_id)
            .join(self.periods_state)
            .on(self.periods_state.id == self.periods_oaes.estado)
            .where(self.periods_oaes.periodo_id == period_id)
            .get_sql()
        )

    def get_period_oae_status(self, period_id: int, oae_id: int) -> str:
        return (
            Query.from_(self.periods_oaes)
            .select(
                self.periods_oaes.oae_id,
                self.oaes.descripcion.as_("oae"),
                self.periods_oaes.habilitado,
                self.periods_state.estado,
                self.periods_state.id.as_("estado_id"),
            )
            .join(self.periods_state)
            .on(self.periods_state.id == self.periods_oaes.estado)
            .join(self.oaes)
            .on(self.oaes.id == self.periods_oaes.oae_id)
            .where(self.periods_oaes.periodo_id == period_id)
            .where(self.periods_oaes.oae_id == oae_id)
            .get_sql()
        )

    @logger_decorator
    def available_questions_query(self, period_id: int) -> str:
        return (
            Query.from_(self.questions)
            .select(self.questions.id_pregunta)
            .distinct()
            .left_join(self.disabled_questions)
            .on(
                (self.questions.id_pregunta == self.disabled_questions.pregunta_id)
                & (self.disabled_questions.periodo_id == period_id)
            )
            .where(self.disabled_questions.pregunta_id.isnull())
            .orderby(self.questions.id_pregunta)
            .get_sql()
        )

    # INSTITUCIONES
    @logger_decorator
    def upsert_oaes_query(self, values: dict) -> str:
        info_extra = json.loads(values["info_extra"])
        #'afecta_ltd','clasificacion_ltd'
        # info_extra.get('afecta_ltd', None), info_extra.get('clasificacion_ltd', None)
        # .do_update(self.oaes.clasificacion_ltd, info_extra.get('clasificacion_ltd', None))\
        # .do_update(self.oaes.afecta_ltd, info_extra.get('afecta_ltd', None))\
        return (
            Query.into(self.oaes)
            .columns(
                "id",
                "codigo",
                "descripcion",
                "fecha_inicio",
                "tipo",
                "padre",
                "ministerio_seguimiento",
                "sigla",
                "vigente",
                "fecha_actualizacion",
                "dr",
                "nivel",
                "grupo_ltd",
                "seguimiento_ltd",
                "cod_region",
                "clasificacion_bid",
                "afecta_ley_21180",
                "created_at",
                "oae_principal",
            )
            .insert(
                values["id"],
                values["codigo"],
                values["descripcion"],
                values["fecha_inicio"],
                info_extra.get("tipo", None),
                values["padre"],
                info_extra.get("id_ministerio", None),
                info_extra.get("sigla", None),
                values["vigente"],
                values["updated_date"],
                info_extra.get("sigla_relacion", None),
                info_extra.get("nivel", None),
                info_extra.get("grupo_clasif_oae", None),
                info_extra.get("seguimiento_ltd", None),
                info_extra.get("cod_region", None),
                (True if info_extra.get("indicadores") in [1, "1"] else False),
                info_extra.get("afecta_ley_21180", None),
                now(),
                (True if info_extra.get("oae_principal") in [1, "1"] else False),
            )
            .on_conflict(self.oaes.id)
            .do_update(self.oaes.codigo, values["codigo"])
            .do_update(self.oaes.descripcion, values["descripcion"])
            .do_update(self.oaes.fecha_inicio, values["fecha_inicio"])
            .do_update(self.oaes.tipo, info_extra.get("tipo", None))
            .do_update(self.oaes.padre, values["padre"])
            .do_update(self.oaes.ministerio_seguimiento, info_extra.get("id_ministerio", None))
            .do_update(self.oaes.sigla, info_extra.get("sigla", None))
            .do_update(self.oaes.vigente, values["vigente"])
            .do_update(self.oaes.dr, info_extra.get("sigla_relacion", None))
            .do_update(self.oaes.nivel, info_extra.get("nivel", None))
            .do_update(self.oaes.grupo_ltd, info_extra.get("grupo_clasif_oae", None))
            .do_update(self.oaes.seguimiento_ltd, info_extra.get("seguimiento_ltd", None))
            .do_update(self.oaes.cod_region, info_extra.get("cod_region", None))
            .do_update(self.oaes.clasificacion_bid, (True if info_extra.get("indicadores") in [1, "1"] else False))
            .do_update(self.oaes.afecta_ley_21180, info_extra.get("afecta_ley_21180", None))
            .do_update(self.oaes.fecha_actualizacion, values["updated_date"])
            .do_update(self.oaes.updated_at, now())
            .do_update(self.oaes.oae_principal, True if info_extra.get("oae_principal") in [1, "1"] else False)
            .get_sql()
        )

    # GRUPOS
    @logger_decorator
    def get_users_groups(self, oae_id: int, rut: int = None) -> str:
        if oae_id:
            query = (
                Query.from_(self.groups)
                .select(
                    self.users.rut,
                    self.users.nombres,
                    self.users.apellidos,
                    self.users.correo,
                    self.users.estado,
                    self.oaes.descripcion.as_("oae"),
                    self.oaes.id.as_("oae_id"),
                    self.profiles.etiqueta.as_("perfil_etiqueta"),
                    self.profiles.nombre.as_("perfil"),
                    self.profiles.id.as_("perfil_id"),
                )
                .join(self.users)
                .on(self.groups.rut == self.users.rut)
                .join(self.users_inst_prof)
                .on(self.users.rut == self.users_inst_prof.rut)
                .join(self.profiles)
                .on(self.users_inst_prof.perfil_id == self.profiles.id)
                .join(self.oaes)
                .on(self.users_inst_prof.oae_id == self.oaes.id)
                .orderby(self.oaes.id)
                .orderby(self.users.nombres)
                .orderby(self.profiles.id)
                .where(self.groups.oae_id == oae_id)
                .where(self.oaes.id == oae_id)
            )
            if rut:
                query = query.where(self.groups.rut == rut)
            return query.get_sql()
        return Query.from_(self.groups).select(self.groups.oae_id).distinct().get_sql()

    # CARGA MASAIVA
    def get_carga_masiva(self) -> str:
        return Query.from_(self.bulk_load).select(
            self.bulk_load.id, self.bulk_load.archivo, self.users.usuario, self.bulk_load.modulo, self.bulk_load.fecha
        )

    # PREGUNTAS
    def get_questions_alternatives(self) -> str:
        return (
            Query.from_(self.questions)
            .select(self.questions.id_pregunta)
            .select(self.questions.pregunta)
            .select(self.questions.tipo_respuesta_render)
            .select(self.alternatives.labels)
            .left_join(self.alternatives)
            .on(self.questions.id_pregunta == self.alternatives.id_pregunta)
            .orderby(self.questions.secuencia)
            .get_sql()
        )

    def get_users_institutions(self, body) -> str:
        query = (
            Query.from_(self.users)
            .join(self.users_inst_prof)
            .on(self.users.rut == self.users_inst_prof.rut)
            .join(self.oaes)
            .on(self.users_inst_prof.oae_id == self.oaes.id)
            .select(self.users.rut, self.users.nombres, self.users.correo)
            .where(self.users_inst_prof.perfil_id.isin(body["perfiles"]))
            .where(self.oaes.vigente == True)
            .where(self.users.estado == True)
            .where(~self.users.correo.isnull())
        )
        if body["nivel_notificacion"] == 0:
            query = query.where(~fn.Lower(self.oaes.tipo).isin(["mun", "municipalidad"]))
        elif body["nivel_notificacion"] == 1:
            query = query.where(fn.Lower(self.oaes.tipo).isin(["mun", "municipalidad"]))

        query = query.groupby(self.users.rut, self.users.nombres, self.users.correo)

        sql_query = query.get_sql()

        return sql_query

    @logger_decorator
    def get_compliance_status(self, oae_id: int) -> str:
        return (
            Query.from_(self.periods_oaes)
            .select(self.periods_oaes.oae_id, self.periods_oaes.estado, self.periods_oaes.fecha_cierre)
            .where(self.periods_oaes.oae_id == oae_id)
            .where(self.periods_oaes.estado == 4)
            .orderby(self.periods_oaes.periodo_id, order=Order.asc)
            .get_sql()
        )

    @logger_decorator
    def get_preguntas(self, id_pregunta: int = None) -> str:

        query = (
            Query.from_(self.questions)
            .select(
                self.questions.id_pregunta,
                self.questions.pregunta,
                self.questions.tooltip_descripcion,
                self.questions.descripcion_api,
                self.questions.activo,
                self.questions.fecha_actualizacion,
            )
            .orderby(self.questions.id_pregunta, order=Order.asc)
        )

        if id_pregunta is not None:
            query = query.where(self.questions.id_pregunta == id_pregunta)

        return query.get_sql()
