import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";

interface QaConfig {
  platform?: string;
  environment?: string;
  requiredEnvVars?: string[];
  services?: Array<{ name?: string; baseUrl?: string }>;
}

const ALLOWED_ENV = new Set(["local", "dev", "devel", "staging", "cert"]);
const NON_PROD_HOST = /(^localhost$)|(^127\.0\.0\.1$)|(staging)|(\bcert\b)|(\bdev\b)/i;

function fail(message: string): never {
  console.error(`[FAIL] ${message}`);
  process.exit(2);
}

function ok(message: string): void {
  console.log(`[OK] ${message}`);
}

function main(): void {
  const configArg = process.argv[2] ?? "qa.config.json";
  const root = process.cwd();
  const configPath = resolve(root, configArg);

  console.log(`Preflight QA (${configArg})...`);

  if (!existsSync(configPath)) {
    fail(`no existe ${configArg}`);
  }
  ok(`config encontrado: ${configArg}`);

  let config: QaConfig;
  try {
    config = JSON.parse(readFileSync(configPath, "utf-8")) as QaConfig;
  } catch {
    fail(`${configArg} no contiene JSON válido`);
  }

  const environment = (config.environment ?? "").toLowerCase();
  if (!ALLOWED_ENV.has(environment)) {
    fail(`ambiente bloqueado: "${config.environment ?? ""}"`);
  }
  ok(`ambiente permitido: ${environment}`);

  if (!Array.isArray(config.services) || config.services.length === 0) {
    fail("el config no declara servicios");
  }

  for (const service of config.services) {
    if (!service.baseUrl) {
      fail(`servicio ${service.name ?? "sin nombre"} no declara baseUrl`);
    }
    const host = new URL(service.baseUrl).hostname;
    if (!NON_PROD_HOST.test(host)) {
      fail(`host bloqueado: ${host}`);
    }
    ok(`host permitido: ${service.name ?? host} -> ${host}`);
  }

  const qaPkg = resolve(root, "qa", "package.json");
  const qaModules = resolve(root, "qa", "node_modules");
  if (!existsSync(qaPkg)) {
    fail("falta qa/package.json");
  }
  ok("qa/package.json presente");
  if (!existsSync(qaModules)) {
    fail("faltan dependencias: ejecuta npm --prefix qa ci");
  }
  ok("qa/node_modules presente");

  for (const name of config.requiredEnvVars ?? []) {
    if (!process.env[name]) {
      fail(`falta la variable de entorno ${name} (no se muestra su valor)`);
    }
    ok(`variable ${name} definida`);
  }

  if (environment === "local") {
    if (!process.env.QA_TEST_RUT) {
      fail("falta QA_TEST_RUT en el entorno (no se muestra su valor)");
    }
    ok("QA_TEST_RUT definido");
  }

  console.log("\nPreflight correcto. Continúa con healthcheck.");
}

main();
