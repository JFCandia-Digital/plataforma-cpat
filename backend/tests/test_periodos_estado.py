import os
import sys
import unittest
from datetime import datetime

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from backend.shared.periodos import estado_periodo, PERIODO_CERRADO  # noqa: E402

AHORA = datetime(2026, 10, 6, 12, 0, 0)


class FakeCursor:
    """Responde según la tabla que aparece en el SQL (primer match gana)."""

    def __init__(self, respuestas):
        self.respuestas = respuestas
        self.ejecutadas = []
        self._ultima = None

    def execute(self, sql):
        self.ejecutadas.append(sql)
        self._ultima = sql

    def _resultado(self):
        for clave, valor in self.respuestas:
            if clave(self._ultima) if callable(clave) else clave in self._ultima:
                return valor
        return []

    def fetchone(self):
        r = self._resultado()
        return r[0] if r else None

    def fetchall(self):
        return self._resultado()


def periodo(**extra):
    base = {
        "periodo_id": 7,
        "nombre_periodo": "P",
        "fecha_inicio": datetime(2026, 1, 1),
        "fecha_fin": datetime(2026, 12, 31),
        "periodo_abierto": True,
        "excepcion": False,
        "creador": 1,
        "descripcion": "",
        "perfil_cierre": 0,
        "transacciones": True,
    }
    base.update(extra)
    return base


def cursor(periodo_row=None, periodo_oae=None, estado=None, preguntas=(), cumplimiento=None):
    estado = estado or {"oae_id": 5, "oae": "X", "habilitado": True, "estado": "En proceso", "estado_id": 1}
    return FakeCursor(
        [
            ("UPDATE", []),
            ('"preguntas"', [{"id_pregunta": p} for p in preguntas]),
            (lambda s: '"estado"=4' in s, [cumplimiento] if cumplimiento else []),
            ('"estado_periodos"', [estado]),
            ('"periodos_instituciones"', [periodo_oae] if periodo_oae else []),
            ('FROM "cpat"."periodos"', [periodo_row] if periodo_row else []),
            ('FROM "cpat"."instituciones"', [{"id": 5}]),
            ('"count"', [{"count": 0}]),
            (
                lambda s: "COUNT" in s,
                [
                    {
                        "count": 0,
                        "procedimientos_pendientes": 0,
                        "file_trx": 0,
                        "total_procedimientos": 0,
                        "total_transacciones": 0,
                    }
                ],
            ),
        ]
    )


class EstadoPeriodoTest(unittest.TestCase):
    def test_modulo_invalido(self):
        _, code = estado_periodo(cursor(), 5, "otro", ahora=AHORA)
        self.assertEqual(code, 400)

    def test_institucion_inexistente(self):
        c = FakeCursor([])
        resp, code = estado_periodo(c, 99, "caracterizacion", ahora=AHORA)
        self.assertEqual(code, 404)
        self.assertIn("oae_id", resp)

    def test_sin_periodo(self):
        resp, code = estado_periodo(cursor(), 5, "caracterizacion", ahora=AHORA)
        self.assertEqual((resp, code), (PERIODO_CERRADO, 200))

    def test_institucion_fuera_del_periodo(self):
        resp, _ = estado_periodo(cursor(periodo()), 5, "caracterizacion", ahora=AHORA)
        self.assertEqual(resp, PERIODO_CERRADO)

    def test_periodo_vencido_sin_excepcion(self):
        c = cursor(periodo(fecha_fin=datetime(2026, 1, 31)), {"habilitado": True})
        resp, _ = estado_periodo(c, 5, "caracterizacion", ahora=AHORA)
        self.assertEqual(resp, PERIODO_CERRADO)

    def test_excepcion_no_habilitada(self):
        c = cursor(periodo(excepcion=True), {"habilitado": False})
        resp, _ = estado_periodo(c, 5, "caracterizacion", ahora=AHORA)
        self.assertEqual(resp, PERIODO_CERRADO)

    def test_caracterizacion_abierto(self):
        c = cursor(periodo(), {"habilitado": True}, preguntas=[1, 2, 3])
        resp, code = estado_periodo(c, 5, "caracterizacion", ahora=AHORA)
        self.assertEqual(code, 200)
        self.assertEqual(resp["periodo_id"], 7)
        self.assertTrue(resp["habilitado"])
        self.assertEqual(resp["preguntas_habilitadas"], [1, 2, 3])
        self.assertFalse(resp["caracterizacion_completado"])
        self.assertFalse(resp["transacciones_completado"])

    def test_caracterizacion_no_habilitada_sin_preguntas(self):
        estado = {"oae_id": 5, "oae": "X", "habilitado": False, "estado": "x", "estado_id": 1}
        c = cursor(periodo(), {"habilitado": True}, estado=estado, preguntas=[1])
        resp, _ = estado_periodo(c, 5, "caracterizacion", ahora=AHORA)
        self.assertEqual(resp["preguntas_habilitadas"], [])

    def test_en_validacion_deshabilita(self):
        estado = {"oae_id": 5, "oae": "X", "habilitado": True, "estado": "x", "estado_id": 2}
        c = cursor(periodo(), {"habilitado": True}, estado=estado)
        resp, _ = estado_periodo(c, 5, "caracterizacion", ahora=AHORA)
        self.assertFalse(resp["habilitado"])

    def test_perfil_cierre(self):
        c = cursor(periodo(perfil_cierre=1), {"habilitado": True}, cumplimiento={"oae_id": 5})
        self.assertEqual(estado_periodo(c, 5, "caracterizacion", ahora=AHORA)[0]["perfil_cierre"], 2)
        c = cursor(periodo(perfil_cierre=1), {"habilitado": True})
        self.assertEqual(estado_periodo(c, 5, "caracterizacion", ahora=AHORA)[0]["perfil_cierre"], 3)

    def test_transacciones(self):
        c = cursor(periodo(transacciones=True), {"habilitado": True}, preguntas=[1])
        resp, _ = estado_periodo(c, 5, "transacciones", ahora=AHORA)
        self.assertTrue(resp["periodo_abierto"])
        self.assertNotIn("preguntas_habilitadas", resp)
        c = cursor(periodo(transacciones=False), {"habilitado": True})
        self.assertFalse(estado_periodo(c, 5, "transacciones", ahora=AHORA)[0]["periodo_abierto"])

    def test_primer_ingreso_solo_perfil_2(self):
        c = cursor(periodo(), {"habilitado": True})
        estado_periodo(c, 5, "caracterizacion", rut=1, headers={"perfil": "2", "oae": "5"}, ahora=AHORA)
        self.assertTrue(any(s.startswith("UPDATE") for s in c.ejecutadas))
        c = cursor(periodo(), {"habilitado": True})
        estado_periodo(c, 5, "caracterizacion", rut=1, headers={"perfil": "3", "oae": "5"}, ahora=AHORA)
        self.assertFalse(any(s.startswith("UPDATE") for s in c.ejecutadas))


class MesesTest(unittest.TestCase):
    def test_meses_y_anio(self):
        from backend.shared.periodos.transacciones import meses_esperados, anio_transacciones

        self.assertEqual(meses_esperados(datetime(2026, 1, 5)), 12)
        self.assertEqual(meses_esperados(datetime(2026, 10, 5)), 9)
        self.assertEqual(anio_transacciones(datetime(2026, 1, 5)), 2025)
        self.assertEqual(anio_transacciones(datetime(2026, 10, 5)), 2026)


if __name__ == "__main__":
    unittest.main()
