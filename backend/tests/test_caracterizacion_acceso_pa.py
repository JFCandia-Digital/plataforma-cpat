"""
Acceso por institución en las rutas de caracterización (hallazgos F3, F4, F10, F11, F12 y F13).

Los handlers se prueban sin sus decoradores (inspect.unwrap): JWT, check_permission y auditoría tienen sus
propios tests; aquí importa que el handler ate el PA o el oae del path a la institución del header.
"""

import inspect
import unittest
from unittest.mock import patch

from flask import Flask, g

from backend.modules.caracterizacion.bussines.formulario import NotAdminError, puede_editar_pa, read_procedimiento
from backend.modules.caracterizacion.routes import caracterizacion as rutas

# PA 500 de la institución 30, hija del ministerio 100
PA_ELIMINADO = {"id_institucion": 30, "padre": 100, "estado": "Eliminado", "codigo_procedimiento": None}
PA_COMPLETADO = {**PA_ELIMINADO, "estado": "Completado"}


def headers(perfil, oae, rut=11111111):
    return {"perfil": perfil, "oae": oae, "rut": rut}


class HandlerTestCase(unittest.TestCase):
    def setUp(self):
        self.app = Flask(__name__)

    def call(self, nombre, *args):
        handler = inspect.unwrap(getattr(rutas, nombre))
        with self.app.test_request_context():
            g.data = {}
            return self.app.make_response(handler(*args))


class PuedeEditarPaTest(unittest.TestCase):
    def test_admin_edita_en_cualquier_institucion(self):
        self.assertTrue(puede_editar_pa(1, 99, 30))
        self.assertTrue(puede_editar_pa(1, None, 30))

    def test_solo_su_institucion(self):
        for perfil in (2, 3, 4, 5, 6, 7, 8):
            self.assertTrue(puede_editar_pa(perfil, 30, 30), perfil)
            self.assertFalse(puede_editar_pa(perfil, 31, 30), perfil)

    def test_ministerial_no_edita_hijas(self):
        self.assertFalse(puede_editar_pa(7, 100, 30))

    def test_sin_oae(self):
        self.assertFalse(puede_editar_pa(2, None, 30))

    def test_compara_como_entero(self):
        self.assertTrue(puede_editar_pa(2, "30", 30))
        self.assertTrue(puede_editar_pa(2, 30, "30"))


class RegistroRutasTest(unittest.TestCase):
    """Guarda contra decoradores huérfanos: cada ruta debe resolver a su propio handler."""

    def test_cada_ruta_llega_a_su_handler(self):
        app = Flask(__name__)
        app.register_blueprint(rutas.blp)
        esperado = {
            ("/caracterizacion/change_pa_status", "PUT"): "change_pa_status",
            ("/caracterizacion/filtro-pa", "GET"): "list_pas_filter",
        }
        encontrado = {}
        for regla in app.url_map.iter_rules():
            for metodo in regla.methods - {"HEAD", "OPTIONS"}:
                if (regla.rule, metodo) in esperado:
                    encontrado[(regla.rule, metodo)] = inspect.unwrap(app.view_functions[regla.endpoint]).__name__
        self.assertEqual(encontrado, esperado)


class ChangePaStatusTest(HandlerTestCase):
    """F11: restaurar un PA exige que sea de la institución del header y que esté Eliminado."""

    def restaurar(self, perfil, oae, pa):
        with (
            patch.object(rutas, "institucion_de_pa", return_value=pa),
            patch.object(rutas, "change_pa_status_procedimiento", return_value="ok") as cambiar,
            patch.object(rutas, "_build_caracterizacion_status_detail", return_value={}),
        ):
            response = self.call("change_pa_status", headers(perfil, oae), {"pa_id": 500})
        return response, cambiar

    def test_pa_inexistente(self):
        response, cambiar = self.restaurar(4, 30, None)
        self.assertEqual(response.status_code, 404)
        cambiar.assert_not_called()

    def test_pa_de_otra_institucion(self):
        for perfil in (2, 3, 4, 7):
            response, cambiar = self.restaurar(perfil, 31, PA_ELIMINADO)
            self.assertEqual(response.status_code, 403, perfil)
            cambiar.assert_not_called()

    def test_solo_desde_eliminado(self):
        response, cambiar = self.restaurar(4, 30, PA_COMPLETADO)
        self.assertEqual(response.status_code, 409)
        cambiar.assert_not_called()

    def test_restaura_pa_propio(self):
        response, cambiar = self.restaurar(4, 30, PA_ELIMINADO)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(cambiar.call_args.kwargs["oae_id"], 30)

    def test_admin_restaura_en_la_institucion_del_pa(self):
        # el admin con sesión en la 10 restaura un PA de la 30: la purga de transacciones va a la 30
        response, cambiar = self.restaurar(1, 10, PA_ELIMINADO)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(cambiar.call_args.kwargs["oae_id"], 30)


class PaTypePatchTest(HandlerTestCase):
    """F10: cambiar el tipo de registro exige un PA de la institución del header, y que sea editable."""

    def patch_tipo(self, perfil, oae_header, oae_path, pa_id="500", pa=PA_COMPLETADO, editable=True):
        with (
            patch.object(rutas, "institucion_de_pa", return_value=pa) as inst,
            patch.object(rutas, "pa_type_is_editable", return_value=editable),
            patch.object(rutas, "chequear_periodo_institucion", return_value=200) as periodo,
            patch.object(rutas, "update_procedimiento_tipo_registro") as actualizar,
        ):
            response = self.call(
                "pa_type_patch", {"tipo_procedimiento": "TR"}, headers(perfil, oae_header), oae_path, pa_id
            )
        return response, actualizar, periodo, inst

    def test_pa_id_no_numerico(self):
        response, actualizar, _, inst = self.patch_tipo(4, 30, 30, pa_id="abc")
        self.assertEqual(response.status_code, 404)
        inst.assert_not_called()
        actualizar.assert_not_called()

    def test_pa_inexistente(self):
        response, actualizar, _, _ = self.patch_tipo(4, 30, 30, pa=None)
        self.assertEqual(response.status_code, 404)
        actualizar.assert_not_called()

    def test_pa_de_otra_institucion_con_path_propio(self):
        response, actualizar, _, _ = self.patch_tipo(4, 31, 31)
        self.assertEqual(response.status_code, 403)
        actualizar.assert_not_called()

    def test_path_de_otra_institucion(self):
        response, actualizar, _, _ = self.patch_tipo(4, 30, 31)
        self.assertEqual(response.status_code, 403)
        actualizar.assert_not_called()

    def test_tipo_no_editable(self):
        response, actualizar, _, _ = self.patch_tipo(4, 30, 30, editable=False)
        self.assertEqual(response.status_code, 403)
        actualizar.assert_not_called()

    def test_ok_chequea_periodo_de_la_institucion_del_pa(self):
        response, actualizar, periodo, _ = self.patch_tipo(4, 30, 30)
        self.assertEqual(response.status_code, 200)
        actualizar.assert_called_once()
        self.assertEqual(periodo.call_args.kwargs["oae_id"], 30)

    def test_admin_en_cualquier_institucion(self):
        response, actualizar, _, _ = self.patch_tipo(1, 10, 31)
        self.assertEqual(response.status_code, 200)
        actualizar.assert_called_once()


class RespuestasPutTest(HandlerTestCase):
    """F3 y F4: el PUT de respuestas no toca PAs de otra institución (ni encola el aviso al codificador)."""

    def put(self, perfil, oae, pa_id="500", institucion=30):
        with (
            patch.object(rutas, "obtener_institucionid_por_pa", return_value=institucion),
            patch.object(rutas, "_encolar_aviso_codificador") as aviso,
        ):
            response = self.call("handle_respuestas_put", [{"id_pregunta": 2}], headers(perfil, oae), pa_id)
        return response, aviso

    def test_pa_id_no_numerico(self):
        response, aviso = self.put(4, 30, pa_id="abc")
        self.assertEqual(response.status_code, 400)
        aviso.assert_not_called()

    def test_pa_inexistente(self):
        response, aviso = self.put(4, 30, institucion=None)
        self.assertEqual(response.status_code, 404)
        aviso.assert_not_called()

    def test_pa_de_otra_institucion(self):
        for perfil in (2, 3, 4, 5, 7):
            response, aviso = self.put(perfil, 31)
            self.assertEqual(response.status_code, 403, perfil)
            aviso.assert_not_called()


class CrearFormularioTest(HandlerTestCase):
    """F12: crear un PA en el oae del path exige que sea la institución del header."""

    def crear(self, perfil, oae_header, oae_path):
        with patch.object(rutas, "chequear_periodo_institucion", return_value=404) as periodo:
            response = self.call("create_crear_form", {"nombre": "x"}, headers(perfil, oae_header), oae_path)
        return response, periodo

    def test_otra_institucion(self):
        response, periodo = self.crear(4, 30, 31)
        self.assertEqual(response.status_code, 403)
        periodo.assert_not_called()

    def test_su_institucion_sigue_al_chequeo_de_periodo(self):
        response, periodo = self.crear(4, 30, 30)
        self.assertEqual(response.status_code, 409)  # periodo cerrado (404 simulado): ya pasó el control de acceso
        periodo.assert_called_once()

    def test_admin_en_cualquier_institucion(self):
        _, periodo = self.crear(1, 10, 31)
        periodo.assert_called_once()


class ListarFormulariosTest(HandlerTestCase):
    """F13: el listado de registros respeta la institución del header y oae_id=0 no salta el control."""

    def listar(self, perfil, oae_header, oae_id, ca_id=None, inst=None, pa=None):
        with (
            patch.object(rutas, "info_institucion", return_value=inst),
            patch.object(rutas, "institucion_de_pa", return_value=pa),
            patch.object(rutas, "read_procedimiento", return_value=[{"id": 1}]) as leer,
        ):
            response = self.call("list_all_forms", headers(perfil, oae_header), oae_id, ca_id)
        return response, leer

    def test_oae_cero_no_lista_todo(self):
        for perfil in (1, 2, 6):
            response, leer = self.listar(perfil, 30, 0)
            self.assertEqual(response.status_code, 403, perfil)
            leer.assert_not_called()

    def test_sin_oae_solo_admin(self):
        response, leer = self.listar(2, 30, None)
        self.assertEqual(response.status_code, 403)
        leer.assert_not_called()
        response, leer = self.listar(1, 30, None)
        self.assertEqual(response.status_code, 200)
        leer.assert_called_once()

    def test_otra_institucion(self):
        response, leer = self.listar(4, 30, 31, inst={"id_institucion": 31, "padre": 100})
        self.assertEqual(response.status_code, 403)
        leer.assert_not_called()

    def test_su_institucion(self):
        response, _ = self.listar(4, 30, 30, inst={"id_institucion": 30, "padre": 100})
        self.assertEqual(response.status_code, 200)

    def test_ministerial_ve_hijas_e_invitado_general_todo(self):
        response, _ = self.listar(7, 100, 30, inst={"id_institucion": 30, "padre": 100})
        self.assertEqual(response.status_code, 200)
        response, _ = self.listar(6, 99, 30, inst={"id_institucion": 30, "padre": 100})
        self.assertEqual(response.status_code, 200)

    def test_institucion_inexistente(self):
        response, leer = self.listar(4, 30, 30, inst=None)
        self.assertEqual(response.status_code, 404)
        leer.assert_not_called()

    def test_pa_que_no_es_del_oae_del_path(self):
        # /caracterizacion/30/<PA de la 31>: no se puede usar el path propio para leer un PA ajeno
        response, leer = self.listar(4, 30, 30, ca_id="500", pa={"id_institucion": 31, "padre": 100})
        self.assertEqual(response.status_code, 404)
        leer.assert_not_called()

    def test_pa_propio(self):
        response, _ = self.listar(4, 30, 30, ca_id="500", pa={"id_institucion": 30, "padre": 100})
        self.assertEqual(response.status_code, 200)


class ReadProcedimientoTest(unittest.TestCase):
    def test_oae_cero_sin_admin(self):
        for oae_id in (0, None):
            with self.assertRaises(NotAdminError):
                read_procedimiento(perfil_id=2, oae_id=oae_id)


if __name__ == "__main__":
    unittest.main()
