"""Textos de solape de periodos. La regla (403 + clave fechas) no cambia aquí."""


def format_period_range(value):
    if value is None:
        return ''
    if hasattr(value, 'strftime'):
        return value.strftime('%d/%m/%Y %H:%M')
    text = str(value).replace('T', ' ')
    return text[:16]


def overlap_forbidden_message(periods):
    """Mensaje 403 para fechas que se cruzan con periodos ya creados."""
    suffix = ' Debe elegir un rango que no coincida con un periodo existente.'
    if not periods:
        return 'Las fechas se solapan con otros periodos.' + suffix
    parts = []
    for period in list(periods)[:3]:
        nombre = period.get('nombre') or f"id {period.get('id')}"
        start = format_period_range(period.get('fecha_inicio'))
        end = format_period_range(period.get('fecha_fin'))
        if start and end:
            parts.append(f'«{nombre}» ({start} – {end})')
        else:
            parts.append(f'«{nombre}»')
    extra = f' y {len(periods) - 3} más' if len(periods) > 3 else ''
    return (
        'Las fechas se solapan con otros periodos: '
        + '; '.join(parts)
        + extra
        + '.'
        + suffix
    )
