from pypika import PostgreSQLQuery as Query, Table, Order, CustomFunction, functions as fn
from ..tablas import Tablas
import logging

logger = logging.getLogger(__name__)
now = CustomFunction('NOW')

class UsuarioQueries(Tablas):

    def obtener_query_usuarios_permisos(self, rut: int, params: dict) -> str:
        """
        Metodo para obtener una query haciendo un join de las tablas usuarios,
        instituciones y perfiles
        """
        query = Query.from_(self.usuarios) \
            .left_join(self.usuarios_inst_perfiles).on(self.usuarios.rut == self.usuarios_inst_perfiles.rut) \
            .left_join(self.perfiles).on(self.usuarios_inst_perfiles.perfil_id == self.perfiles.id) \
            .left_join(self.oaes).on(self.usuarios_inst_perfiles.oae_id == self.oaes.id) \
            .orderby(self.usuarios.rut).orderby(self.oaes.descripcion).orderby(self.perfiles.id)
        if rut:
            query = query.select(self.usuarios.rut, self.usuarios.digito_verificador,
                                 self.usuarios.nombres, self.usuarios.apellidos,
                                 self.usuarios.correo, self.usuarios.estado,
                                 self.usuarios_inst_perfiles.primer_ingreso,
                                 self.usuarios.fecha_creacion, self.usuarios.fecha_actualizacion,
                                 self.oaes.descripcion.as_('oae'), self.oaes.id.as_('oae_id'),
                                 self.perfiles.nombre.as_('perfil'), self.perfiles.id.as_('perfil_id'),
                                 self.perfiles.etiqueta.as_('perfil_etiqueta'), self.accesos.ver.as_('r'),
                                 self.accesos.agregar.as_('w'), self.accesos.editar.as_('p'),
                                 self.accesos.borrar.as_('d'), self.accesos.eliminar.as_('e'),
                                 self.accesos.validar_enviar.as_('ve'), self.accesos.descargar.as_('de'),
                                 self.rutas.politicas) \
                .left_join(self.accesos).on(self.perfiles.id == self.accesos.perfil_id) \
                .left_join(self.modulos).on(self.accesos.modulo_id == self.modulos.id) \
                .left_join(self.rutas).on(self.modulos.id == self.rutas.modulo_id) \
                .where(self.usuarios.rut == rut)
        else:
            query = query.select(self.usuarios.rut, self.usuarios.nombres, self.usuarios.apellidos,
                                 self.usuarios.correo,
                                 self.usuarios.estado, self.usuarios.fecha_creacion, self.usuarios.fecha_actualizacion,
                                 self.oaes.descripcion.as_('oae'), self.oaes.id.as_('oae_id'),
                                 self.perfiles.etiqueta.as_('perfil_etiqueta'),
                                 self.perfiles.nombre.as_('perfil'), self.perfiles.id.as_('perfil_id'))
        if params.get('oae_id'):
            query = query.where(self.oaes.id == params['oae_id'])
        if params.get('perfil_id'):
            query = query.where(self.perfiles.id == params['perfil_id'])
        return query.get_sql()