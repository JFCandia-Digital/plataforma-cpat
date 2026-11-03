# Changelog

## [4.1.0-rc.1](https://github.com/digital-gob-cl/cpat-ms-backend-api/compare/v4.0.15...v4.1.0-rc.1) (2026-11-03)


### Nuevas Funcionalidades

* agrega el esquema que cert ya tenia ([a77fffd](https://github.com/digital-gob-cl/cpat-ms-backend-api/commit/a77fffd109b829854720822b4ca3d474bbdc760f))
* despliega pre-staging con helm-deploy v3. ([619a8d2](https://github.com/digital-gob-cl/cpat-ms-backend-api/commit/619a8d2ee838733c9716ccdabb2e153f7b459e5b))


### Correcciones de Errores

* arranca el worker rq sin client list ([518be30](https://github.com/digital-gob-cl/cpat-ms-backend-api/commit/518be3020cd7155c359d0ce5dc943c328a1758ff))
* arranca el worker rq sin client list ([aeb8d6f](https://github.com/digital-gob-cl/cpat-ms-backend-api/commit/aeb8d6f4fc44f20f0e0646b5edf02c431612c44f))
* conecta valkey con tls y usuario ([5b2fcaa](https://github.com/digital-gob-cl/cpat-ms-backend-api/commit/5b2fcaa7d31fa344b2c9d0607b452b64ba8bb32d))
* corre el api con el uid 10001 ([b46acb6](https://github.com/digital-gob-cl/cpat-ms-backend-api/commit/b46acb64f2aa972a89cb7beee8064c2ca78911df))
* corre nginx con el uid 101 ([7b0724e](https://github.com/digital-gob-cl/cpat-ms-backend-api/commit/7b0724e85712d483823fe0cd4314a5b714a4944c))
* el seed avanza la secuencia con el tipo de setval ([c8997ac](https://github.com/digital-gob-cl/cpat-ms-backend-api/commit/c8997acce4c69b1bd0864a7187ae2ac75677f08e))
* incluye las migraciones en la imagen del api ([19d4b41](https://github.com/digital-gob-cl/cpat-ms-backend-api/commit/19d4b41a756ff5761ad23d7694f322371197f8e8))
* la readiness consulta la base y valkey ([cb8b909](https://github.com/digital-gob-cl/cpat-ms-backend-api/commit/cb8b9096667c0e3e5bad32134df8c6160e1ab83c))
* la sonda del worker espera el blpop de rq ([c00ba6f](https://github.com/digital-gob-cl/cpat-ms-backend-api/commit/c00ba6f02eebb7494a51f002a059693d622fe48e))
* la sonda del worker espera el blpop de rq ([aba5c82](https://github.com/digital-gob-cl/cpat-ms-backend-api/commit/aba5c823e2a1be679a215f80eac4d5b397553802))
* migra solo al arrancar el api ([00ed47f](https://github.com/digital-gob-cl/cpat-ms-backend-api/commit/00ed47f0f88e0b9957d68bc8061c9b2c0ddf1d6b))
* permite upgrade head en una base vacia ([4c44ca2](https://github.com/digital-gob-cl/cpat-ms-backend-api/commit/4c44ca2cb4f31b787f4bf98f349b8c430ccd62fd))
* quita el fallback dev, el log de la clave y el proxy a alloy ([f12b89e](https://github.com/digital-gob-cl/cpat-ms-backend-api/commit/f12b89e4306b119e9f1eddf61d2a3e1a5efe3c42))
* reconoce production como produccion ([35d03d9](https://github.com/digital-gob-cl/cpat-ms-backend-api/commit/35d03d98d3321f10749ceb28dfc0b2b7a9d82c29))


### Documentación

* anota la deuda de pre-staging frente al lineamiento ([553f9e2](https://github.com/digital-gob-cl/cpat-ms-backend-api/commit/553f9e2a2e658fc9493613607d826a01882b8d0c))
* registra la excepcion de pre-staging ([d5c4ece](https://github.com/digital-gob-cl/cpat-ms-backend-api/commit/d5c4ece452e0af71a31c82a96ca2afb8806b9160))
