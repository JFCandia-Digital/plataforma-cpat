"""
PATCH /periodos/<id>/oaes: institución del header y transiciones por perfil (hallazgos F2, F7, F8 y F9).
"""

import unittest
from unittest.mock import MagicMock, patch

from marshmallow import ValidationError

from backend.modules.administracion.models.db_manager_periods import DBPeriodsManager
from backend.modules.administracion.validations.validate_periods import (
    ValidateModOAEPeriods,
    validar_modificacion_periodo_oae,
)

# Filas reales: sql_scripts/data/perfiles.csv y cpat.estado_periodos
PERFILES = [
    {"id": 1, "nombre": "administrador"},
    {"id": 2, "nombre": "coordinador_de_transformacion_digital"},
    {"id": 3, "nombre": "autoridad_institucional"},
    {"id": 4, "nombre": "editor"},
    {"id": 5, "nombre": "encargado_del_indicador"},
    {"id": 6, "nombre": "invitado_general"},
    {"id": 7, "nombre": "invitado_ministerial"},
    {"id": 8, "nombre": "invitado_institucional"},
]
ESTADOS = [
    {"id": 1, "estado": "En proceso"},
    {"id": 2, "estado": "En validación por la autoridad"},
    {"id": 3, "estado": "Rechazado por la autoridad"},
    {"id": 4, "estado": "Aprobado por la autoridad"},
    {"id": 5, "estado": "Enviado por el CTD"},
    {"id": 6, "estado": "Habilitado por la SGD"},
    {"id": 7, "estado": "Cerrado por la SGD"},
]
ADMIN, CTD, AI, EDITOR = 1, 2, 3, 4


class ValidarModificacionPeriodoOaeTest(unittest.TestCase):
    def test_admin_cualquier_institucion(self):
        self.assertIsNone(validar_modificacion_periodo_oae(31, "1", "10"))

    def test_no_admin_solo_su_institucion(self):
        for perfil in ("2", "3"):
            self.assertIsNone(validar_modificacion_periodo_oae(30, perfil, "30"))
            errores, status = validar_modificacion_periodo_oae(31, perfil, "30")
            self.assertEqual(status, 403)
            self.assertIn("oae_id", errores)

    def test_headers_invalidos(self):
        for perfil, oae in ((None, "30"), ("abc", "30"), ("2", None), ("2", "abc")):
            _, status = validar_modificacion_periodo_oae(30, perfil, oae)
            self.assertEqual(status, 403, (perfil, oae))


class ValidateModOAEPeriodsTest(unittest.TestCase):
    BODY = {"estado": 5, "habilitado": True, "oae_id": 30}

    def test_acepta_lo_que_manda_el_front(self):
        # patchPeriodsOaesDetail.service.js: estado numérico, habilitado booleano, oae_id numérico
        self.assertEqual(ValidateModOAEPeriods().load(self.BODY), self.BODY)

    def test_rechaza_strings(self):
        for campo, valor in (("estado", "4"), ("oae_id", "31")):
            with self.assertRaises(ValidationError, msg=campo):
                ValidateModOAEPeriods().load({**self.BODY, campo: valor})

    def test_habilitado_no_es_estricto_pero_se_ignora(self):
        # fields.Bool no tiene `strict` (queda como metadata): "true" se acepta, pero patch() recalcula
        # habilitado desde el estado de destino (ver test_habilitado_y_fecha_de_cierre_los_calcula_el_servidor)
        self.assertIs(ValidateModOAEPeriods().load({**self.BODY, "habilitado": "true"})["habilitado"], True)


class PatchPeriodoOaeTest(unittest.TestCase):
    estados = ESTADOS

    def patch_(self, perfil, destino, actual=1, oae_body=30, oae_header=30, habilitado=True, completo=True, cierre=2):
        manager = DBPeriodsManager()
        manager.queries = MagicMock()
        cursor = MagicMock()
        cursor.fetchall.side_effect = [PERFILES, self.estados]
        cursor.fetchone.return_value = {}
        with (
            patch.object(manager, "_check_open_period", return_value=({}, 200)),
            patch.object(manager, "_check_period_exists", return_value=({"perfil_cierre": cierre}, 200)),
            patch.object(manager, "_check_oae", return_value=({"estado": actual, "habilitado": habilitado}, 200)),
            patch.object(manager, "_get_user_profile", return_value={"perfil_id": perfil}),
            patch.object(manager, "_is_oae_with_all_PA_complete", return_value=completo),
            patch.object(manager, "get_profile_mails", return_value=[]),
            patch.object(manager, "_get_oae_name", return_value="OAE"),
            patch.object(manager, "_get_current_period_month_name", return_value="enero"),
        ):
            _, status = manager.patch(
                cursor=cursor,
                period_id=1,
                body={"oae_id": oae_body, "estado": destino, "habilitado": True},
                headers={"rut": 11111111, "perfil": str(perfil), "oae": str(oae_header)},
            )
        actualizado = manager.queries.update_query.call_args_list
        return status, actualizado

    def valores(self, actualizado):
        """(habilitado, estado, fecha_cierre) del UPDATE a periodos_oaes."""
        return [v for _, v in actualizado[0].kwargs["values"]]

    def test_otra_institucion(self):
        # F2/F7/F9: un CTD o AI de la 30 no cambia el periodo de la 31
        for perfil, destino, actual in ((CTD, 5, 1), (AI, 4, 2)):
            status, actualizado = self.patch_(perfil, destino, actual=actual, oae_body=31, oae_header=30)
            self.assertEqual(status, 403, perfil)
            self.assertEqual(actualizado, [])

    def test_admin_otra_institucion(self):
        status, _ = self.patch_(ADMIN, 7, actual=2, oae_body=31, oae_header=10)
        self.assertEqual(status, 200)

    def test_ctd_envia(self):
        for actual in (1, 3, 6):  # En proceso, Rechazado, Habilitado por la SGD
            for destino in (2, 5):
                status, actualizado = self.patch_(CTD, destino, actual=actual)
                self.assertEqual(status, 200, (actual, destino))

    def test_ctd_no_aprueba_ni_cierra_como_sgd(self):
        # F8: el CTD no se autoaprueba (4), no rechaza (3) ni cierra como SGD (6/7)
        for destino in (1, 3, 4, 6, 7):
            status, actualizado = self.patch_(CTD, destino, actual=1)
            self.assertEqual(status, 403, destino)
            self.assertEqual(actualizado, [])

    def test_ctd_no_envia_directo_si_cierra_la_autoridad(self):
        status, _ = self.patch_(CTD, 5, actual=1, cierre=AI)
        self.assertEqual(status, 403)
        status, _ = self.patch_(CTD, 2, actual=1, cierre=AI)
        self.assertEqual(status, 200)

    def test_autoridad_aprueba_o_rechaza_solo_en_validacion(self):
        for destino in (3, 4):
            self.assertEqual(self.patch_(AI, destino, actual=2)[0], 200, destino)
            self.assertEqual(self.patch_(AI, destino, actual=1)[0], 403, destino)
        for destino in (1, 2, 5, 6, 7):
            self.assertEqual(self.patch_(AI, destino, actual=2)[0], 403, destino)

    def test_otros_perfiles_sin_transiciones(self):
        for perfil in (EDITOR, 5, 6, 7, 8):
            self.assertEqual(self.patch_(perfil, 2, actual=1)[0], 403, perfil)

    def test_admin_habilita_y_cierra_como_sgd(self):
        for destino in (6, 7):
            self.assertEqual(self.patch_(ADMIN, destino, actual=2)[0], 200, destino)
        self.assertEqual(self.patch_(ADMIN, 4, actual=2)[0], 403)

    def test_cierre_exige_registros_completos(self):
        # F8: la completitud depende del estado de destino, no del habilitado que manda el cliente
        for perfil, destino, actual in ((CTD, 5, 1), (AI, 4, 2), (ADMIN, 7, 2)):
            status, actualizado = self.patch_(perfil, destino, actual=actual, completo=False)
            self.assertEqual(status, 401, (perfil, destino))  # ResponseFactory.not_allowed
            self.assertEqual(actualizado, [])

    def test_envio_a_validacion_exige_registros_completos(self):
        # La Autoridad no puede completar registros: si el CTD enviara incompleto, el error saldría recién al aprobar
        for actual in (1, 3, 6):
            status, actualizado = self.patch_(CTD, 2, actual=actual, completo=False)
            self.assertEqual(status, 401, actual)  # ResponseFactory.not_allowed
            self.assertEqual(actualizado, [])

    def test_mensaje_segun_el_destino(self):
        manager = DBPeriodsManager()
        manager.queries = MagicMock()
        cursor = MagicMock()
        cursor.fetchall.side_effect = [PERFILES, self.estados, PERFILES, self.estados]
        with (
            patch.object(manager, "_check_open_period", return_value=({}, 200)),
            patch.object(manager, "_check_period_exists", return_value=({"perfil_cierre": 2}, 200)),
            patch.object(manager, "_check_oae", return_value=({"estado": 1, "habilitado": True}, 200)),
            patch.object(manager, "_get_user_profile", return_value={"perfil_id": CTD}),
            patch.object(manager, "_is_oae_with_all_PA_complete", return_value=False),
        ):
            mensajes = [
                manager.patch(
                    cursor=cursor,
                    period_id=1,
                    body={"oae_id": 30, "estado": destino, "habilitado": True},
                    headers={"rut": 11111111, "perfil": str(CTD), "oae": "30"},
                )[0]["message"]
                for destino in (2, 5)
            ]
        self.assertEqual(mensajes[0], ["Para enviar a validación debe completar todos los registros."])
        self.assertEqual(mensajes[1], ["Para cerrar el periodo debe completar todos los registros."])

    def test_rechazo_no_exige_completitud(self):
        self.assertEqual(self.patch_(AI, 3, actual=2, completo=False)[0], 200)

    def test_habilitado_y_fecha_de_cierre_los_calcula_el_servidor(self):
        for destino, actual, cerrado in ((7, 2, True), (5, 1, True), (4, 2, True), (2, 1, False), (6, 2, False)):
            perfil = {7: ADMIN, 6: ADMIN, 5: CTD, 2: CTD, 4: AI}[destino]
            status, actualizado = self.patch_(perfil, destino, actual=actual)
            self.assertEqual(status, 200, destino)
            habilitado, estado, fecha_cierre = self.valores(actualizado)
            self.assertEqual(estado, destino)
            self.assertEqual(habilitado, not cerrado, destino)
            self.assertEqual(fecha_cierre is not None, cerrado, destino)

    def test_periodo_cerrado_para_la_institucion(self):
        status, actualizado = self.patch_(CTD, 5, actual=1, habilitado=False)
        self.assertEqual(status, 401)
        self.assertEqual(actualizado, [])


if __name__ == "__main__":
    unittest.main()
