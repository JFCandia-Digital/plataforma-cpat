import os
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# El módulo de rutas arma la URL de Redis al importarse (la conexión es perezosa)
os.environ.setdefault("REDIS_HOST", "localhost")
os.environ.setdefault("REDIS_PORT", "6379")

from backend.modules.caracterizacion.bussines import formulario  # noqa: E402
from backend.modules.caracterizacion.routes import caracterizacion as rutas  # noqa: E402

LLAMADA = re.compile(r"\brequests\.(get|post|put|patch|delete|head|request)\(")


def _argumentos(texto, inicio):
    """Texto entre el paréntesis que abre en `inicio` y su cierre."""
    nivel = 0
    for i in range(inicio, len(texto)):
        if texto[i] == "(":
            nivel += 1
        elif texto[i] == ")":
            nivel -= 1
            if nivel == 0:
                return texto[inicio : i + 1]
    return texto[inicio:]


class TimeoutEnLlamadasHttpTest(unittest.TestCase):
    def test_toda_llamada_requests_lleva_timeout(self):
        # Sin timeout, un servicio que no contesta deja un worker de gunicorn bloqueado hasta GUNICORN_TIMEOUT
        faltantes = []
        for archivo in (ROOT / "backend").rglob("*.py"):
            # AGREGAR ESTA LÍNEA para no escanear librerías de terceros ni tests:
            if ".venv" in archivo.parts or "tests" in archivo.parts:
                continue

            texto = archivo.read_text(encoding="utf-8")
            for m in LLAMADA.finditer(texto):
                if "timeout=" not in _argumentos(texto, m.end() - 1):
                    linea = texto.count("\n", 0, m.start()) + 1
                    faltantes.append(f"{archivo.relative_to(ROOT)}:{linea}")
        self.assertEqual(faltantes, [], "requests sin timeout=")


class AvisarCodificadorTest(unittest.TestCase):
    def test_modificar_sin_eliminar(self):
        with (
            mock.patch.object(formulario, "modificar_codigo_codificador") as mod,
            mock.patch.object(formulario, "eliminar_codigo_codificador") as eli,
        ):
            formulario.avisar_codificador(7)
        mod.assert_called_once_with(7)
        eli.assert_not_called()

    def test_eliminar_llega_despues_de_modificar(self):
        orden = mock.Mock()
        with (
            mock.patch.object(formulario, "modificar_codigo_codificador", orden.modificar),
            mock.patch.object(formulario, "eliminar_codigo_codificador", orden.eliminar),
        ):
            formulario.avisar_codificador(7, eliminar=True)
        self.assertEqual(orden.mock_calls, [mock.call.modificar(7), mock.call.eliminar(7)])


class EncolarAvisoCodificadorTest(unittest.TestCase):
    def test_encola_el_job(self):
        with mock.patch.object(rutas, "queue") as cola, mock.patch.object(rutas, "avisar_codificador") as avisar:
            rutas._encolar_aviso_codificador(7, eliminar=True)
        cola.enqueue.assert_called_once_with(avisar, 7, eliminar=True, job_timeout=60)
        avisar.assert_not_called()

    def test_sin_redis_avisa_en_linea(self):
        with mock.patch.object(rutas, "queue") as cola, mock.patch.object(rutas, "avisar_codificador") as avisar:
            cola.enqueue.side_effect = ConnectionError("redis caído")
            rutas._encolar_aviso_codificador(7)
        avisar.assert_called_once_with(7, eliminar=False)


if __name__ == "__main__":
    unittest.main()
