from pypika import Schema

from cpat_api.modules.administracion.utils.logger import logger_decorator


class Tables:
    @logger_decorator
    def __init__(self):
        self.cpat = Schema('cpat')
        self.users = self.cpat.usuarios
        self.oaes = self.cpat.instituciones
        self.profiles = self.cpat.perfiles
        self.users_inst_prof = self.cpat.usuarios_instituciones_perfiles
        self.access = self.cpat.accesos
        self.routes = self.cpat.rutas
        self.modules = self.cpat.modulos
        self.periods = self.cpat.periodos
        self.periods_state = self.cpat.estado_periodos
        self.periods_oaes = self.cpat.periodos_instituciones
        self.questions = self.cpat.preguntas
        self.alternatives = self.cpat.alternativas
        self.disabled_questions = self.cpat.preguntas_deshabilitadas
        self.groups = self.cpat.grupos
        self.bulk_load = self.cpat.carga_masiva
        self.admin_procedures = self.cpat.procedimiento_administrativo
