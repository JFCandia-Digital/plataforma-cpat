// Prueba de carga corta de la API pública, para cert después del despliegue (no se corre en local ni en el CI).
//
//   k6 run -e BASE_URL=https://<host-de-cert> -e ANIO=2025 carga/k6_registros_transacciones.js
//
// Dos etapas seguidas: 10 consumidores por 5 minutos y luego 50 por 5 minutos. Mezcla: 70 % registros (primera
// página y páginas en cualquier posición, con cursores juntados en `setup`) y 30 % transacciones (nivel central,
// municipios e instituciones).
//
// Criterios (thresholds): registros p95 < 300 ms; transacciones p95 < 1 s; errores (5xx o `request_timeout`) < 1 %,
// sin contar los 429. Además, mirar en Grafana el p95 del backend y la CPU y las conexiones de RDS: si se salen
// ±20 % de su línea base, detener la prueba (Ctrl+C).
//
// Los 429 son esperables: todos los consumidores salen de la misma IP y comparten su límite.

import http from "k6/http";
import { check } from "k6";
import { Rate } from "k6/metrics";

const BASE_URL = (__ENV.BASE_URL || "http://localhost:8001").replace(/\/$/, "");
const ANIO = __ENV.ANIO || "2025";
// Códigos de institución para las transacciones por institución, separados por coma.
const INSTITUCIONES = (__ENV.INSTITUCIONES || "PE-MUN-00230").split(",");
const LIMIT = 100;
const MAX_CURSORES = Number(__ENV.MAX_CURSORES || 200);

const HEADERS = { "X-Client-Id": "carga-k6" };
const errores = new Rate("errores");

export const options = {
  setupTimeout: "10m",
  scenarios: {
    c10: { executor: "constant-vus", vus: 10, duration: "5m" },
    c50: { executor: "constant-vus", vus: 50, duration: "5m", startTime: "5m" },
  },
  thresholds: {
    "http_req_duration{endpoint:registros}": ["p(95)<300"],
    "http_req_duration{endpoint:transacciones}": ["p(95)<1000"],
    errores: [{ threshold: "rate<0.01", abortOnFail: true, delayAbortEval: "1m" }],
  },
};

function url(ruta, params) {
  const query = Object.entries(params)
    .map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(v)}`)
    .join("&");
  const sufijo = query ? `?${query}` : "";
  return `${BASE_URL}${ruta}${sufijo}`;
}

function pedir(ruta, params, endpoint) {
  const respuesta = http.get(url(ruta, params), { headers: HEADERS, tags: { endpoint } });
  // `request_timeout` es un 503, así que queda dentro de los 5xx. Los 429 no cuentan, ni a favor ni en contra.
  if (respuesta.status !== 429) {
    errores.add(respuesta.status >= 500);
  }
  check(respuesta, { "200 o 429": (r) => r.status === 200 || r.status === 429 });
  return respuesta;
}

// Recorre /registros con cursor y guarda los cursores repartidos a lo largo del listado.
export function setup() {
  const cursores = [];
  let cursor = null;
  do {
    const params = cursor ? { limit: LIMIT, cursor } : { limit: LIMIT };
    const respuesta = http.get(url("/cpat/v1/registros", params), { headers: HEADERS, tags: { endpoint: "setup" } });
    if (respuesta.status !== 200) {
      throw new Error(`setup: /registros respondió ${respuesta.status}`);
    }
    cursor = respuesta.json().meta.next_cursor;
    if (cursor) cursores.push(cursor);
  } while (cursor);

  const paso = Math.max(1, Math.floor(cursores.length / MAX_CURSORES));
  return { cursores: cursores.filter((_, i) => i % paso === 0) };
}

function azar(lista) {
  return lista[Math.floor(Math.random() * lista.length)];
}

export default function iteracion(datos) {
  if (Math.random() < 0.7) {
    // Registros: la mitad primera página, la mitad una página cualquiera.
    const params = Math.random() < 0.5 || datos.cursores.length === 0 ? { limit: LIMIT } : { limit: LIMIT, cursor: azar(datos.cursores) };
    pedir("/cpat/v1/registros", params, "registros");
    return;
  }
  const consultas = [
    { anio: ANIO, tipo_institucion: "Nivel central" },
    { anio: ANIO, tipo_institucion: "Municipalidad" },
    { anio: ANIO, codigo_institucion: azar(INSTITUCIONES) },
  ];
  pedir("/cpat/v1/transacciones", azar(consultas), "transacciones");
}
