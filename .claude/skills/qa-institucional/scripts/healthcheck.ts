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

async function checkService(service: ServiceConfig): Promise<boolean> {
  const url = `${service.baseUrl.replace(/\/+$/, "")}${service.healthPath}`;
  const expected = service.expectedStatus ?? 200;

  try {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 5000);
    const response = await fetch(url, { signal: controller.signal });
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

  const raw = readFileSync(configPath, "utf-8");
  const config = JSON.parse(raw) as QaConfig;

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
    console.error("No hay servicios declarados en qa.config.json.");
    process.exit(2);
  }

  const results = await Promise.all(config.services.map(checkService));
  const allHealthy = results.every(Boolean);

  if (!allHealthy) {
    console.error(
      "\nUno o más servicios no están disponibles. Levanta el ambiente local antes de ejecutar Playwright."
    );
    process.exit(1);
  }

  console.log("\nTodos los servicios respondieron correctamente.");
}

main();
