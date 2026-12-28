import os
import unittest

VERSIONS = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "modules", "migracion", "migrations", "versions")
)


def _leer(nombre):
    with open(os.path.join(VERSIONS, nombre), encoding="utf-8") as fh:
        return fh.read()


class MigracionBaseVaciaTest(unittest.TestCase):
    def test_f_estado_interop_se_borra_solo_si_existe(self):
        texto = _leer("0da4ef252a97_optimiza_f_estado_interop.py")
        upgrade = texto.split("def downgrade():", 1)[0]
        self.assertIn("DROP FUNCTION IF EXISTS cpat.f_estado_interop(int4);", upgrade)
        self.assertNotIn('DROP FUNCTION cpat.f_estado_interop(int4);', upgrade)

    def test_archiva_funciones_solo_si_existen(self):
        texto = _leer("adc7de565102_archiva_f_estadisticas_nomina_y_f_pa_.py")
        upgrade = texto.split("def downgrade():", 1)[0]
        self.assertIn("to_regprocedure('cpat.f_estadisticas_nomina(text[])')", upgrade)
        self.assertIn(
            "to_regprocedure('cpat.f_pa_envia_notificaciones(integer, integer, character varying)')",
            upgrade,
        )

    def test_columna_digital_se_crea_si_falta(self):
        texto = _leer("c4e8a1b27f30_columnas_y_tablas_que_cert_ya_tiene.py")
        upgrade = texto.split("def downgrade():", 1)[0]
        self.assertIn("ADD COLUMN IF NOT EXISTS digital boolean", upgrade)
        self.assertIn("ADD COLUMN IF NOT EXISTS fecha_eliminacion timestamp without time zone", upgrade)
        self.assertIn("ADD COLUMN IF NOT EXISTS id_codificador integer", upgrade)
        self.assertIn("CREATE TABLE IF NOT EXISTS cpat.procedimientos_integraciones", upgrade)
        self.assertIn("ADD COLUMN IF NOT EXISTS region character varying(200)", upgrade)
        self.assertIn("CREATE TABLE IF NOT EXISTS cpat.reportes_perfiles", upgrade)

    def test_tipos_del_volcado_se_crean_si_faltan(self):
        casos = (
            ("2ebf995827a9_optimiza_f_nomina_pa.py", "t_nomina_pa"),
            ("71d4ce3d860b_optimiza_f_transacciones.py", "t_transacciones"),
            ("6a72a07b0f5a_optimiza_f_estado_avance.py", "t_estado_avance"),
            ("277859a120fe_optimiza_f_pagos.py", "t_pagos"),
            ("2598237f87bc_optimiza_f_marco_normativo.py", "t_marco_normativo"),
            ("6cb858c3e9ca_optimiza_f_documentos_requeridos.py", "t_documentos_requeridos"),
        )
        for archivo, tipo in casos:
            with self.subTest(tipo=tipo):
                upgrade = _leer(archivo).split("def downgrade():", 1)[0]
                self.assertIn("_asegurar_tipo()", upgrade)
                self.assertIn(f"t.typname = '{tipo}'", upgrade)
                self.assertIn(f"CREATE TYPE cpat.{tipo} AS", upgrade)
