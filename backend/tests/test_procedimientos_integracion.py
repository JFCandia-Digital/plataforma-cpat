"""Sincronización de 'Notifica mediante Casilla Única' desde procedimientos_integraciones."""

import json
import os
import sys
import unittest
from unittest.mock import MagicMock, patch

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from backend.modules.caracterizacion.bussines import (  # noqa: E402
    procedimientos_integracion as mod,
)

LABEL_CASILLA_UNICA = "Notifica mediante Casilla Única"


def _cursor_con_db(fetchall_filas=None, fetchone_filas=None, execute_side_effect=None):
    conn = MagicMock()
    conn.autocommit = True

    cur = MagicMock()
    cur.connection = conn
    if fetchall_filas is not None:
        cur.fetchall.side_effect = list(fetchall_filas)
    if fetchone_filas is not None:
        cur.fetchone.side_effect = list(fetchone_filas)
    if execute_side_effect is not None:
        cur.execute.side_effect = execute_side_effect

    connector = MagicMock()
    connector.__enter__.return_value = cur
    connector.__exit__.return_value = False

    return MagicMock(return_value=connector), cur, conn


class SincronizarCasillaUnicaTest(unittest.TestCase):
    def test_mapea_etapas_inserta_actualiza_y_loguea_conteos(self):
        db_mock, cur, conn = _cursor_con_db(
            fetchall_filas=[
                [
                    (771, 37, LABEL_CASILLA_UNICA),
                    (773, 73, LABEL_CASILLA_UNICA),
                    (774, 74, LABEL_CASILLA_UNICA),
                ],
                [
                    (10, 128),
                    (10, 129),
                    (11, 130),
                ],
            ],
            fetchone_filas=[
                (True,),  # insertada en pregunta 37
                (False,),  # sobrescrita en pregunta 73
                (True,),  # insertada en pregunta 74
            ],
        )

        with (
            patch.object(mod, "DbConnector", db_mock),
            self.assertLogs(mod.logger, level="INFO") as logs,
        ):
            mod.sincronizar_casilla_unica_integraciones()

        conn.commit.assert_called_once()
        conn.rollback.assert_not_called()
        self.assertTrue(conn.autocommit)

        inserts = [call for call in cur.execute.call_args_list if "INSERT INTO cpat.respuestas" in call.args[0]]
        self.assertEqual(len(inserts), 3)

        # Etapa 128 -> pregunta 37
        sql_insert = inserts[0].args[0]
        p0 = inserts[0].args[1]
        self.assertIn("rut_creador", sql_insert)
        self.assertIn("NULL", sql_insert)
        self.assertEqual(p0[0], 10)
        self.assertEqual(p0[1], 37)
        self.assertEqual(p0[2], 771)
        self.assertEqual(
            json.loads(p0[3]),
            {"id_alternativas_escogidas": [771], "texto_libre": LABEL_CASILLA_UNICA},
        )
        self.assertEqual(p0[4], LABEL_CASILLA_UNICA)
        self.assertEqual(len(p0), 7)

        # Etapa 130 -> pregunta 74
        p2 = inserts[2].args[1]
        self.assertEqual(p2[0], 11)
        self.assertEqual(p2[1], 74)
        self.assertEqual(p2[2], 774)

        self.assertTrue(any("2 insertadas, 1 sobrescritas" in msg for msg in logs.output))

    def test_no_cuenta_fila_cuando_ya_tiene_la_alternativa(self):
        db_mock, _, conn = _cursor_con_db(
            fetchall_filas=[
                [
                    (771, 37, LABEL_CASILLA_UNICA),
                    (773, 73, LABEL_CASILLA_UNICA),
                    (774, 74, LABEL_CASILLA_UNICA),
                ],
                [(10, 128)],
            ],
            fetchone_filas=[None],
        )

        with (
            patch.object(mod, "DbConnector", db_mock),
            self.assertLogs(mod.logger, level="INFO") as logs,
        ):
            mod.sincronizar_casilla_unica_integraciones()

        conn.commit.assert_called_once()
        self.assertTrue(any("0 insertadas, 0 sobrescritas" in msg for msg in logs.output))

    def test_falta_alternativa_hace_rollback_y_loguea_error(self):
        db_mock, cur, conn = _cursor_con_db(
            fetchall_filas=[
                [
                    (771, 37, LABEL_CASILLA_UNICA),
                    (773, 73, LABEL_CASILLA_UNICA),
                ]
            ]
        )

        with (
            patch.object(mod, "DbConnector", db_mock),
            self.assertLogs(mod.logger, level="ERROR") as logs,
        ):
            mod.sincronizar_casilla_unica_integraciones()

        conn.rollback.assert_called_once()
        conn.commit.assert_not_called()
        self.assertTrue(conn.autocommit)
        self.assertTrue(any("74" in msg for msg in logs.output))

    def test_actualiza_procedimientos_integraciones_llama_sincronizacion_si_upsert_ok(self):
        respuesta = MagicMock()
        respuesta.ok = True
        respuesta.content = json.dumps(
            [{"id_pa_cpat": 1, "etapa": "128", "anno": 2025, "cantidad_trx": 5, "activo": True}]
        ).encode("utf-8")

        with (
            patch.object(mod.requests, "get", return_value=respuesta),
            patch.object(mod, "upsert_notificador", return_value=True) as mock_upsert,
            patch.object(mod, "sincronizar_casilla_unica_integraciones") as mock_sync,
        ):
            mod.actualiza_procedimientos_integraciones()

        mock_upsert.assert_called_once()
        mock_sync.assert_called_once()

    def test_actualiza_procedimientos_integraciones_no_sincroniza_si_upsert_falla(self):
        respuesta = MagicMock()
        respuesta.ok = True
        respuesta.content = json.dumps(
            [{"id_pa_cpat": 1, "etapa": "128", "anno": 2025, "cantidad_trx": 5, "activo": True}]
        ).encode("utf-8")

        with (
            patch.object(mod.requests, "get", return_value=respuesta),
            patch.object(mod, "upsert_notificador", return_value=False) as mock_upsert,
            patch.object(mod, "sincronizar_casilla_unica_integraciones") as mock_sync,
        ):
            mod.actualiza_procedimientos_integraciones()

        mock_upsert.assert_called_once()
        mock_sync.assert_not_called()


if __name__ == "__main__":
    unittest.main()
