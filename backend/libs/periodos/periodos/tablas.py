from pypika import Schema

cpat = Schema('cpat')

instituciones = cpat.instituciones
usuarios_instituciones_perfiles = cpat.usuarios_instituciones_perfiles
periodos = cpat.periodos
estado_periodos = cpat.estado_periodos
periodos_instituciones = cpat.periodos_instituciones
preguntas = cpat.preguntas
preguntas_deshabilitadas = cpat.preguntas_deshabilitadas
procedimiento_administrativo = cpat.procedimiento_administrativo
respuestas = cpat.respuestas
transacciones = cpat.transacciones
archivo_transacciones = cpat.archivo_transacciones
