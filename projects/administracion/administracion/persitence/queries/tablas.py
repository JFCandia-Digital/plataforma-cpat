from pypika import Schema

class Tablas:

    def __init__(self):
        self.cpat = Schema('cpat')
        self.usuarios = self.cpat.usuarios
        self.oaes = self.cpat.instituciones
        self.perfiles = self.cpat.perfiles
        self.usuarios_inst_perfiles = self.cpat.usuarios_instituciones_perfiles
        self.accesos = self.cpat.accesos
        self.rutas = self.cpat.rutas
        self.modulos = self.cpat.modulos
        self.periodos = self.cpat.periodos
        self.estado_periodos = self.cpat.estado_periodos
        self.periodos_oaes = self.cpat.periodos_instituciones
        self.preguntas = self.cpat.preguntas
        self.alternativas = self.cpat.alternativas
        self.preguntas_deshabilitadas = self.cpat.preguntas_deshabilitadas
        self.grupos = self.cpat.grupos
        self.bulk_load = self.cpat.carga_masiva
        self.procedimiento_administrativo = self.cpat.procedimiento_administrativo