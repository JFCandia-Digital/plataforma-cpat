"""Helpers for /reports/statistics/general — rows may miss tipo_registro."""


def tipo_pa_label(tipo_registro):
    if not isinstance(tipo_registro, str) or not tipo_registro:
        return None
    return tipo_registro.replace("Procedimiento administrativo", "PA")


def index_or_none(labels, value):
    try:
        return labels.index(value)
    except (ValueError, TypeError):
        return None
