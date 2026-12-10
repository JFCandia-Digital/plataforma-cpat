"""El enmascarado de RUT, correos y teléfonos en los textos que publica la API."""

import pytest

from public_api.services.datos_personales import enmascarar_json, enmascarar_texto


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("Escribir a juan.perez@correo.cl", "Escribir a ****.*****@******.**"),
        ("RUT 12.345.678-K del solicitante", "RUT **.***.***-* del solicitante"),
        ("RUT 12345678-9", "RUT ********-*"),
        ("Llamar al +56 9 1234 5678", "Llamar al +** * **** ****"),
        ("Llamar al +56912345678", "Llamar al +***********"),
        ("Celular 9 1234 5678", "Celular * **** ****"),
        ("Fono (2) 2345 6789", "Fono (*) **** ****"),
    ],
)
def test_masks_personal_data(texto: str, esperado: str) -> None:
    assert enmascarar_texto(texto) == esperado


@pytest.mark.parametrize("texto", ["Solicitud de prueba", "Ley 19.880, artículo 17", "Sí", "Decreto 250 de 2004"])
def test_leaves_other_text_alone(texto: str) -> None:
    assert enmascarar_texto(texto) == texto


def test_masks_strings_inside_json_and_keeps_keys_and_other_values() -> None:
    valor = {"correo@x.cl": [{"id": 1, "texto": "a correo@x.cl", "nada": None}], "otro": True}

    assert enmascarar_json(valor) == {"correo@x.cl": [{"id": 1, "texto": "a ******@*.**", "nada": None}], "otro": True}
