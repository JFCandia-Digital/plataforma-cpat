import { readFileSync } from 'node:fs'
import { isAbsolute, resolve } from 'node:path'

interface QaService {
    name: string
    baseUrl: string
    healthPath: string
    expectedStatus: number
}

interface QaConfig {
    platform: string
    environment: string
    requiredEnvVars?: string[]
    services: QaService[]
}

const repoRoot = resolve(__dirname, '..', '..', '..')
const configName = process.env.QA_CONFIG ?? 'qa.config.json'
const configPath = isAbsolute(configName) ? configName : resolve(repoRoot, configName)
const config: QaConfig = JSON.parse(readFileSync(configPath, 'utf8'))

function serviceUrl(name: string): string {
    const svc = config.services.find((s) => s.name === name)
    if (!svc) throw new Error(`${configName} no declara el servicio "${name}"`)
    return svc.baseUrl
}

/** Hosts permitidos: nunca producción. Ajusta la lista si se agrega un ambiente no productivo. */
const NON_PROD_HOST = /(^localhost$)|(^127\.0\.0\.1$)|(staging)|(\bcert\b)|(\bdev\b)/i

function assertNonProd(url: string): string {
    const host = new URL(url).hostname
    if (!NON_PROD_HOST.test(host)) {
        throw new Error(`QA bloqueado: ${host} no parece un ambiente no productivo (local/staging/cert).`)
    }
    return url
}

export const FRONTEND_URL = assertNonProd(process.env.QA_FRONTEND_URL ?? serviceUrl('frontend-web'))
export const PUBLIC_API_URL = assertNonProd(process.env.QA_PUBLIC_API_URL ?? serviceUrl('public-api'))
export const BACKEND_URL = assertNonProd(process.env.QA_BACKEND_URL ?? serviceUrl('backend-api'))
export const ENVIRONMENT = config.environment
export const IS_LOCAL = ENVIRONMENT === 'local'
export const QA_CONFIG_PATH = configPath
