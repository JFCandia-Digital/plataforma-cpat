// Prueba de carga corta de la API pública, para cert después del despliegue (no se corre en local ni en el CI).
//
//   k6 run -e BASE_URL=https://<host-de-cert> -e ANIO=2025 carga/k6_registros_transacciones.js
//
// Dos etapas seguidas: 10 consumidores por 5 minutos y luego 50 por 5 minutos. Mezcla: 70 % registros de las
// instituciones de INSTITUCIONES (primera página y páginas en cualquier posición, con cursores juntados en `setup`)
// y 30 % transacciones (nivel central, municipios e instituciones).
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
// Códigos de institución para los registros y las transacciones por institución, separados por coma.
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

// No hay listado de todos los registros: se piden por institución.
function registrosDe(codigo) {
  return `/cpat/v1/instituciones/codigo/${encodeURIComponent(codigo)}/registros`;
}

// Recorre con cursor los registros de cada institución y guarda los cursores repartidos a lo largo de cada listado.
// Un cursor solo sirve en la ruta de la institución con que se generó: se guarda junto a su código.
export function setup() {
  const cursores = [];
  for (const codigo of INSTITUCIONES) {
    let cursor = null;
    do {
      const params = cursor ? { limit: LIMIT, cursor } : { limit: LIMIT };
      const respuesta = http.get(url(registrosDe(codigo), params), { headers: HEADERS, tags: { endpoint: "setup" } });
      if (respuesta.status !== 200) {
        throw new Error(`setup: los registros de ${codigo} respondieron ${respuesta.status}`);
      }
      cursor = respuesta.json().meta.next_cursor;
      if (cursor) cursores.push({ codigo, cursor });
    } while (cursor);
  }

  const paso = Math.max(1, Math.floor(cursores.length / MAX_CURSORES));
  return { cursores: cursores.filter((_, i) => i % paso === 0) };
}

function azar(lista) {
  return lista[Math.floor(Math.random() * lista.length)];
}

export default function iteracion(datos) {
  if (Math.random() < 0.7) {
    // Registros de una institución: la mitad primera página, la mitad una página cualquiera.
    if (Math.random() < 0.5 || datos.cursores.length === 0) {
      pedir(registrosDe(azar(INSTITUCIONES)), { limit: LIMIT }, "registros");
    } else {
      const { codigo, cursor } = azar(datos.cursores);
      pedir(registrosDe(codigo), { limit: LIMIT, cursor }, "registros");
    }
    return;
  }
  const consultas = [
    { anio: ANIO, tipo_institucion: "Nivel central" },
    { anio: ANIO, tipo_institucion: "Municipalidad" },
    { anio: ANIO, codigo_institucion: azar(INSTITUCIONES) },
  ];
  pedir("/cpat/v1/transacciones", azar(consultas), "transacciones");
}
