# Changelog

## [4.4.2](https://github.com/digital-gob-cl/plataforma-cpat/compare/frontend-v4.4.1...frontend-v4.4.2) (2026-12-07)


### Correcciones de Errores

* **frontend:** avisa que el correo ingresado se guarda al sumar un usuario existente ([ba77f19](https://github.com/digital-gob-cl/plataforma-cpat/commit/ba77f195c39d7798ecb6ad0c4b9b7096e18a9ee0))
* **frontend:** evitar get con oae indefinido al limpiar institución en transacciones ([0c70665](https://github.com/digital-gob-cl/plataforma-cpat/commit/0c7066501c342a2bc546689e13b4bb95b00444e3))
* **frontend:** impide que el usuario se edite o elimine en cualquiera de sus perfiles ([6d1b70b](https://github.com/digital-gob-cl/plataforma-cpat/commit/6d1b70b918ad5de7e72d34bdf1166f403cc4b0b3))
* **frontend:** impide vaciar el filtro de institución al invitado ministerial ([6b83670](https://github.com/digital-gob-cl/plataforma-cpat/commit/6b836702a31d2d54ab84c1fc1162702e1b37505b))
* **frontend:** usa los nombres sgd en los estados de periodo ([1cafe35](https://github.com/digital-gob-cl/plataforma-cpat/commit/1cafe35863f420a058a44580db95be5925328d8e))

## [4.4.1](https://github.com/digital-gob-cl/plataforma-cpat/compare/frontend-v4.4.0...frontend-v4.4.1) (2026-12-02)


### Correcciones de Errores

* **frontend:** usa la respuesta de estado-cumplimiento sin descartarla si no trae estado ([88582e7](https://github.com/digital-gob-cl/plataforma-cpat/commit/88582e7afe09a989d7a872f0f52609808116f2f1))


### Refactorización

* **frontend:** renombra la pagina /auth/callback a /auth/waiting ([7003f9f](https://github.com/digital-gob-cl/plataforma-cpat/commit/7003f9fcae06244b4242e2efd0c8f2e1f32058c9))

## [4.4.0](https://github.com/digital-gob-cl/plataforma-cpat/compare/frontend-v4.3.0...frontend-v4.4.0) (2026-11-26)


### Nuevas Funcionalidades

* **frontend:** logout_web se lee al iniciar el contenedor, no al compilar ([ec70bad](https://github.com/digital-gob-cl/plataforma-cpat/commit/ec70bad0b91ed0450f8026b35b85f50c289dcba7))
* **frontend:** logout_web se lee al iniciar el contenedor, no al compilar ([354fdad](https://github.com/digital-gob-cl/plataforma-cpat/commit/354fdad927bf5f0816548e816cf6d2b0327781fc))


### Correcciones de Errores

* **frontend:** la redirección a logout_web maneja el rechazo de la promesa ([58f702d](https://github.com/digital-gob-cl/plataforma-cpat/commit/58f702d173d121be2479941210ff27e42513acea))
* **frontend:** manejar la promesa de la redirección final del logout ([ac14fe7](https://github.com/digital-gob-cl/plataforma-cpat/commit/ac14fe78d25fe587c07084c1eae483c88aa1b4f3))


### Reversiones

* manejar la promesa de la redirección final del logout ([8d6d29b](https://github.com/digital-gob-cl/plataforma-cpat/commit/8d6d29b04a70ea07a7491c40a41fa87e9d097151))

## [4.3.0](https://github.com/digital-gob-cl/plataforma-cpat/compare/frontend-v4.2.3...frontend-v4.3.0) (2026-11-26)


### Nuevas Funcionalidades

* **frontend:** redirige a logout_web al terminar el cierre de sesión ([fa6d0f0](https://github.com/digital-gob-cl/plataforma-cpat/commit/fa6d0f071d660c658c2cccc79d0d6679b9d1a88b))


### Correcciones de Errores

* **frontend:** el cierre por inactividad revoca la sesión y cierra claveúnica ([9a0dd69](https://github.com/digital-gob-cl/plataforma-cpat/commit/9a0dd6909af041b0be34929b5cb9cd1fa68056eb))


### Reversiones

* **frontend:** vuelve la inactividad a 30 minutos ([1b018dc](https://github.com/digital-gob-cl/plataforma-cpat/commit/1b018dc890bf4965000ed9f5abe4eafcbbde0058))

## [4.2.3](https://github.com/digital-gob-cl/plataforma-cpat/compare/frontend-v4.2.2...frontend-v4.2.3) (2026-11-26)


### Correcciones de Errores

* **frontend:** actualiza la última actualización del registro al guardar respuestas ([334e69f](https://github.com/digital-gob-cl/plataforma-cpat/commit/334e69f5852283f3cdf95a92d7a6aff837c38d5a))
* **frontend:** evita que se corte el buscador en las pestañas de contenidos ([d3c0661](https://github.com/digital-gob-cl/plataforma-cpat/commit/d3c06614e4bc145e25298189a13b474f2244b564))
* **frontend:** limpia los selectores de perfil e institución al editar un usuario ([9747b7c](https://github.com/digital-gob-cl/plataforma-cpat/commit/9747b7cc3b515ab7c3c3cb59860cc91c191d152d))

## [4.2.2](https://github.com/digital-gob-cl/plataforma-cpat/compare/frontend-v4.2.1...frontend-v4.2.2) (2026-11-23)


### Correcciones de Errores

* **frontend:** elimina el segundo put que se enviaba a /transactions … ([23f037e](https://github.com/digital-gob-cl/plataforma-cpat/commit/23f037ed673f797516e01a0da6483da34bf6afaf))
* **frontend:** elimina el segundo put que se enviaba a /transactions tras subir el archivo a s3 ([1e763ce](https://github.com/digital-gob-cl/plataforma-cpat/commit/1e763ce7d7c53dd2af69e42736d19269404df80b))

## [4.2.1](https://github.com/digital-gob-cl/plataforma-cpat/compare/frontend-v4.2.0...frontend-v4.2.1) (2026-11-18)


### Correcciones de Errores

* /reportes solo responde si el token es valido ([7d08c58](https://github.com/digital-gob-cl/plataforma-cpat/commit/7d08c58d21ba404e639f849fa11b0f5b81190cd6))
* /reportes solo responde si el token es valido ([a189f50](https://github.com/digital-gob-cl/plataforma-cpat/commit/a189f50580a7acc7e69c9de73b5e1df5bfbd1486))
* **frontend:** renombra la página /reports a /reportes ([3fae2d2](https://github.com/digital-gob-cl/plataforma-cpat/commit/3fae2d2229ecba0e58d62c1d4e2644205cd4f2fa))

## [4.2.0](https://github.com/digital-gob-cl/plataforma-cpat/compare/frontend-v4.1.2...frontend-v4.2.0) (2026-11-17)


### Nuevas Funcionalidades

* **cert:** monorepo con frontend y trazas hacia Alloy ([bd7fa2d](https://github.com/digital-gob-cl/plataforma-cpat/commit/bd7fa2d1f73a9ed081da0764e2423ac705cdfaeb))
* despliega pre-staging con helm-deploy v3. ([ca07c52](https://github.com/digital-gob-cl/plataforma-cpat/commit/ca07c529c77b86e5c6d816e47a550ed2b83e634d))
* **root:** estructura inicial monorepo backend-frontend, just check en verde ([6e18a6f](https://github.com/digital-gob-cl/plataforma-cpat/commit/6e18a6fe5406a3d86e4bf8d4bae8523b62f6ee44))
* **root:** monorepo con despliegue a staging en main y releases a production ([992f5e7](https://github.com/digital-gob-cl/plataforma-cpat/commit/992f5e70ba837f6c2f8cef8e697b658772163047))


### Correcciones de Errores

* **cert:** abrir el formulario del registro y no mandar perfil nulo ([89231d3](https://github.com/digital-gob-cl/plataforma-cpat/commit/89231d3f12749d2f7b77f7d810c3b436979b09c4))
* **cert:** el front no intercepta las llamadas al API ([77efcb7](https://github.com/digital-gob-cl/plataforma-cpat/commit/77efcb7b226b81339596f0ea84cadfe2f6cbe167))
* **cert:** las trazas del front no van a hojas ni a CDNs ([fe564a6](https://github.com/digital-gob-cl/plataforma-cpat/commit/fe564a6b3cfa4caa2bc88b810573354f970cdda9))
* **cert:** las trazas del front usan una URL absoluta ([fe3c00b](https://github.com/digital-gob-cl/plataforma-cpat/commit/fe3c00b87f8b5b32e9867c9b372a2864ad7f4024))
* **cert:** rutas del front de reportes y estadísticas coinciden con url_path ([9754a00](https://github.com/digital-gob-cl/plataforma-cpat/commit/9754a00b970d4f177eed8a7f0ed8a6f9985276f1))
* **cert:** yarn install del front no exige Node 24.15 ([31d76e2](https://github.com/digital-gob-cl/plataforma-cpat/commit/31d76e2af34e8ad85812909b08e29add920cd295))
* corre nginx con el uid 101 ([62abb48](https://github.com/digital-gob-cl/plataforma-cpat/commit/62abb483fd345019009bf9a278ca148bcf272bef))
* **deps:** construye la imagen desde poetry.lock y fija opentelemetry ([0182b84](https://github.com/digital-gob-cl/plataforma-cpat/commit/0182b84cc2e83dd590daea5b1315c339345081eb))
* **frontend:** corrige incidencias de sonarqube ([f375b24](https://github.com/digital-gob-cl/plataforma-cpat/commit/f375b2405b9972ea9a8277342cb445d653f8f90f))
* **frontend:** corrige observaciones de accesibilidad de sonarqube ([48a17bd](https://github.com/digital-gob-cl/plataforma-cpat/commit/48a17bd560142bf60ceada220080cfe7b3b2aa32))
* **frontend:** corrige observaciones de sonarqube sobre mutación de props ([ec56285](https://github.com/digital-gob-cl/plataforma-cpat/commit/ec56285aaef674f6ef11a061bd311971316e8dc2))
* **frontend:** evita el backtracking en el regex de validación de correo ([1bae1ad](https://github.com/digital-gob-cl/plataforma-cpat/commit/1bae1adb00b9715ba79c2006d2246411b414e9ca))
* **frontend:** quita de main.scss ([fd05ad0](https://github.com/digital-gob-cl/plataforma-cpat/commit/fd05ad03433d8d95b456e37f8d991ef22f910e85))
* incluye las migraciones en la imagen del api ([9f616f4](https://github.com/digital-gob-cl/plataforma-cpat/commit/9f616f4e8a8545e5c48f17652a3005b231a7f58b))
* institucion sin nombre y creacion de nomina procedimientos ([160e892](https://github.com/digital-gob-cl/plataforma-cpat/commit/160e8925f1c4d97042d27417427d5fd87ed4e73e))
* issues qa ([b7c193a](https://github.com/digital-gob-cl/plataforma-cpat/commit/b7c193aa3bdd54bb08d415ef2990f7508928850d))
* **local:** reportes y S3 usan las llaves del .env sin pisar el rol de cert ([0d8050e](https://github.com/digital-gob-cl/plataforma-cpat/commit/0d8050e259ed827e8c976b97436b8a7040be9f7d))
* pre-empaqueta deps de OpenTelemetry para evitar 500 en la primera carga ([f560bcc](https://github.com/digital-gob-cl/plataforma-cpat/commit/f560bccf85460022e772b257794a7367b031a768))
* quita el fallback dev, el log de la clave y el proxy a alloy ([2c1b138](https://github.com/digital-gob-cl/plataforma-cpat/commit/2c1b13841c7ea88c080327624c4e5e8ec33d590f))
* reporte ([348027e](https://github.com/digital-gob-cl/plataforma-cpat/commit/348027e6499542ca3de57bc2c15871831acf7040))


### Documentación

* **cert:** el front local se instala con el yarn.lock del repo ([38f5499](https://github.com/digital-gob-cl/plataforma-cpat/commit/38f5499265678b8f62bf42e11a0ad51afd99f220))
* registra la excepcion de pre-staging ([1a20816](https://github.com/digital-gob-cl/plataforma-cpat/commit/1a20816a4819e78d0cd9c2d397e88b4487634a53))
* **root:** corrige instrucciones de arranque local ([13daa3a](https://github.com/digital-gob-cl/plataforma-cpat/commit/13daa3ae2278a76b050576b8c192ba0d171c3c57))


### Refactorización

* **frontend:** agrega una tabla base de gestión y migra seis tablas ([a0d6e91](https://github.com/digital-gob-cl/plataforma-cpat/commit/a0d6e917ac56570c1444c2a3899ac7bc5d955bf0))
* **frontend:** carga los textos de ayuda con el composable usehelpcontent ([8683875](https://github.com/digital-gob-cl/plataforma-cpat/commit/8683875a55569b642a57000ce1f6432a82233e00))
* **frontend:** centraliza el manejo de errores y las opciones del formulario de usuario ([36a90cf](https://github.com/digital-gob-cl/plataforma-cpat/commit/36a90cf15c849af385203fba17bd68b351789f7e))
* **frontend:** centraliza la carga del estado del período y del equipo ([6fbc3a0](https://github.com/digital-gob-cl/plataforma-cpat/commit/6fbc3a048db14e9b1a2ff106e24838d87999c35d))
* **frontend:** centraliza los headers de autenticación de los services en el helper ([598beb2](https://github.com/digital-gob-cl/plataforma-cpat/commit/598beb2770d6698ca9275631740519ae244b6f58))
* **frontend:** define el tipo de los modelos de perfil e institución ([82674d0](https://github.com/digital-gob-cl/plataforma-cpat/commit/82674d0b15b1aac03992822859f7cbcaad927634))
* **frontend:** deja con alt vacío las ilustraciones decorativas ([b228754](https://github.com/digital-gob-cl/plataforma-cpat/commit/b22875464fdba112fcb861637c69817cec7e0c2f))
* **frontend:** elimina componentes sin uso del home ([be90ecb](https://github.com/digital-gob-cl/plataforma-cpat/commit/be90ecbda0ded74870eafcaed49442bf2aabb5e1))
* **frontend:** elimina el canal de autoatención sin uso del adaptador de transacciones ([35b471d](https://github.com/digital-gob-cl/plataforma-cpat/commit/35b471d952823935d5cd37024b0dc85faffbad38))
* **frontend:** elimina el import sin uso de menuitems en la utilidad de tablas ([0e28bbe](https://github.com/digital-gob-cl/plataforma-cpat/commit/0e28bbe9cea2d41d562415c4c183718c5acb883a))
* **frontend:** elimina el import sin uso de usealertsstore en la página de equipo ([a8c45ab](https://github.com/digital-gob-cl/plataforma-cpat/commit/a8c45abd53293d358b2234ab2b6613db68ac4b67))
* **frontend:** elimina el import sin uso de watch en el gráfico de transacciones ([a64cc67](https://github.com/digital-gob-cl/plataforma-cpat/commit/a64cc67e59cccb9977c72d8c8a626e6ed63780c5))
* **frontend:** elimina imports sin uso en la pregunta del formulario y los filtros de auditoría ([eca3e6e](https://github.com/digital-gob-cl/plataforma-cpat/commit/eca3e6ee591242a3180f9e155570581f8c7847cc))
* **frontend:** elimina la variable sin uso oae_father en transacciones ([129a6eb](https://github.com/digital-gob-cl/plataforma-cpat/commit/129a6ebbe2c4cb86ff1a8e529a610fba67951add))
* **frontend:** elimina las dobles negaciones redundantes en condiciones ([76f6b61](https://github.com/digital-gob-cl/plataforma-cpat/commit/76f6b61df35cd607aaacc96ee23e3c33842d54c7))
* **frontend:** elimina los literales booleanos innecesarios en condiciones ([4fb640b](https://github.com/digital-gob-cl/plataforma-cpat/commit/4fb640b184521ec04f824274b108586f13cb140d))
* **frontend:** elimina recordssss.store.js, copia muerta de record.store ([09e87b5](https://github.com/digital-gob-cl/plataforma-cpat/commit/09e87b5225aca8f82548ded26e63987574ea13c5))
* **frontend:** evita clonar el arreglo de alternativas de opción múltiple ([08096fb](https://github.com/digital-gob-cl/plataforma-cpat/commit/08096fb7f7e444d0f705d439bb6d1de28ebb7dff))
* **frontend:** evita comparar contra literales booleanos en el estado del período ([752fdcd](https://github.com/digital-gob-cl/plataforma-cpat/commit/752fdcd251a70a14d1eb4b3b6b3a72d88ebbe5c4))
* **frontend:** extrae diálogo de confirmación, campos de usuario y lógica del sidebar ([007a32b](https://github.com/digital-gob-cl/plataforma-cpat/commit/007a32b661b00cd6f5fcad85e8f6972d3607616a))
* **frontend:** extrae el manejo del error 422 al cambiar el tipo de registro ([cc0a146](https://github.com/digital-gob-cl/plataforma-cpat/commit/cc0a146cb5c7d9a3bced991dd7d18bbc93d8efd8))
* **frontend:** extrae el ternario anidado del mensaje de error de contenidos ([21f36c9](https://github.com/digital-gob-cl/plataforma-cpat/commit/21f36c9033cea43a9a8390eaa4a76985b160752b))
* **frontend:** extrae las asignaciones de los return en la validación de formularios ([b14f979](https://github.com/digital-gob-cl/plataforma-cpat/commit/b14f979ee0e2eeb9ee9de1b18bd2ce3fad51f25f))
* **frontend:** extrae las asignaciones de los ternarios en los filtros de auditoría ([ef11e7f](https://github.com/digital-gob-cl/plataforma-cpat/commit/ef11e7f3dc11ce6993144a1f03507fdee2ab8bf1))
* **frontend:** extrae los ternarios anidados de enunciados, respuestas y preguntas frecuentes ([af93724](https://github.com/digital-gob-cl/plataforma-cpat/commit/af93724b99eb2b72b9b0063697d0f7d4403337c7))
* **frontend:** guarda y destruye la instancia del gráfico de transacciones ([1305c47](https://github.com/digital-gob-cl/plataforma-cpat/commit/1305c47a7f8ea034efe293ce94da3f5c6410af08))
* **frontend:** lanza objetos error en lugar de strings ([24084f6](https://github.com/digital-gob-cl/plataforma-cpat/commit/24084f68c7c8d882fbb73927f6671f2cd3789258))
* **frontend:** migra contenidos, registros, equipo y usuarios a la tabla base ([704aa9b](https://github.com/digital-gob-cl/plataforma-cpat/commit/704aa9be453ea2b00821749ed52872d2b4ea68de))
* **frontend:** quita required del prop sections con valor por defecto ([adc72ef](https://github.com/digital-gob-cl/plataforma-cpat/commit/adc72effc2568adbf34d2500bd2b6ab398d18d96))
* **frontend:** reduce la complejidad cognitiva al completar preguntas clonables ([57c49ea](https://github.com/digital-gob-cl/plataforma-cpat/commit/57c49eadcaec92a7a5acc2e210995340ad705f24))
* **frontend:** reduce la complejidad cognitiva de breadcrumbs y estado del período ([55bce14](https://github.com/digital-gob-cl/plataforma-cpat/commit/55bce1422a50e00904f5183470f353ebf4b021c4))
* **frontend:** reduce la complejidad cognitiva de la exportación de reportes ([549ceed](https://github.com/digital-gob-cl/plataforma-cpat/commit/549ceedbe5b028941ab1ed82be5f0aebf0cb3283))
* **frontend:** reduce la complejidad cognitiva del botón y estilo de grupo de preguntas ([4e6be33](https://github.com/digital-gob-cl/plataforma-cpat/commit/4e6be33e03ca0cec62bdb706759d58db50fd0a91))
* **frontend:** resuelve los conflictos de especificidad en lugar de usar !important ([a3c6f48](https://github.com/digital-gob-cl/plataforma-cpat/commit/a3c6f48bc2ea551388a1b3adc62e54eb5105b8b8))
* **frontend:** unifica componentes duplicados de gestión ([cfe1798](https://github.com/digital-gob-cl/plataforma-cpat/commit/cfe1798dca6ba7c769ad013bd8dbb1f87b466c11))
* **frontend:** unifica el formulario de preguntas frecuentes ([e2828f9](https://github.com/digital-gob-cl/plataforma-cpat/commit/e2828f91855b71b109f76cdf535c350834e4db94))
* **frontend:** unifica las funciones de programar y chequear tareas ([c69dc9f](https://github.com/digital-gob-cl/plataforma-cpat/commit/c69dc9fef1376e43c12238b9875bee8487393b3e))
* **frontend:** unifica las páginas de tareas en segundo plano ([0f2d1e2](https://github.com/digital-gob-cl/plataforma-cpat/commit/0f2d1e29ff9b2588a1f7023f4947d948fcd59898))
* **frontend:** usa botones nativos en lugar del rol button ([6841df1](https://github.com/digital-gob-cl/plataforma-cpat/commit/6841df1074a5788bfdbdde36e32cbb30ed1f33ea))
* **frontend:** usa dataset en lugar de setattribute para el tema ([c4e1bb8](https://github.com/digital-gob-cl/plataforma-cpat/commit/c4e1bb8ee084e6128bb06739e0b5b0f4113f678d))
* **frontend:** usa encadenamiento opcional al leer la pregunta frecuente ([8354639](https://github.com/digital-gob-cl/plataforma-cpat/commit/835463922f7591b867d6238aa2ab97ad13ecdbdd))
* **frontend:** usa find e índices numéricos en el adaptador de transacciones ([fde8fb8](https://github.com/digital-gob-cl/plataforma-cpat/commit/fde8fb879b36db2f9e04a1f5737b2e0a61618f30))
* **frontend:** usa for...of en el formateo de filtros de reportes ([2907b6b](https://github.com/digital-gob-cl/plataforma-cpat/commit/2907b6b40b5720cfc02e06850dcfaa5ad9a25f33))
* **frontend:** usa foreach en lugar de map cuando no se usa el resultado ([04d5890](https://github.com/digital-gob-cl/plataforma-cpat/commit/04d5890e5b2964afb473f98bf207511c3916ecc3))
* **frontend:** usa la función numérica de number en la tabla base ([ca790e1](https://github.com/digital-gob-cl/plataforma-cpat/commit/ca790e184c275333f0bf65f5e5158cd64998d664))
* **frontend:** usa las funciones numéricas de number en lugar de las globales ([7c3a24d](https://github.com/digital-gob-cl/plataforma-cpat/commit/7c3a24deaf1841f778ccb9258efc675f3e3f1429))
* **frontend:** usa replaceall con texto literal en lugar de regex globales ([620115f](https://github.com/digital-gob-cl/plataforma-cpat/commit/620115f86d1a23944b2a8a3c8418bb63a0a46f0a))
* **frontend:** usa set para los estados de período abierto ([a72259a](https://github.com/digital-gob-cl/plataforma-cpat/commit/a72259ac87db696a9ba5912457c8f99c31ba3af1))
* **frontend:** usa set para los perfiles del equipo de trabajo ([7c821bf](https://github.com/digital-gob-cl/plataforma-cpat/commit/7c821bf6866c9ea1dec38e7fd043b19236a9e3d3))
* **frontend:** usa some y math.max en el store de registros ([e1d758c](https://github.com/digital-gob-cl/plataforma-cpat/commit/e1d758cac49295c0f53aa0bf66748f23fcd6ae51))
* **frontend:** usa string.raw en la expresión regular de preguntas clonables ([81c7f1a](https://github.com/digital-gob-cl/plataforma-cpat/commit/81c7f1ace2de3ac62b3b77d5ee550726df2cacce))
* renombra api y front a backend y frontend ([8ecdb64](https://github.com/digital-gob-cl/plataforma-cpat/commit/8ecdb64d3cd74baf23273851e72e6915de125d59))
* renombra api y front a backend y frontend ([d0457da](https://github.com/digital-gob-cl/plataforma-cpat/commit/d0457dacb20b1021e83658608be93564638409d0))
* **root:** elimina la carga rnt sin uso en front y back ([fec7c28](https://github.com/digital-gob-cl/plataforma-cpat/commit/fec7c28df58f0018ad711200219a029a2d26c50c))

## Change Log

Change log de todos los cambios relacionados al Front end de CPAT

## version [4.0.15]-[2026-10-19]

### Security

- HTML del servidor saneado antes de pintarlo con `v-html`: encabezados de páginas, ayuda y notificaciones (21 vistas). `safeRichText` (`helpers/richText.js`) pasa a usar `DOMParser` con lista blanca de etiquetas de Quill; la versión anterior con expresiones regulares dejaba pasar `<img/src=x/onerror=...>`.

- Rotación del refresh token: el interceptor de 401 y la renovación cada 13 min guardan el `refresh_token` nuevo que devuelve `/refresh`. Requiere el API 4.0.15 (ver `backend/CHANGELOG.md`): desplegar ambos juntos.

- Logout: antes de ir a ClaveÚnica se llama a `POST /logout` para revocar la sesión en el API (`fetch` con `keepalive`).

- CSP en nginx (`frontend/nginx.conf`): nonce por request para los scripts inline de Nuxt, sin `'unsafe-inline'` en `script-src`. Permite Iconify, URLs prefirmadas de S3, YouTube, Google Fonts y el worker de pdf.js.

## version [4.0.14]-[2026-10-15]

### Change

- Login ClaveÚnica: `/auth/callback` recibe `?code=` y lo canjea en `POST /auth/exchange` por los tokens; ya no lee `token`, `refresh_token` ni `rut` de la URL. `API_OAUTH` debe usar el mismo host que `CLAVE_UNICA_REDIRECT_URI` del API (en el notebook, `localhost`).
  https://github.com/digital-gob-cl/cpat-ms-backend-api/commit/705a557

- Uso del refresh token: el access dura 15 min y se renueva a los 13 min. Inactividad baja a 30 min y se mide contra el reloj real (funciona aunque la pestaña haya estado suspendida).
  https://github.com/digital-gob-cl/cpat-ms-backend-api/commit/78bef19

### Fix

- Logout: la página final ya no redirige a `LOGOUT_WEB` (apuntaba a sí misma y generaba un loop).
  https://github.com/digital-gob-cl/cpat-ms-backend-api/commit/60e33f7

## version [4.0.13]-[2026-09-24]

### Add

- Trazas del navegador con OpenTelemetry hacia `/otlp` (nginx las reenvía a Alloy). En el notebook quedan apagadas.

## version [4.0.13]-[2026-06-10]

### Change

- Migración nuxt de v3.7.0 a v4.6.0
  https://github.com/digital-gob-cl/cpat-ms-backend-api/commit/b959a94fe8283a5b3f79e84884f1ef223396a896

## version [4.0.12]-[2026-06-10]

### Change

- Incidencia en preguntas de sección interoperabilidad
  https://github.com/digital-gob-cl/cpat-front/commit/12661c89c0aba64117a8b2f3af1df3deff71d9cd

## version [4.0.11]-[2026-04-21]

### Add

- Nueva sección de estadisticas
  https://app.asana.com/1/633779818442782/project/1207000543427439/task/1213229067919662

- Nueva pregunta de expediente electrónico en formulario de caracterización
  https://app.asana.com/1/633779818442782/project/1207000543427439/task/1213682817086361

### Change

- Modificaciones en pregunta de notificaciones en formulario decaracterización
  https://app.asana.com/1/633779818442782/project/1207000543427439/task/1213271963466512

- Modificaciones en pregunta de ClaveÚnica en formulario decaracterización
  https://app.asana.com/1/633779818442782/project/1207000543427439/task/1213682817086358

- Modificación de mensajes en flujo de transacciones
  https://app.asana.com/1/633779818442782/project/1207000543427439/task/1213682817086368

## version [4.0.10]-[2025-11-20]

### Change

- Mejoras en pantalla de acceso
  https://github.com/digital-gob-cl/cpat-front/commit/8bed2b7b9bbc522db449e258ce0b829f5b5de21d

- Mejoras en card de envío
  https://github.com/digital-gob-cl/cpat-front/commit/24070f3cd977de4a533b12666da8ade7723ee12e

## version [4.0.9]-[2025-09-24]

### Add

- Se agrega información de cumplimiento de la fase de preparación en home de usuarios
  https://github.com/digital-gob-cl/cpat-front/commit/540c47f33f6062a97c2e7fbf08c873334906c748

- Se agregar opción en select de periodos para periodo de cumplimiento de fase de preparación
  https://github.com/digital-gob-cl/cpat-front/commit/8cd583bf326f7328916e064d9c46b9ce02f66b78

### Change

- Se actualiza limpieza de saltos de linea en los input textarea
  https://github.com/digital-gob-cl/cpat-front/commit/f3093ac4beede28a31e368dd9dabd4e3c3cd3f41

## version [4.0.8]-[2025-06-24]

### Add

- Se agrega nuevo reporte de diagnóstico
  https://github.com/digital-gob-cl/cpat-front/commit/0e9b55760d7962aa24ab54eef7268323ca699abf

- Se agrega mantenedor para reporte de diagnóstico
  https://github.com/digital-gob-cl/cpat-front/commit/45b530352424663a3858275ab6e43abf6676e3eb

### Change

- Cambios para mostrar reporte de brechas solo a instituciones del indicador que hayan cerrado su proceso
  https://github.com/digital-gob-cl/cpat-front/commit/5b22f1a160a0ad52da11c4c6b42aedbfb7df2c44

- Se elimina canal de autoatención de grafico de transacciones
  https://github.com/digital-gob-cl/cpat-front/commit/4d57f4aafaaae02f6b7b7fd69bb651f645cc8974

- Cambios de texto en plataforma referentes al reporte de diagnóstico
  https://github.com/digital-gob-cl/cpat-front/commit/45b530352424663a3858275ab6e43abf6676e3eb

## version [4.0.7]-[2025-04-28]

### Change

- Se agrega validacion para no ver usuarios con rut de otras instituciones
  https://github.com/digital-gob-cl/cpat-front/commit/43725fb36a0e6a5de4bac1995ece122bc364b0a9

- Cambio de instrucción en modal de cálculo de digitalización
  https://github.com/digital-gob-cl/cpat-front/commit/ad986f1c15ad13682e69a9eaf9b485a05d5d3602

- Se agregan indices para nuevos reportes institucionales
  https://github.com/digital-gob-cl/cpat-front/commit/36ee8291803019894214f6dddee7ea7764bc301a

## version [4.0.6]-[2025-03-10]

### Change

- Cambio en componente para preguntas de tipo numericas
  https://github.com/digital-gob-cl/cpat-front/commit/77850b0c4c76579b9333a17dda3e16e4ea1f7bc7

- Corrección de error en eliminación en pregunta de pago y marco normativo
  https://github.com/digital-gob-cl/cpat-front/commit/02f04148dbd21541c5daf54fe28fdb7d2a166dff

- Ajuste de contenido en home
  https://github.com/digital-gob-cl/cpat-front/commit/5d1614cbc139c22cd29a7e144636581d9ff5bdab

- Se comenta pie de pagina en bajada de contenido para perfiles institucionales en el home
  https://github.com/digital-gob-cl/cpat-front/commit/0cdedeb85cb260801858aa571d8589582fc99c55

- Cambios para bajada de texto del home
  https://github.com/digital-gob-cl/cpat-front/commit/a04fe15c6cc20afeba6f5ce38e0839a649f98dd1

- Corrección de error en footer
  https://github.com/digital-gob-cl/cpat-front/commit/e0d22afda2d539db10710f7e046b6f6ee7ad987d

- Corrección en descarga de documentos en sección de recursos informativos
  https://github.com/digital-gob-cl/cpat-front/commit/35cc92062cf12db7bee6eb4356f1abcf29ef13bd

- Fix en deshabilitación de formulario cuando cierra el periodo
  https://github.com/digital-gob-cl/cpat-front/commit/cec3b4ed0bbae598ff9ce098f8d33bda9e32cfd5

- Se habilita boton de creación de PA y refactor Front para envío de notificaciones
  https://github.com/digital-gob-cl/cpat-front/commit/6ab2d790d67bd3b35519dfe059a335159b815a57

- Se agrega tipo de notificación en creación de notificaciones creadas por el admin
  https://github.com/digital-gob-cl/cpat-front/commit/b7bcca80a60ced0486d1d3b8b95d7003180031a6

- Actualización en gráfico de transacciones para mostrar meses dinamicos
  https://github.com/digital-gob-cl/cpat-front/commit/b7a00c85444520a6d55ac1a4ec2ca629ec83d9f4

- Refactor en menú para eliminar modales multiples
  https://github.com/digital-gob-cl/cpat-front/commit/f2f1fdc96252742dc99e2d3b1eed9f9f4bbce5d2

### Add

- Se agrega versión de NODE en despliegue
  https://github.com/digital-gob-cl/cpat-front/commit/64d9c8f6f34bc7a38064b727193e030a86cb6419

## version [4.0.5]-[2024-12-10]

### Change

- Fix en pregunta de Marco Normativo
  https://github.com/digital-gob-cl/cpat-front/commit/ad5093e677de1508f3716bd68d3b37d2d6f12dc9

## version [4.0.4]-[2024-11-27]

### Change

- Cambio de tiempo para el refresh token de CU
  https://github.com/digital-gob-cl/cpat-front/commit/8cb1a7f648cf098e1ee627a6fb58c99338837e47

- Fix en pregunta clonable de pago
  https://github.com/digital-gob-cl/cpat-front/commit/af24f87b110267f69ed7deeeb9771b9ca39670d8

- Fix en conteo de equipo de CTD
  https://github.com/digital-gob-cl/cpat-front/commit/e74e36e7c7f921a269d49b5a7e46a1a398b589da

- Fix en pregunta clonable de marco normativo
  https://github.com/digital-gob-cl/cpat-front/commit/3410a5ed48e09dca472e6ca759a0f57132300d5f

- Refactor en función para contar equipo de trabajo del CTD
  https://github.com/digital-gob-cl/cpat-front/commit/f396838d78568af060c07ac1241d5803e950bc18

- Nueva sección de recursos informativos
  https://github.com/digital-gob-cl/cpat-front/commit/2ba25d06ccd2327af14571d4bdb090fe1390fc94

## version [4.0.3]-[2024-09-03]

### Change

- Fix en menú de usuarios
  https://github.com/digital-gob-cl/cpat-front/commit/2615062b5707147a58aa42d158dab00e7dd25d91

- Fix en pregunta de autenticación
  https://github.com/digital-gob-cl/cpat-front/commit/364090c1bd88c065bc4267ead0049631e750ad74

- Correcciones de texto en módulo de transacciones
  https://github.com/digital-gob-cl/cpat-front/commit/3965f3f57baf859639f338e6b4ed5dc512681b6e

- Se agrega formato de fecha y hora en mantenedor de procesos
  https://github.com/digital-gob-cl/cpat-front/commit/8943faf26d1f7d79aeaa10f982b7f27ea510297c

- Se agrega mantenedor de preguntas frecuentes
  https://github.com/digital-gob-cl/cpat-front/commit/d8983a713d88f98021a14cbe6c0d756fce6770ef

- Optimización en modulo de transacciones para ocultar filtro de instituciones
  https://github.com/digital-gob-cl/cpat-front/commit/5e3f99b6a36dfc5e7face4305025cf6c9c93b1d0

-Se agrega reporte de indicador a modulo de reportes
https://github.com/digital-gob-cl/cpat-front/commit/ab7f365da9434105dcf3ad3fcc66938cf34f13c0

- Optimización para mostrar mensajes de error provenientes desde el backend en formulario de caracterización
  https://github.com/digital-gob-cl/cpat-front/commit/4db076b43223b93c47ae96df3abda84d428fe1f0

- Se agrega ordenamiento en tabla de procedimientos administrativos
  https://github.com/digital-gob-cl/cpat-front/commit/51b4a722dd6d33793475a5e90dd33036530dbfa7

- Se agrega el campo nombre del registro en el objecto que se envía en la llamada
  https://github.com/digital-gob-cl/cpat-front/commit/8d7fd94cf6b4351df95d288cf0a8f1508b081804

- Se agrega validación en boton de crear pa para evitar duplicados
  https://github.com/digital-gob-cl/cpat-front/commit/a4cafc9cbfef88c83eb8b7b81f526ce16145a611

- Se corrige la carga de recursos informativos
  https://github.com/digital-gob-cl/cpat-front/commit/2fdec1bb49b4970e1951884115caec6b7e23de28

- Se corrige la descarga de recursos informativos
  https://github.com/digital-gob-cl/cpat-front/commit/b0af0fc54c512cbea420b48ba1c172cd5328683e

- Se instala Maze Snippet
  https://github.com/digital-gob-cl/cpat-front/commit/93512fc5fff059630ce4e5ca036e042549b6713e

## version [4.0.2]-[2024-05-29]

### Change

- Agregar información adicional para el calculo de las estadisticas
  https://github.com/digital-gob-cl/cpat-front/commit/f35a2a17fbeef7a5d45d5e56b641b2794ac722e0

- Modificar palabra en módulo del menú principal de la aplicación
  https://github.com/digital-gob-cl/cpat-front/commit/a0694acaf5d22c86a4689b0a9abeb6d0d3f44b92

- Cambio en paginación de Procedimientos
  https://github.com/digital-gob-cl/cpat-front/commit/1ad9730d2614d77ef77941e0db642dfe12580fe4

- Cambio de color de exito para procedimientos completados
  https://github.com/digital-gob-cl/cpat-front/commit/d4a6950237b6cd652acdec754c6dee5adfe16194

- Agregar distintivo a PA con estándar Ley TD
  https://github.com/digital-gob-cl/cpat-front/commit/07887923cbd15257cda885551119d8e57084bd00

- Modificaciones al componente de checkbox para nuevas reglas de autenticación digital
  https://github.com/digital-gob-cl/cpat-front/commit/2d825c473031734b4e45c45c96c776d87fd412e6

- Ocultar reporte de transacciones
  https://github.com/digital-gob-cl/cpat-front/commit/4c3c07d961e7c55979eb7521076b176c77f59552

- Cambiar texto en estado de avance cuando la autoridad o ctd cierra un periodo, pero este aún sigue vigente
  https://github.com/digital-gob-cl/cpat-front/commit/2f24542d06b328f0b88f1b88d02c4dd1ac7be4a9

- Correcciones en estadisticas del home
  https://github.com/digital-gob-cl/cpat-front/commit/096fbbcdd93775273ccc4969ca180cd8c17e3194

- Cambiar icono de CPAT
  https://github.com/digital-gob-cl/cpat-front/commit/f8b87d5d885473fd426803424fcf772913239f4a
