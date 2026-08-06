from config import db
from psycopg2.extras import RealDictCursor
from sqlalchemy import text
import logging
from pypika import Table, CustomFunction
from persitence.queries.usuarios import UsuarioQueries


logger = logging.getLogger(__name__)
now = CustomFunction('NOW')
tbl_usuarios = Table("cpat.usuarios")

class UsuariosService:

    rules = {
        'r': 'view_',
        'w': 'create_',
        'p': 'edit_',
        'd': 'delete_',
        'e': 'delete_',
        'de': 'download_',
        've': 'view_'
    }

    @staticmethod
    def obtener_usuario_por_rut(rut_numero):
        try:

            query = "select * from cpat.usuarios where rut = :rut_numero"
            #query = PostgreSQLQuery.from_(user_table).select('*').where(user_table.rut==rut_numero).get_sql()
            result = db.session.execute(text(query), {"rut_numero": rut_numero}).fetchone()
            if result:
                return dict(result._mapping)
            else:
                return None
        except Exception as e:
            logging.info(e)
            return None


    def obtener_usuarios_permisos(self, rut, params) -> tuple:
        """
        Metodo para obtener el listado de usuarios en la BD
        """
        status_code = 200
        conexion_dbapi = db.session.connection().connection
        usuario_query = UsuarioQueries()
        query = usuario_query.obtener_query_usuarios_permisos(rut, params)
        """
        resultado = db.session.execute(text(query))
        result = resultado.fetchall()
        """
        """
        if kwargs.get('rut') and not result:
            return ResponseFactory.user_not_exists(rut=kwargs.get('rut'))

        logging.info(f"result {result}")
        logging.info(f"status_code {status_code}")
        """
        with conexion_dbapi.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(query,)
            result = cursor.fetchall()

            if result:
                resultado = self.__construir_usuarios(result)
        #[row._asdict() for row in result]
        return resultado, status_code


    def __construir_usuarios(self, db_data):
        response = {'roles': []}
        oae_id = profile_id = None
        index = -1
        for data in db_data:
            if data['perfil_id'] != profile_id:
                profile_id = data['perfil_id']
                profile = self.__construir_perfil(data)
            else:
                try:
                    [profile['politicas'].add(f'{self.rules[rule]}{view}') for view in data['politicas'].split(',') for
                     rule in ['r', 'w', 'p', 'd', 'e', 've', 'de'] if data[rule]]
                except AttributeError:
                    logging.info(f'El usuario {data["rut"]} no tiene perfiles')
            if not response.get('rut'):
                user_data = {key: value for key, value in data.items() if key in
                             ['rut', 'digito_verificador', 'nombres', 'apellidos', 'correo', 'fecha_creacion',
                              'fecha_actualizacion', 'estado']}
                response.update(user_data)
            if data['oae_id'] != oae_id:
                index += 1
                oae_id = data['oae_id']
                rol = {
                    'oae_id': data['oae_id'],
                    'oae': data['oae'],
                    'primer_ingreso': data['primer_ingreso'],
                    'perfiles': [profile]
                }
                response['roles'].append(rol)
            elif oae_id and data['oae_id'] == oae_id:
                self.__agregar_perfil(profile_id=profile_id, profile=profile, response=response, index=index,
                                  primer_ingreso=data['primer_ingreso'])
        return response

    def __construir_perfil(self, data):
        return {
            'perfil_id': data['perfil_id'],
            'nombre': data['perfil'],
            'perfil_etiqueta': data['perfil_etiqueta'],
            'politicas': {f'{self.rules[rule]}{view}' for view in data['politicas'].split(',') for rule in
                          ['r', 'w', 'p', 'd'] if data[rule]}
        }

    def __agregar_perfil(self, profile_id: int, profile: dict, response: dict, index: int, primer_ingreso: bool) -> None:
        try:
            if profile_id not in [profile['perfil_id'] for profile in response['roles'][index]['perfiles']]:
                response['roles'][index]['perfiles'].append(profile)
        except IndexError:
            pass
        if profile_id == 2:
            response['roles'][index]['primer_ingreso'] = primer_ingreso