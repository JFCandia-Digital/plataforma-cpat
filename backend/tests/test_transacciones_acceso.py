"""
Alcance por institución y periodo en transacciones (hallazgos F17 y F30).
"""

import inspect
import json
import unittest
import uuid
from unittest import mock

from flask import Flask

from backend.modules.transaccion.functions import s3_actions  # noqa: F401  (transactions <-> s3_actions)
from backend.modules.transaccion.functions.transactions import Transactions
from backend.modules.transaccion.models.errors import UserPermissions
from backend.modules.transaccion.routes import transaccion as rutas
from backend.modules.transaccion.routes.transaccion import check_query_oae

# Ministerio 100 con hijas 30 y 31
HIJAS_100 = json.dumps([{"id": 30, "nombre": "A"}, {"id": 31, "nombre": "B"}])


class CheckQueryOaeTest(unittest.TestCase):
    def check(self, header, query, perfil):
        with mock.patch.object(Transactions, "query_all_institutions", return_value=HIJAS_100) as consulta:
            return check_query_oae(header, query, perfil), consulta

    def test_admin_e_invitado_general_cualquier_oae(self):
        for perfil in (1, 6):
            self.assertEqual(self.check(10, 99, perfil)[0], 99)

    def test_ministerial_su_ministerio_y_sus_hijas(self):
        self.assertEqual(self.check(100, 100, 7)[0], 100)
        resultado, consulta = self.check(100, 31, 7)
        self.assertEqual(resultado, 31)
        consulta.assert_called_once_with(100, 7)

    def test_ministerial_oae_ajena(self):
        # F17: antes el perfil 7 devolvía cualquier oae_id del query
        with self.assertRaises(UserPermissions):
            self.check(100, 99, 7)

    def test_institucionales_solo_su_oae(self):
        for perfil in (2, 3, 4, 5, 8):
            self.assertEqual(self.check(30, 30, perfil)[0], 30)
            with self.assertRaises(UserPermissions):
                self.check(30, 31, perfil)

    def test_perfil_desconocido(self):
        with self.assertRaises(UserPermissions):
            self.check(30, 30, 9)


class ValidacionArchivoTest(unittest.TestCase):
    """F30: /transacciones/validacion aplica el periodo y exige el archivo registrado de la institución."""

    ARCHIVO = uuid.UUID("12345678-1234-5678-1234-567812345678")

    def validar(self, perfil=2, periodo_abierto=True, registrado=str(ARCHIVO), agregar=True):
        app = Flask(__name__)
        handler = inspect.unwrap(rutas.validate_file_transactions)
        with (
            mock.patch.object(Transactions, "valida_perfil", return_value=True),
            mock.patch.object(Transactions, "valida_permisos", return_value=json.dumps({"agregar": agregar})),
            mock.patch.object(Transactions, "select_transaction_register", return_value=registrado),
            mock.patch.object(
                rutas, "estado_periodo_actual", return_value=({"periodo_abierto": periodo_abierto}, 200)
            ) as periodo,
            mock.patch.object(rutas.s3_actions, "read_s3_object", return_value={"xlsx_valid": 1}) as leer,
            app.test_request_context(),
        ):
            resultado = handler(
                {"oae": 30, "rut": 11111111, "perfil": perfil}, {"oae_id": 30, "nombre_archivo": self.ARCHIVO}
            )
        return resultado, periodo, leer

    def test_periodo_cerrado(self):
        resultado, _, leer = self.validar(periodo_abierto=False)
        self.assertEqual(resultado[1], 423)
        leer.assert_not_called()

    def test_admin_fuera_de_periodo(self):
        _, periodo, leer = self.validar(perfil=1, periodo_abierto=False)
        periodo.assert_not_called()
        leer.assert_called_once()

    def test_archivo_no_registrado(self):
        for registrado in ([], "otro-uuid"):
            resultado, _, leer = self.validar(registrado=registrado)
            self.assertEqual(resultado[1], 404, registrado)
            leer.assert_not_called()

    def test_sin_permiso_agregar(self):
        resultado, _, leer = self.validar(agregar=False)
        self.assertEqual(resultado[1], 403)
        leer.assert_not_called()

    def test_archivo_registrado_en_periodo(self):
        _, periodo, leer = self.validar()
        periodo.assert_called_once_with(30, "transacciones")
        leer.assert_called_once()
        self.assertEqual(leer.call_args.kwargs["file_name"], str(self.ARCHIVO) + ".xlsx")


class ArchivoExisteTest(unittest.TestCase):
    """GET /transacciones/archivo valida perfil e institución una sola vez, antes de consultar el archivo."""

    def consultar(self, perfil, oae_header, oae_query):
        handler = inspect.unwrap(rutas.validate_transaction_file_exists)
        with (
            mock.patch.object(Transactions, "valida_perfil", return_value=True) as perfil_valido,
            mock.patch.object(Transactions, "query_all_institutions", return_value=HIJAS_100) as hijas,
            mock.patch.object(
                Transactions, "valida_permisos", return_value=json.dumps({"agregar": True, "borrar": True})
            ),
            mock.patch.object(Transactions, "verify_file_exists", return_value={"archivo": "x"}) as archivo,
            mock.patch.object(rutas, "validate_delete_file") as validar_borrado,
            mock.patch.object(rutas, "estado_periodo_actual", return_value=({"periodo_abierto": True}, 200)),
        ):
            try:
                resultado = handler({"oae": oae_header, "rut": 11111111, "perfil": perfil}, {"oae_id": oae_query})
            except UserPermissions:
                resultado = UserPermissions
        return resultado, perfil_valido, hijas, archivo, validar_borrado

    def test_valida_una_sola_vez(self):
        resultado, perfil_valido, hijas, archivo, _ = self.consultar(7, 100, 30)
        self.assertEqual(resultado[1], 200)
        perfil_valido.assert_called_once()
        hijas.assert_called_once_with(100, 7)
        archivo.assert_called_once_with(30)

    def test_institucion_ajena_no_llega_al_archivo(self):
        resultado, _, _, archivo, validar_borrado = self.consultar(7, 100, 99)
        self.assertIs(resultado, UserPermissions)
        validar_borrado.assert_not_called()
        archivo.assert_not_called()


if __name__ == "__main__":
    unittest.main()
