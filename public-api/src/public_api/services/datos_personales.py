"""Enmascara RUT, correos y teléfonos chilenos en los textos que publica la API.

Cada letra y dígito del dato pasa a `*`; los separadores (`@`, `.`, `-`, espacios) quedan, así se ve qué tipo de
dato había sin poder leerlo: `juan.perez@correo.cl` sale como `****.*****@******.**`.

`scripts/buscar_datos_personales.py` usa los mismos patrones para buscarlos en la vista.
"""

import re
from typing import Any

PATRONES = {
    "rut": re.compile(r"\b\d{1,2}\.?\d{3}\.?\d{3}-[\dkK]\b"),
    "correo": re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b"),
    # +56 seguido de 8 o 9 dígitos, con o sin espacios o guiones.
    "telefono_56": re.compile(r"\+\s?56[\s-]?\d(?:[\s-]?\d){7,8}\b"),
    # Celular: 9 dígitos que empiezan con 9 (9 1234 5678).
    "celular": re.compile(r"(?<![\d+])\b9[\s-]?\d{4}[\s-]?\d{4}\b"),
    # Fijo con código de área: (2) 2345 6789, 2 2345 6789, (41) 223 4567, 32-2123456.
    "fijo": re.compile(r"(?<![\d+])\(?\b(?:2|[3-7]\d)\)?[\s-]\d{3,4}[\s-]?\d{4}\b"),
}


def tapar(calce: re.Match[str]) -> str:
    return re.sub(r"\w", "*", calce.group())


def enmascarar_texto(texto: str) -> str:
    for patron in PATRONES.values():
        texto = patron.sub(tapar, texto)
    return texto


def enmascarar_json(valor: Any) -> Any:
    """Copia de un valor json (dict, list o escalar) con sus textos enmascarados; las llaves no se tocan."""
    if isinstance(valor, str):
        return enmascarar_texto(valor)
    if isinstance(valor, dict):
        return {llave: enmascarar_json(item) for llave, item in valor.items()}
    if isinstance(valor, list):
        return [enmascarar_json(item) for item in valor]
    return valor
