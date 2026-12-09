# Changelog

## [4.8.0](https://github.com/digital-gob-cl/plataforma-cpat/compare/backend-v4.7.0...backend-v4.8.0) (2026-12-09)


### Nuevas Funcionalidades

* **backend:** ajusta la salida de cpat.f_transacciones_api ([4c82a8d](https://github.com/digital-gob-cl/plataforma-cpat/commit/4c82a8d74ba6dec88f9653428e1a15a22f181ece))
* **backend:** crea la función cpat.f_transacciones_api ([62ccaa6](https://github.com/digital-gob-cl/plataforma-cpat/commit/62ccaa696135b25e2895cbc5354ada45269c958f))
* **backend:** deja vigencia de cpat.v_registros en snake_case ([3c632f3](https://github.com/digital-gob-cl/plataforma-cpat/commit/3c632f36598b6f38a76822581aaec5373a819eb9))
* **backend:** elimina la función cpat.f_generar_llaves_v_registros ([3fd28eb](https://github.com/digital-gob-cl/plataforma-cpat/commit/3fd28eb3cfef8d0787725141163b36222025832e))
* **backend:** reemplaza cpat.v_registros por una vista con las respuestas en nomina ([7b3cf14](https://github.com/digital-gob-cl/plataforma-cpat/commit/7b3cf145e2060f8c26578b286e825e27300e79a3))


### Correcciones de Errores

* **backend:** acepta los nombres sgd y dgd en las transiciones de periodo ([2ad7101](https://github.com/digital-gob-cl/plataforma-cpat/commit/2ad710155ae79653bbffc77aa8b0f7ceb7b522b2))
* **backend:** alinea el alcance del invitado ministerial en estadísticas ([295e3a3](https://github.com/digital-gob-cl/plataforma-cpat/commit/295e3a3e56094464ff2ace31fa5d8d0ca45d97ad))
* **backend:** deja la comilla contra fórmulas solo en las exportaciones csv ([337d922](https://github.com/digital-gob-cl/plataforma-cpat/commit/337d9226e85d9606528c30a81d639fb0963fc0ea))
* **backend:** exige jwt_secret_key también en local ([7948348](https://github.com/digital-gob-cl/plataforma-cpat/commit/7948348076f7dc1971d2731e53bcb2533d437ea1))
* **backend:** exige registros completos al enviar el periodo a validación ([24a0a32](https://github.com/digital-gob-cl/plataforma-cpat/commit/24a0a3291b8fb65a6c1fd6b27752b3b8cf93ec84))
* **backend:** guarda el correo ingresado al sumar un usuario existente ([c2aac16](https://github.com/digital-gob-cl/plataforma-cpat/commit/c2aac1630607858cfa723efcfd93f43177a934bc))
* **backend:** limita al invitado ministerial a su ministerio al eliminar transacciones ([57aa899](https://github.com/digital-gob-cl/plataforma-cpat/commit/57aa899829a91adcfee33c204896c64ee3d118c7))
* **backend:** permite al invitado general generar los reportes solo_admin asignados ([f9b691b](https://github.com/digital-gob-cl/plataforma-cpat/commit/f9b691befad2cbfbe7e8ead8bf6ad2b9f7bd1e83))
* **backend:** permite al invitado ministerial ver las estadísticas de su ministerio ([f8ceb69](https://github.com/digital-gob-cl/plataforma-cpat/commit/f8ceb69981c187196321349c02e602481515bae3))
* **backend:** permite la autoedición de usuarios sin cambiar su estado ([2f1fd1a](https://github.com/digital-gob-cl/plataforma-cpat/commit/2f1fd1a6ba38cada6c282f8601f543b3e5687236))
* **backend:** renombra los estados de periodo dgd a sgd en una migración ([1db4d2d](https://github.com/digital-gob-cl/plataforma-cpat/commit/1db4d2d4447d691fe46d5853a75a9623ee2d2211))
* **backend:** restaura el endpoint para reactivar pa eliminados ([ee80a71](https://github.com/digital-gob-cl/plataforma-cpat/commit/ee80a71d85b22673a70b922288a435616fb40151))
* **backend:** restaura las estadísticas de todas las instituciones en el inicio ([dd81025](https://github.com/digital-gob-cl/plataforma-cpat/commit/dd810253528d483178d854c673d7a29469405fe5))
* **backend:** une las dos migraciones 0166 con una migración de merge ([66f4c7f](https://github.com/digital-gob-cl/plataforma-cpat/commit/66f4c7f8a4f4cc8d7f821e2f32b4e589fdf46211))
* **backend:** usa solo los nombres sgd en los estados de periodo ([53c86b7](https://github.com/digital-gob-cl/plataforma-cpat/commit/53c86b77eeb85785a932b17ac4cbd384363a7a9b))


### Documentación

* **backend:** explica por qué la migración 0171 no cambia objetos ([9a6d0af](https://github.com/digital-gob-cl/plataforma-cpat/commit/9a6d0afd7d024b1796a53b585e1d458d14b3acb7))
* **backend:** explica por qué la migración 9611c2f091be no cambia objetos ([ca98bb3](https://github.com/digital-gob-cl/plataforma-cpat/commit/ca98bb38d4b5fce28c9fa942e2e6715efc4d4541))


### Refactorización

* **backend:** define constantes para los mensajes de error repetidos ([81519f9](https://github.com/digital-gob-cl/plataforma-cpat/commit/81519f95e367f0dea6cba66deb883ef71078dbe0))
* **backend:** define constantes para los textos repetidos ([438bf83](https://github.com/digital-gob-cl/plataforma-cpat/commit/438bf83b6d8533d220a0bbabe44028c3a5d71c4c))
* **backend:** quita el código comentado de la clave jwt ([0aa9666](https://github.com/digital-gob-cl/plataforma-cpat/commit/0aa9666b0e8e6c1c68b12b76a2e0064104abead3))
* **backend:** quita la validación duplicada al consultar el archivo de transacciones ([08a8976](https://github.com/digital-gob-cl/plataforma-cpat/commit/08a89763903dfad7fb06963fb0f3b58ea1af46c6))
* **backend:** quita la variable sin usar al validar el id del registro ([345a723](https://github.com/digital-gob-cl/plataforma-cpat/commit/345a7237d2b2c53629c4bad7038c5dd60ad3ff71))
* **backend:** registra con logging.exception el error de las estadísticas ([e806472](https://github.com/digital-gob-cl/plataforma-cpat/commit/e80647204e6420c83ffced2309651451c6ff90a5))
* **backend:** registra con logging.exception los errores capturados ([05547ff](https://github.com/digital-gob-cl/plataforma-cpat/commit/05547ff49e00197e6df9d1844989e10d6362856e))
* **backend:** separa las validaciones del cambio de estado del periodo ([124950b](https://github.com/digital-gob-cl/plataforma-cpat/commit/124950bee18e7024216eba4945c99940f6ff5c61))
* **backend:** toma la región de la sonda s3 desde las variables de entorno ([ed85c70](https://github.com/digital-gob-cl/plataforma-cpat/commit/ed85c70ff80a8d7d157d9f8e5f5d28ae2267c67e))

## [4.7.0](https://github.com/digital-gob-cl/plataforma-cpat/compare/backend-v4.6.1...backend-v4.7.0) (2026-11-30)


### Nuevas Funcionalidades

* **backend:** agrega descripcion_api a cpat.alternativas ([c773772](https://github.com/digital-gob-cl/plataforma-cpat/commit/c7737720d69405fc2b11bd19358bfd089112b83c))


### Refactorización

* **backend:** renombra el endpoint /callback/claveunica a /auth/callback ([aaed00e](https://github.com/digital-gob-cl/plataforma-cpat/commit/aaed00e8609a9c03a4424996de543a5adf975d11))

## [4.6.1](https://github.com/digital-gob-cl/plataforma-cpat/compare/backend-v4.6.0...backend-v4.6.1) (2026-11-30)


### Correcciones de Errores

* **backend:** el motor de reportes prueba la conexion antes de usarla ([3b42712](https://github.com/digital-gob-cl/plataforma-cpat/commit/3b42712b3804ff2582571e4f6c4cb569ac22cc55))
* **backend:** el motor de reportes prueba la conexion antes de usarla ([8dd7d58](https://github.com/digital-gob-cl/plataforma-cpat/commit/8dd7d581cd01edb785be176128269c46afc7fc56))

## [4.6.0](https://github.com/digital-gob-cl/plataforma-cpat/compare/backend-v4.5.3...backend-v4.6.0) (2026-11-26)


### Nuevas Funcionalidades

* **frontend:** logout_web se lee al iniciar el contenedor, no al compilar ([ec70bad](https://github.com/digital-gob-cl/plataforma-cpat/commit/ec70bad0b91ed0450f8026b35b85f50c289dcba7))


### Correcciones de Errores

* **backend:** usa logging.exception en los except de administracion ([559a1e4](https://github.com/digital-gob-cl/plataforma-cpat/commit/559a1e4cc702b248f0da9e9216f213cd1f215144))

## [4.5.3](https://github.com/digital-gob-cl/plataforma-cpat/compare/backend-v4.5.2...backend-v4.5.3) (2026-11-26)


### Correcciones de Errores

* **backend:** el guardado de respuestas de un administrador no actualiza la fecha del procedimiento ([5f77ec8](https://github.com/digital-gob-cl/plataforma-cpat/commit/5f77ec8923b9c5a0d23110d863f0be0ab61ea07f))
* **backend:** estado-cumplimiento lee oae_id del query string con get ([9a020a4](https://github.com/digital-gob-cl/plataforma-cpat/commit/9a020a4fdb88b5051a63fc21a27c1a7d61819d37))
* **backend:** estado-cumplimiento lee rut y perfil del header con get ([a9f8891](https://github.com/digital-gob-cl/plataforma-cpat/commit/a9f88915d52f19bdafe715718f3d510acb3ed5f2))
* **backend:** estado-cumplimiento usa el oae_id de la url y valida el perfil del usuario ([ebb65a9](https://github.com/digital-gob-cl/plataforma-cpat/commit/ebb65a95ccd4b5750f167bc6b8de157352b6610d))
* **backend:** ordena por periodo_id el cumplimiento de la institución ([41c1a8c](https://github.com/digital-gob-cl/plataforma-cpat/commit/41c1a8c6612a62ed05bb7eba6dbba8fccef40fe7))

## [4.5.2](https://github.com/digital-gob-cl/plataforma-cpat/compare/backend-v4.5.1...backend-v4.5.2) (2026-11-26)


### Correcciones de Errores

* **backend:** corrige la detección del administrador y los errores ocultos en reportes ([237db3f](https://github.com/digital-gob-cl/plataforma-cpat/commit/237db3f5cc336ae94dfa0f9f619a6e90e8b4477c))
* **backend:** el guardado de respuestas devuelve la fecha de actualización ([b67e386](https://github.com/digital-gob-cl/plataforma-cpat/commit/b67e386e42e96e4b1ade56d11210782be153d051))

## [4.5.1](https://github.com/digital-gob-cl/plataforma-cpat/compare/backend-v4.5.0...backend-v4.5.1) (2026-11-24)


### Correcciones de Errores

* **backend:** registra en el log el diagnóstico de s3 al generar la u… ([d9b9bde](https://github.com/digital-gob-cl/plataforma-cpat/commit/d9b9bdefcfae02abb184fe37d3e6194214aaba37))
* **backend:** registra en el log el diagnóstico de s3 al generar la url de subida de transacciones ([bf0f6f4](https://github.com/digital-gob-cl/plataforma-cpat/commit/bf0f6f416f333cf176a2ccf16d2b2c69634ae628))

## [4.5.0](https://github.com/digital-gob-cl/plataforma-cpat/compare/backend-v4.4.0...backend-v4.5.0) (2026-11-20)


### Nuevas Funcionalidades

* **backend:** copia tooltip_descripcion a descripcion_api en cpat.preguntas ([779006e](https://github.com/digital-gob-cl/plataforma-cpat/commit/779006ee0fd8036f05c8f32c4f6539b63d386d0c))
* **backend:** fija llave_api y busqueda_api de cpat.preguntas ([aa6de26](https://github.com/digital-gob-cl/plataforma-cpat/commit/aa6de26568675ef351e99d16f777c768a19465a3))
* **backend:** publica las preguntas 11 y 42 como columnas sí/no en v_registros ([4a39581](https://github.com/digital-gob-cl/plataforma-cpat/commit/4a39581124b7e15ee27d6ea08a15677f0ed6cb90))


### Correcciones de Errores

* **backend:** elimina f_transacciones_old antes de recrear t_transacciones en la 0153 ([0aea9a8](https://github.com/digital-gob-cl/plataforma-cpat/commit/0aea9a87fc8b2212904224092116e64a8d07bf75))

## [4.4.0](https://github.com/digital-gob-cl/plataforma-cpat/compare/backend-v4.3.4...backend-v4.4.0) (2026-11-20)


### Nuevas Funcionalidades

* **backend:** agrega busqueda_api a cpat.preguntas ([7c7cf84](https://github.com/digital-gob-cl/plataforma-cpat/commit/7c7cf84c9585afab1b5c02058fe196753949823d))
* **backend:** agrega nivel_institucion, ministerio y codigo_ministerio a f_transacciones ([4baef0a](https://github.com/digital-gob-cl/plataforma-cpat/commit/4baef0a01c450fe073d9f4e3c02dce5c4f9cc01b))
* **backend:** elimina cpat.indicadores y las vistas sin uso ([e9c1247](https://github.com/digital-gob-cl/plataforma-cpat/commit/e9c124789d05e7cdfa2b36634daa40e71c32f94d))
* **backend:** elimina las funciones _res de public ([e755c41](https://github.com/digital-gob-cl/plataforma-cpat/commit/e755c419cbcfc09748786aa5ef6446139a8821a3))
* **backend:** elimina public.codigos y public.f_actualiza_padre ([0ab50ae](https://github.com/digital-gob-cl/plataforma-cpat/commit/0ab50aef284ad82db45c4fa96c641a47af968398))
* **backend:** fija los valores de busqueda_api en cpat.preguntas ([9f35958](https://github.com/digital-gob-cl/plataforma-cpat/commit/9f3595823103e76b0267ad7d445511c8060b41c9))
* **backend:** migra la vista v_registros, su función generadora y los renombres de llave_api ([87a4e3a](https://github.com/digital-gob-cl/plataforma-cpat/commit/87a4e3a0da02c09830846bfab9e91195021e4448))


### Correcciones de Errores

* **backend:** agrega el import de json en detail_builder y aplica ruff format ([65b0f66](https://github.com/digital-gob-cl/plataforma-cpat/commit/65b0f669f01d62383bea200955fc4ad9505993a0))
* **backend:** cambios en registros de auditoria ([d9825f4](https://github.com/digital-gob-cl/plataforma-cpat/commit/d9825f45766f060db3d314f402cee5e3bf42e583))
* **backend:** cambios en registros de auditoria ([347ca7d](https://github.com/digital-gob-cl/plataforma-cpat/commit/347ca7d0649286b6ca6c36edd59a75652df08805))
* **backend:** se editan los bloques except ([a572e27](https://github.com/digital-gob-cl/plataforma-cpat/commit/a572e2769cfa67210c84369c8d40f01479ce5b3f))
* **backend:** usa logger.exception en bloques except ([a8f1f68](https://github.com/digital-gob-cl/plataforma-cpat/commit/a8f1f6866b81cbbd1f6d8f437901899bbd7e7466))


### Refactorización

* **backend:** elimina los endpoints y el modelo de indicadores de reportes ([a0e0385](https://github.com/digital-gob-cl/plataforma-cpat/commit/a0e038509839d9dbd60bab44082a5fdd1d7255a5))

## [4.3.4](https://github.com/digital-gob-cl/plataforma-cpat/compare/backend-v4.3.3...backend-v4.3.4) (2026-11-18)


### Correcciones de Errores

* **backend:** el reporte sube a s3 en la region del ambiente ([491db59](https://github.com/digital-gob-cl/plataforma-cpat/commit/491db59e37e134e0c4ce25f4d3cc9d1bb77f59c9))
* **backend:** el reporte sube a s3 en la region del ambiente ([5509368](https://github.com/digital-gob-cl/plataforma-cpat/commit/55093683f649ecc6d3ddc5fd1c25eee7f558a7c5))

## [4.3.3](https://github.com/digital-gob-cl/plataforma-cpat/compare/backend-v4.3.2...backend-v4.3.3) (2026-11-18)


### Correcciones de Errores

* **migracion:** un dump con la marca vieja corre las migraciones 167-190 ([3e63884](https://github.com/digital-gob-cl/plataforma-cpat/commit/3e638846bb644c50b4ce900a75b1c38321f484ea))

## [4.3.2](https://github.com/digital-gob-cl/plataforma-cpat/compare/backend-v4.3.1...backend-v4.3.2) (2026-11-18)


### Correcciones de Errores

* **backend:** el listado de reportes no usa options contra el proxy ([85681d8](https://github.com/digital-gob-cl/plataforma-cpat/commit/85681d8713f104f18fb689bbae57fd64889f95d3))
* **backend:** el listado de reportes no usa options contra el proxy ([697f5a0](https://github.com/digital-gob-cl/plataforma-cpat/commit/697f5a0a425aaf3dceba0ee825792bfb5a382b9a))

## [4.3.1](https://github.com/digital-gob-cl/plataforma-cpat/compare/backend-v4.3.0...backend-v4.3.1) (2026-11-18)


### Correcciones de Errores

* /reportes solo responde si el token es valido ([7d08c58](https://github.com/digital-gob-cl/plataforma-cpat/commit/7d08c58d21ba404e639f849fa11b0f5b81190cd6))
* **backend:** el trace id en cada línea de log, para enlazar trazas y logs en grafana ([f98a867](https://github.com/digital-gob-cl/plataforma-cpat/commit/f98a86788f1bd7679a83863c35bb808f14cc0eaa))
* **backend:** el trace id en cada línea de log, para enlazar trazas y logs en grafana ([66d6f2b](https://github.com/digital-gob-cl/plataforma-cpat/commit/66d6f2bb53730ef572587b065b7bfd957261026d))

## [4.3.0](https://github.com/digital-gob-cl/plataforma-cpat/compare/backend-v4.2.1...backend-v4.3.0) (2026-11-17)


### Nuevas Funcionalidades

* **migracion:** agrega llave_api y descripcion_api a preguntas ([a55749e](https://github.com/digital-gob-cl/plataforma-cpat/commit/a55749e3750b60b90107caf8144cc9f83987448d))


### Correcciones de Errores

* **backend:** cambia el módulo reports a reportes ([f0809d9](https://github.com/digital-gob-cl/plataforma-cpat/commit/f0809d96f7cc38c3a41224016575cffe9b0ece02))

## [4.2.1](https://github.com/digital-gob-cl/plataforma-cpat/compare/backend-v4.2.0...backend-v4.2.1) (2026-11-17)


### Correcciones de Errores

* **migracion:** reconoce la revision que ya tiene la base de produccion ([e498541](https://github.com/digital-gob-cl/plataforma-cpat/commit/e498541fe503cf39c1ae0533a38a902eca8e9b5f))
* **migracion:** reconoce la revision que ya tiene la base de produccion ([6218f8e](https://github.com/digital-gob-cl/plataforma-cpat/commit/6218f8ed73642899723fa19fb97d51d3caaf6ef7))

## [4.2.0](https://github.com/digital-gob-cl/plataforma-cpat/compare/backend-v4.1.2...backend-v4.2.0) (2026-11-17)


### Nuevas Funcionalidades

* agrega el esquema que cert ya tenia ([bb02754](https://github.com/digital-gob-cl/plataforma-cpat/commit/bb02754562aa599cb188d3374d051588a8eb52c5))
* **backend:** trazas con las consultas a postgres y un span por job de rq ([989e6ad](https://github.com/digital-gob-cl/plataforma-cpat/commit/989e6ad6a1f0d9ad076507d92defcf7f91146bbc))
* **backend:** trazas con las consultas a postgres y un span por job de rq ([e67473d](https://github.com/digital-gob-cl/plataforma-cpat/commit/e67473d016ade4ebebd203be4d76cb8c4f635ee4))
* **cert:** el API recibe ENV desde la variable de GitHub ([c5cbdca](https://github.com/digital-gob-cl/plataforma-cpat/commit/c5cbdcac42b3207cbd9ed5f10b6a74b2f3df8537))
* **cert:** el API recibe URL_GESTOR_CODIGO desde GitHub ([be24388](https://github.com/digital-gob-cl/plataforma-cpat/commit/be24388dbef42c2189a8ca7db41ed0ec12381407))
* despliega pre-staging con helm-deploy v3. ([ca07c52](https://github.com/digital-gob-cl/plataforma-cpat/commit/ca07c529c77b86e5c6d816e47a550ed2b83e634d))
* **root:** estructura inicial monorepo backend-frontend, just check en verde ([6e18a6f](https://github.com/digital-gob-cl/plataforma-cpat/commit/6e18a6fe5406a3d86e4bf8d4bae8523b62f6ee44))
* **root:** monorepo con despliegue a staging en main y releases a production ([992f5e7](https://github.com/digital-gob-cl/plataforma-cpat/commit/992f5e70ba837f6c2f8cef8e697b658772163047))


### Correcciones de Errores

* **administracion:** el ctd solo crea usuarios en su institución ([66a6b96](https://github.com/digital-gob-cl/plataforma-cpat/commit/66a6b96c28a6905b0688eed6967d82ea7c1aa23e))
* **administracion:** limita delete /usuarios/&lt;user_id&gt; a la institución propia ([b9e1390](https://github.com/digital-gob-cl/plataforma-cpat/commit/b9e13904bc9bf4c9e3210ec8a73d0e122acab79f))
* **administracion:** limita los datos de get /usuarios/&lt;user_id&gt; a la institución propia ([e2ac14a](https://github.com/digital-gob-cl/plataforma-cpat/commit/e2ac14a768feaed91bdb92f1b1c43ea0c4f13b56))
* **administracion:** limita put /usuarios/&lt;user_id&gt; a la institución propia ([83fc12f](https://github.com/digital-gob-cl/plataforma-cpat/commit/83fc12fb674076442040b9e61c435a0cfa73ffc3))
* **administracion:** valida el cambio de perfil en patch /usuarios/&lt;user_id&gt; ([7010424](https://github.com/digital-gob-cl/plataforma-cpat/commit/701042416471a3cb53e5e21c26b8c8d28bbcc9bd))
* agrega timeout a las llamadas http y avisa al codificador por rq ([062c3d1](https://github.com/digital-gob-cl/plataforma-cpat/commit/062c3d16471b840cf6b3f385916ad6ece3f813e9))
* arranca el worker rq sin client list ([8740070](https://github.com/digital-gob-cl/plataforma-cpat/commit/87400706a72817dbecee77cc78e30dbe82aa6226))
* arranca el worker rq sin client list ([ac4cfcd](https://github.com/digital-gob-cl/plataforma-cpat/commit/ac4cfcd4ee6aa7fae54c7f82e9508cd8283b67bf))
* **backend:** fix reportes y update rq 2.8 ([ba2eb2a](https://github.com/digital-gob-cl/plataforma-cpat/commit/ba2eb2a657689b6939a1668e03e879f0b03d721f))
* **caracterizacion:** limita delete de registros a la institución propia ([c69b294](https://github.com/digital-gob-cl/plataforma-cpat/commit/c69b294ecdce773b79c66e5725865d99b0b49dce))
* **caracterizacion:** purga transacciones en la institución del pa al eliminar como admin ([05a9e18](https://github.com/digital-gob-cl/plataforma-cpat/commit/05a9e18a014b9e065b4c83e61207c50596bccee2))
* **caracterizacion:** purga transacciones solo después del commit de save_respuestas ([2748392](https://github.com/digital-gob-cl/plataforma-cpat/commit/2748392b83f3c51563c0a75dd2581e10c80e2b2a))
* **caracterizacion:** valida la institución en get de respuestas del formulario ([37b14bd](https://github.com/digital-gob-cl/plataforma-cpat/commit/37b14bd79276874a6f2504dc2e12e1351c725c6c))
* **cert:** /refresh no valida el header rut como token de acceso ([15a219b](https://github.com/digital-gob-cl/plataforma-cpat/commit/15a219b28fff792ebca38aa12c878725f14557d9))
* **cert:** abrir el formulario del registro y no mandar perfil nulo ([89231d3](https://github.com/digital-gob-cl/plataforma-cpat/commit/89231d3f12749d2f7b77f7d810c3b436979b09c4))
* **cert:** apply.py acepta cualquier head único de la cadena ([8fa312b](https://github.com/digital-gob-cl/plataforma-cpat/commit/8fa312b01e4e22a3f12eacc289a37cc2f182aa68))
* **cert:** check_permission en auditoría ([77da443](https://github.com/digital-gob-cl/plataforma-cpat/commit/77da443cf31e0c8a0aa528ced1503877e45665e9))
* **cert:** check_permission en caracterizacion, transacciones y reportes ([b249e33](https://github.com/digital-gob-cl/plataforma-cpat/commit/b249e33ef50e53b9e882f03c33bf2c4bc22cc082))
* **cert:** check_permission en carga masiva y tareas programadas ([68baab0](https://github.com/digital-gob-cl/plataforma-cpat/commit/68baab0684162d5f72268818f463ced00e08a6a3))
* **cert:** check_permission en estado-periodo y endpoints restantes de administración ([5d2ef70](https://github.com/digital-gob-cl/plataforma-cpat/commit/5d2ef70a48e0d6c4dd9150f3c00044d9496afd06))
* **cert:** check_permission falla cerrado y protege escrituras de contenido ([8611546](https://github.com/digital-gob-cl/plataforma-cpat/commit/861154632fc6230b970ea41cdb779e8811fd77cc))
* **cert:** CSP connect-src para el source map de Swagger ([91e0d0e](https://github.com/digital-gob-cl/plataforma-cpat/commit/91e0d0e7dfe37330a1fbbfc24bd1a4fb5c5d941a))
* **cert:** el primer request del worker no deja colgado el contrato ([c3eec27](https://github.com/digital-gob-cl/plataforma-cpat/commit/c3eec277905a867530c70535deebfe1c1b33ddec))
* **cert:** el smoke manda Current-path como el SPA ([e03e939](https://github.com/digital-gob-cl/plataforma-cpat/commit/e03e939c9e1cd0ed03fad99a878b8afc2ca0feb7))
* **cert:** el smoke manda Current-path como el SPA ([361c56c](https://github.com/digital-gob-cl/plataforma-cpat/commit/361c56c46c6399b32f46a8f35eba255a3996892a))
* **cert:** elimina /envio_notificacion y /caracterizacion/verificar-registros ([838b960](https://github.com/digital-gob-cl/plataforma-cpat/commit/838b960e3441ddeb386702d382f6b75e73e2af2e))
* **cert:** migración que quita accesos de Gestión a perfiles no admin ([93c53c0](https://github.com/digital-gob-cl/plataforma-cpat/commit/93c53c03a54be234e95ded5fc79182e32b4eab42))
* **cert:** protege GET /usuarios/&lt;user_id&gt; con check_permission y self_param ([092b261](https://github.com/digital-gob-cl/plataforma-cpat/commit/092b2616e4175ef128964808c0b24bc1584a3711))
* **cert:** quita TIME_FORMAT solo-hora del chart de cert ([4bd365a](https://github.com/digital-gob-cl/plataforma-cpat/commit/4bd365a0af3427e1d6e7603d04afd4a2dbe0571b))
* **cert:** quita TIME_FORMAT solo-hora del chart de cert ([741c064](https://github.com/digital-gob-cl/plataforma-cpat/commit/741c064275ee131f62f92bbdd8f17e5e10884cf9))
* **cert:** save_respuestas no deja el registro sin respuestas ([769108c](https://github.com/digital-gob-cl/plataforma-cpat/commit/769108ce0e3c326f111b175ecca7b0ea9601bf43))
* **cert:** save_respuestas no deja el registro sin respuestas ([c2e86c8](https://github.com/digital-gob-cl/plataforma-cpat/commit/c2e86c8003439047e6b1c8d3ee89f6aff89012c0))
* **cert:** separa /usuarios por método y agrega check_permission ([6ff28a7](https://github.com/digital-gob-cl/plataforma-cpat/commit/6ff28a7f3ef5a4449f60b676cd31506c5ba27433))
* **cert:** separa handlers de instituciones, perfiles y grupos con check_permission ([534e171](https://github.com/digital-gob-cl/plataforma-cpat/commit/534e1716508361308c3db2d58449b5e6222ebc05))
* **cert:** separa handlers de periodos y carga masiva con check_permission ([7f6cc39](https://github.com/digital-gob-cl/plataforma-cpat/commit/7f6cc39b563828041b9ca0bdf20cca16530cb6b3))
* **cert:** Swagger en /docs con CSP que deja ver la UI ([ef7ca99](https://github.com/digital-gob-cl/plataforma-cpat/commit/ef7ca993ce6f5167ec76c7aece312427f26d466d))
* conecta valkey con tls y usuario ([e407dfd](https://github.com/digital-gob-cl/plataforma-cpat/commit/e407dfd2618fc5d85edcf79ebf06f6de1819f37c))
* corre el api con el uid 10001 ([f437770](https://github.com/digital-gob-cl/plataforma-cpat/commit/f437770955fe841d934da1005cc5099289e66d8d))
* corrige nombres no definidos detectados por ruff ([4d14733](https://github.com/digital-gob-cl/plataforma-cpat/commit/4d14733bf2b3f98d2fe7de165a92ffd9e52bcb1e))
* **deps:** construye la imagen desde poetry.lock y fija opentelemetry ([0182b84](https://github.com/digital-gob-cl/plataforma-cpat/commit/0182b84cc2e83dd590daea5b1315c339345081eb))
* **deps:** construye la imagen desde poetry.lock y fija opentelemetry ([4fffbab](https://github.com/digital-gob-cl/plataforma-cpat/commit/4fffbab5d7e09fa5c59c28501da2824cbe885ae0))
* el seed avanza la secuencia con el tipo de setval ([fb43d20](https://github.com/digital-gob-cl/plataforma-cpat/commit/fb43d20d8013e0cadb09e4e2db5a4a40f0838fd0))
* la readiness consulta la base y valkey ([4782068](https://github.com/digital-gob-cl/plataforma-cpat/commit/4782068087c6caed100cde1c2bd1bf32167566fa))
* la sonda del worker espera el blpop de rq ([4396a1e](https://github.com/digital-gob-cl/plataforma-cpat/commit/4396a1e10d716467017dcf6c21633e79800f1731))
* la sonda del worker espera el blpop de rq ([d516d97](https://github.com/digital-gob-cl/plataforma-cpat/commit/d516d97f1e6a4c748ab081bc70e4da96f5ee5902))
* **local:** reportes y S3 usan las llaves del .env sin pisar el rol de cert ([0d8050e](https://github.com/digital-gob-cl/plataforma-cpat/commit/0d8050e259ed827e8c976b97436b8a7040be9f7d))
* migra solo al arrancar el api ([509216b](https://github.com/digital-gob-cl/plataforma-cpat/commit/509216b92bb178976b74e9e8fd2e6ccd6ecd094a))
* **migracion:** quita el drop previo en la migración de f_detecta_cierre ([cde20dd](https://github.com/digital-gob-cl/plataforma-cpat/commit/cde20dde3aab41670e6332aac8225bbe72aac680))
* **migracion:** quita el drop previo en la migración de f_detecta_cierre ([b47256f](https://github.com/digital-gob-cl/plataforma-cpat/commit/b47256fec35a83cf7645af67e9e5c84a5e81e6ff))
* permite upgrade head en una base vacia ([c417bd8](https://github.com/digital-gob-cl/plataforma-cpat/commit/c417bd8446ab7812256b61ff92224f3ab1960aff))
* quita el fallback dev, el log de la clave y el proxy a alloy ([2c1b138](https://github.com/digital-gob-cl/plataforma-cpat/commit/2c1b13841c7ea88c080327624c4e5e8ec33d590f))
* reconoce production como produccion ([d7ad522](https://github.com/digital-gob-cl/plataforma-cpat/commit/d7ad5220cc4680916f719146532f9ef3e222fd9e))


### Mejoras de Rendimiento

* **migracion:** reescribe f_chequeo_digital sin f_nomina_diagnostico ([6111f68](https://github.com/digital-gob-cl/plataforma-cpat/commit/6111f68ed65e7a541e63576a01f2fd6ff9272825))
* **migracion:** reescribe las funciones de reportes con cursores como consultas por conjuntos ([bceeeb2](https://github.com/digital-gob-cl/plataforma-cpat/commit/bceeeb23606f6f3b8891ce6b5cb0b40ee32a6d4e))
* **migracion:** reescribe las funciones de reportes con cursores como consultas por conjuntos ([0c49882](https://github.com/digital-gob-cl/plataforma-cpat/commit/0c49882f7b282a31fb1bc9beb933ee8f8a47300c))


### Refactorización

* **backend:** renombra el timeout de rnt al del catálogo de certificados de pisee ([db2131d](https://github.com/digital-gob-cl/plataforma-cpat/commit/db2131dd2ad566832e1471b13a912470874a9b51))
* **backend:** renombra el timeout de rnt al del catálogo de certificados de pisee ([fbcbc55](https://github.com/digital-gob-cl/plataforma-cpat/commit/fbcbc55e13a51a1973c9274be3ea9003d74c8125))
* **cert:** Helm y Docker quedan junto a cada aplicación ([f80d1d8](https://github.com/digital-gob-cl/plataforma-cpat/commit/f80d1d8d79e97e90a882e0df03a4c514647b2d74))
* **cert:** los conectores quedan en backend/libs ([4a78d06](https://github.com/digital-gob-cl/plataforma-cpat/commit/4a78d06aa3722cb2c936a8bdf4447400a8b3aee2))
* **cert:** paquete backend y autenticacion de devel ([e9c6da9](https://github.com/digital-gob-cl/plataforma-cpat/commit/e9c6da9a4b819ce2fb8dc4db1eaff52b829f4ea8))
* **cert:** una sola cadena Alembic en el módulo migracion ([4eb1fb2](https://github.com/digital-gob-cl/plataforma-cpat/commit/4eb1fb2b23862139d16dd11d30b853bbb0e9595d))
* renombra api y front a backend y frontend ([8ecdb64](https://github.com/digital-gob-cl/plataforma-cpat/commit/8ecdb64d3cd74baf23273851e72e6915de125d59))
* renombra api y front a backend y frontend ([d0457da](https://github.com/digital-gob-cl/plataforma-cpat/commit/d0457dacb20b1021e83658608be93564638409d0))
* **root:** elimina la carga rnt sin uso en front y back ([fec7c28](https://github.com/digital-gob-cl/plataforma-cpat/commit/fec7c28df58f0018ad711200219a029a2d26c50c))

## Change Log

Change log de todos los cambios relacionados al Back end de CPAT (monolito `backend/`).
Las versiones van sincronizadas con `frontend/CHANGELOG.md`: misma versión y fecha cuando un cambio toca ambos lados.

## version [4.0.15]-[2026-10-19]

### Security

- Token obligatorio en todo el API. El hook global (`exigir_jwt` en `app.py`) exige un JWT de acceso salvo en una lista blanca por nombre de endpoint: login ClaveÚnica (`/oauth`, `/callback/claveunica`, `/auth/exchange`, `/auth/local`, `/refresh`, `/logout`), `/health`, `/ready`, Swagger y los endpoints del notificador (protegidos con `X-API-Key`). Antes solo se exigía si llegaba el header `rut`: rutas de contenido (borrar documentos, ayudas, notificaciones, preguntas frecuentes), reportes (`/reports`, `/reports/<id>/content`, `/reports/jobs/<id>`) y auditoría respondían sin autenticación.

- Validación de `perfil` y `oae`. Si la petición trae esos headers, la combinación debe existir en `cpat.usuarios_instituciones_perfiles` para el rut del token; si no, 403 `perfil_invalido`. El administrador (perfil 1) puede indicar cualquier institución. Antes un usuario podía mandar `perfil: 1` y pasar los controles de administrador.

- Logout real y rotación del refresh token. Cada login crea una sesión (`sid`) que llevan todos sus tokens.
  - `POST /logout` (con el refresh token) revoca la sesión en Redis: sus access y refresh dejan de servir.
  - `/refresh` devuelve también un `refresh_token` nuevo, que vence cuando vencía el original: la sesión dura como máximo 9 h desde el login.
  - Si un refresh ya usado vuelve a llegar pasados 30 s, se revoca la sesión completa (401 `token_reused`).
  - Los tokens emitidos antes del cambio siguen sirviendo hasta que expiren.
  - Requiere el front 4.0.15, que guarda el refresh rotado y llama a `/logout`: desplegar ambos juntos.

- CORS limitado al origen del front (`BASE_URL`); antes aceptaba cualquier origen.

- Swagger (`/docs`, `/openapi.json`, `/docs-spec`) solo existe con `ENVIRONMENT` local, dev, devel o cert.

- Logs sin datos sensibles: no se registran el `state` ni la URL de ClaveÚnica, ni el header `Authorization` (`web_audit`), ni la `X-API-KEY` del servicio de correo.

- Imagen: `pip` del venv se actualiza en el build (26.0.1 tenía CVEs). `pip-audit` agregado al grupo dev de `pyproject.toml`.

### Fix

- `/refresh` respondía 401 si el cliente mandaba también el header `rut` (el hook lo validaba como access token).
https://github.com/digital-gob-cl/cpat-ms-backend-api/commit/0a00310

- El 401 de token inválido trae el motivo real (`Only non-refresh tokens are allowed`, `Not enough segments`, etc.) en vez de "Signature verification failed." para todo. Token revocado responde 401 `token_revoked`.

- Tarea programada histórico: import `utils.create_cron_job` inexistente en el monolito (el job moría al iniciar); nombres de función del microservicio antiguo (`app.scripts...`) en el estado y listado de tareas; si `f_guardado_historico()` falla, la tarea queda `Pendiente` en vez de marcarse `Completada`; logs de administración visibles en el worker.
https://github.com/digital-gob-cl/cpat-ms-backend-api/commit/6c7a189

## version [4.0.14]-[2026-10-15]

### Change

- Login ClaveÚnica: el callback ya no pone los tokens en la URL. Deja un código de un solo uso (60 s, Redis) que el front canjea en `POST /auth/exchange`. El `state` de OAuth queda atado a una cookie y sirve una sola vez. Usuarios inactivos no pueden entrar ni renovar sesión.
https://github.com/digital-gob-cl/cpat-ms-backend-api/commit/705a557

- Access token de 15 min y refresh de 9 h.
https://github.com/digital-gob-cl/cpat-ms-backend-api/commit/78bef19
