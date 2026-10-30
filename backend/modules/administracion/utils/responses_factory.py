from backend.modules.administracion.utils.logger import logger_decorator


class ResponseFactory:
    """
    Clase para obtener respuestas predefinidas
    """

    not_found_code = 404
    forbidden_code = 403
    not_allowed_code = 401

    @classmethod
    @logger_decorator
    def not_allowed(cls, key, message):
        return {key: [message]}, cls.not_allowed_code

    @classmethod
    @logger_decorator
    def not_found(cls, key: str, message: str):
        return {key: [message]}, cls.not_found_code

    @classmethod
    @logger_decorator
    def forbidden(cls, key: str, message: str):
        return {key: [message]}, cls.forbidden_code

    # USERS
    @classmethod
    @logger_decorator
    def user_not_exists(cls, rut: int, oae_id: int = None, profile_id: int = None):
        response = {
            "rut": [
                f"No existe el usuario con rut {rut}"
                + f"{' para la oae ' + str(oae_id) if oae_id else ''}"
                + f"{' con el perfil ' + str(profile_id) if profile_id else ''}."
            ]
        }
        return response, cls.not_found_code

    @classmethod
    @logger_decorator
    def user_exists(cls, rut: int, oae_id: int = None, profile_id: int = None):
        response = {
            "rut": [
                f"Ya existe el usuario con rut {rut}"
                + f"{' para la oae ' + str(oae_id) if oae_id else ''}"
                + f"{' con el perfil ' + str(profile_id) if profile_id else ''}."
            ]
        }
        return response, cls.forbidden_code

    # PROFILES
    @classmethod
    @logger_decorator
    def profile_not_exists(cls, profile_id: int = None):
        response = {"perfil": [f"No existe el perfil con el id {profile_id}."]}
        return response, cls.not_found_code

    @classmethod
    @logger_decorator
    def module_not_exists(cls, modulo_id: int = None):
        response = {"modulo_id": [f"No existe el modulo con el id {modulo_id}."]}
        return response, cls.not_found_code

    @classmethod
    @logger_decorator
    def profile_not_exists(cls, profile_id: int = None):
        response = {"perfil_id": [f"No existe el perfil con el id {profile_id}."]}
        return response, cls.not_found_code

    @classmethod
    @logger_decorator
    def profile_limitation(cls, oae_id: int = None, profile_id: int = None):
        response = {"perfil_id": [f"Ya existe un usuario con el perfil {profile_id} en la oae {oae_id}"]}
        return response, cls.forbidden_code
