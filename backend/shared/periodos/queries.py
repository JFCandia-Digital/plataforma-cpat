"""Queries de /estado-periodo. Mismo SQL que administracion/utils/queries.py."""

from pypika import PostgreSQLQuery as Query, Order, functions as fn

from backend.shared.periodos import tablas as t


def institucion(oae_id: int) -> str:
    return Query.from_(t.instituciones).select("*").where(t.instituciones.id == oae_id).get_sql()


def periodo_vigente(fecha: str) -> str:
    """El último periodo (por fecha_fin) que ya empezó."""
    p = t.periodos
    return (
        Query.from_(p)
        .select(
            p.id.as_("periodo_id"),
            p.nombre.as_("nombre_periodo"),
            p.fecha_inicio,
            p.fecha_fin,
            p.habilitado.as_("periodo_abierto"),
            p.excepcion,
            p.creador,
            p.descripcion,
            p.perfil_cierre,
            p.transacciones,
        )
        .where(p.fecha_inicio < fecha)
        .limit(1)
        .orderby(p.fecha_fin, order=Order.desc)
        .get_sql()
    )


def periodo_institucion(periodo_id: int, oae_id: int) -> str:
    pi = t.periodos_instituciones
    return Query.from_(pi).select("*").where(pi.oae_id == oae_id).where(pi.periodo_id == periodo_id).get_sql()


def estado_periodo_institucion(periodo_id: int, oae_id: int) -> str:
    pi, ep, oae = t.periodos_instituciones, t.estado_periodos, t.instituciones
    return (
        Query.from_(pi)
        .select(pi.oae_id, oae.descripcion.as_("oae"), pi.habilitado, ep.estado, ep.id.as_("estado_id"))
        .join(ep)
        .on(ep.id == pi.estado)
        .join(oae)
        .on(oae.id == pi.oae_id)
        .where(pi.periodo_id == periodo_id)
        .where(pi.oae_id == oae_id)
        .get_sql()
    )


def preguntas_habilitadas(periodo_id: int) -> str:
    q, qd = t.preguntas, t.preguntas_deshabilitadas
    return (
        Query.from_(q)
        .select(q.id_pregunta)
        .distinct()
        .left_join(qd)
        .on((q.id_pregunta == qd.pregunta_id) & (qd.periodo_id == periodo_id))
        .where(qd.pregunta_id.isnull())
        .orderby(q.id_pregunta)
        .get_sql()
    )


def cumplimiento(oae_id: int) -> str:
    """Periodos de la institución aprobados por la autoridad (estado 4)."""
    pi = t.periodos_instituciones
    return (
        Query.from_(pi)
        .select(pi.oae_id, pi.estado, pi.fecha_cierre)
        .where(pi.oae_id == oae_id)
        .where(pi.estado == 4)
        .orderby(pi.periodo_id, order=Order.asc)
        .get_sql()
    )


def marcar_primer_ingreso(rut, oae_id, perfil_id) -> str:
    uip = t.usuarios_instituciones_perfiles
    return (
        Query.update(uip)
        .set(uip.primer_ingreso, False)
        .where(uip.rut == rut)
        .where(uip.oae_id == oae_id)
        .where(uip.perfil_id == perfil_id)
        .get_sql()
    )


def contar_pa(oae_id: int, estados: list[str]) -> str:
    pa = t.procedimiento_administrativo
    return (
        Query.from_(pa)
        .select(fn.Count("*"))
        .where(pa.estado.isin(estados))
        .where(pa.id_institucion == oae_id)
        .get_sql()
    )
