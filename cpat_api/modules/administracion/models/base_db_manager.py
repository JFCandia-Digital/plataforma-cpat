from abc import ABC
import pytz


class BaseDBMaganer(ABC):
    """
    Clase abstracta que define los servicios contra 
    la base de datos
    """
    @property
    def time_zone(self):
        return pytz.timezone('Chile/Continental')

    def get_user_data(self, cursor: object, queries:object, rut: int):
        cursor.execute(queries.select_query(
            table=queries.users,
            where=[(queries.users.rut==rut)]
        ))
        return cursor.fetchone()

    def get_profile_name(self, cursor: object, queries:object, profile_id: int):
        cursor.execute(queries.select_query(
            table=queries.profiles,
            select='nombre',
            where=[queries.profiles.id==profile_id]
        ))
        return cursor.fetchone()
    
    def get_profile_mails(self, cursor: object, queries:object, profile_id: int, oae_id: int):
         cursor.execute(queries.get_profile_mails_query(profile_id, oae_id))
         return cursor.fetchall()

    def get(self, cursor: object, **kwargs) -> tuple:
        """
        Metodo abstracto para realizar operaciones de listar 
        en la base de datos
        """

    def delete(self, cursor: object, **kwargs) -> tuple:
        """
        Metodo abstracto para realizar operaciones de eliminar 
        en la base de datos
        """

    def post(self, cursor: object, **kwargs) -> tuple:
        """
        Metodo abstracto para realizar operaciones de crear 
        en la base de datos
        """

    def patch(self, cursor: object, **kwargs) -> tuple:
        """
        Metodo abstracto para realizar operaciones de modificaciones
        parciales en la base de datos
        """

    def put(self, cursor: object, **kwargs) -> tuple:
        """
        Metodo abstracto para realizar operaciones de modificar
        en la base de datos
        """