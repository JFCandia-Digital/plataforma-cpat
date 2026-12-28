import { readFileSync, existsSync } from "node:fs";
import { resolve } from "node:path";

interface ServiceConfig {
  name: string;
  baseUrl: string;
  healthPath: string;
  expectedStatus?: number;
}

interface QaConfig {
  platform: string;
  environment: string;
  requiredEnvVars?: string[];
  services: ServiceConfig[];
}

const ALLOWED_ENV = new Set(["local", "dev", "devel", "staging", "cert"]);
const NON_PROD_HOST = /(^localhost$)|(^127\.0\.0\.1$)|(staging)|(\bcert\b)|(\bdev\b)/i;
const TIMEOUT_MS = 10_000;

function assertSafeTarget(config: QaConfig): void {
  const environment = (config.environment ?? "").toLowerCase();
  if (!ALLOWED_ENV.has(environment)) {
    throw new Error(`Ambiente bloqueado: "${config.environment}". Solo local/dev/staging/cert.`);
  }

  for (const service of config.services ?? []) {
    const host = new URL(service.baseUrl).hostname;
    if (!NON_PROD_HOST.test(host)) {
      throw new Error(`Host bloqueado: ${host} no es un ambiente no productivo.`);
    }
  }
}

async function checkService(service: ServiceConfig): Promise<boolean> {
  const url = `${service.baseUrl.replace(/\/+$/, "")}${service.healthPath}`;
  const expected = service.expectedStatus ?? 200;

  try {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), TIMEOUT_MS);
    const response = await fetch(url, { method: "GET", signal: controller.signal });
    clearTimeout(timeout);

    if (response.status === expected) {
      console.log(`[OK] ${service.name} -> ${url} (HTTP ${response.status})`);
      return true;
    }

    console.error(
      `[FAIL] ${service.name} -> ${url} (HTTP ${response.status}, esperado ${expected})`
    );
    return false;
  } catch (error) {
    const message = error instanceof Error ? error.message : String(error);
    console.error(`[FAIL] ${service.name} -> ${url} (${message})`);
    return false;
  }
}

async function main(): Promise<void> {
  const configArg = process.argv[2] ?? "qa.config.json";
  const configPath = resolve(process.cwd(), configArg);

  if (!existsSync(configPath)) {
    console.error(`No se encontró el archivo de configuración: ${configPath}`);
    process.exit(2);
  }

  let config: QaConfig;
  try {
    config = JSON.parse(readFileSync(configPath, "utf-8")) as QaConfig;
  } catch {
    console.error(`Config inválido: ${configPath} no contiene JSON válido.`);
    process.exit(2);
  }

  try {
    assertSafeTarget(config);
  } catch (error) {
    const message = error instanceof Error ? error.message : String(error);
    console.error(`[FAIL] ${message}`);
    process.exit(2);
  }

  console.log(
    `Ejecutando healthcheck para "${config.platform}" (${config.environment})...`
  );

  for (const name of config.requiredEnvVars ?? []) {
    if (!process.env[name]) {
      console.error(`[FAIL] falta la variable de entorno ${name} (no se muestra su valor)`);
      process.exit(2);
    }
    console.log(`[OK] variable ${name} definida`);
  }

  if (!Array.isArray(config.services) || config.services.length === 0) {
    console.error("No hay servicios declarados en el config QA.");
    process.exit(2);
  }

  const results = await Promise.all(config.services.map(checkService));
  const allHealthy = results.every(Boolean);

  if (!allHealthy) {
    console.error(
      "\nUno o más servicios no están disponibles. No ejecutes Playwright hasta recuperar el ambiente."
    );
    process.exit(1);
  }

  console.log("\nTodos los servicios respondieron correctamente.");
}

main();
