"""Estado de periodos compartido (lo mismo que GET /estado-periodo de administracion)."""

from .estado_periodo import (
    PERIODO_CERRADO,
    caracterizacion_completa,
    estado_periodo,
    obtener_estado_periodo,
)
from .consulta import (
    SIN_PREGUNTAS,
    estado_periodo_actual,
    preguntas_habilitadas_actuales,
)
from .transacciones import transacciones_completas
