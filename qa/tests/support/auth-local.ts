import { mkdirSync, writeFileSync } from 'node:fs'
import { resolve } from 'node:path'
import type { APIRequestContext } from '@playwright/test'
import { BACKEND_URL, IS_LOCAL } from './env'

export interface LocalSession {
    logged: true
    refresh: false
    route: string
    user: {
        rut: string
        dv: null
        name: string | null
        last_name: string | null
        sur_last_name: null
        short_name: string | null
        email: string | null
    }
    token: string
    refresh_token: null
    theme: 'lightTheme'
    size: 0
    profile: {
        oae_id: number
        oae: string
        profile: {
            profile_id: number
            name: string
            label: string
            policies: string[]
            is_first_login: boolean
        }
    }
    profiles: unknown[]
}

interface UserRole {
    oae_id: number
    oae: string
    primer_ingreso?: boolean
    perfiles: Array<{
        perfil_id: number
        nombre: string
        perfil_etiqueta: string
        politicas: string[] | Record<string, unknown>
    }>
}

interface UserInfo {
    rut: string | number
    nombres?: string
    apellidos?: string
    correo?: string
    roles: UserRole[]
}

const AUTH_DIR = resolve(__dirname, '..', '..', '.auth')
export const LOCAL_SESSION_PATH = resolve(AUTH_DIR, 'local-session.json')

function digitsOnly(value: string): string {
    return value.replace(/\D/g, '')
}

/** Cuerpo del RUT, sin puntos ni dígito verificador. `cpat.usuarios.rut` guarda solo el cuerpo. */
function cuerpoRut(value: string): string {
    const raw = value.trim()
    if (!raw) return ''
    const hyphen = raw.lastIndexOf('-')
    if (hyphen >= 0) return digitsOnly(raw.slice(0, hyphen))
    const digits = digitsOnly(raw)
    // 9 dígitos seguidos: cuerpo de 8 + DV numérico.
    if (digits.length === 9) return digits.slice(0, -1)
    return digits
}

function policiesOf(raw: string[] | Record<string, unknown>): string[] {
    if (Array.isArray(raw)) return raw.map(String)
    return Object.keys(raw)
}

function pickRole(user: UserInfo): { role: UserRole; profile: UserRole['perfiles'][number] } {
    for (const role of user.roles ?? []) {
        const withView = role.perfiles.find((p) => policiesOf(p.politicas).includes('view_records'))
        if (withView) return { role, profile: withView }
    }
    const role = user.roles?.[0]
    const profile = role?.perfiles?.[0]
    if (!role || !profile) {
        throw new Error('El usuario de prueba no tiene institución/perfil para armar la sesión local.')
    }
    return { role, profile }
}

export function readLocalTestRut(): string {
    const rut = cuerpoRut(process.env.QA_TEST_RUT ?? '')
    if (!rut) {
        throw new Error('Define QA_TEST_RUT en el entorno (RUT de prueba local). No uses datos de producción.')
    }
    return rut
}

export async function loginLocal(request: APIRequestContext): Promise<LocalSession> {
    if (!IS_LOCAL) {
        throw new Error('loginLocal solo está permitido con environment=local.')
    }

    const rut = readLocalTestRut()
    const login = await request.post(`${BACKEND_URL}/auth/local`, { data: { rut } })
    if (!login.ok()) {
        throw new Error(
            login.status() === 404
                ? 'POST /auth/local respondió HTTP 404. Usa el cuerpo de 8 dígitos de cpat.usuarios.rut, sin dígito verificador. No uses datos de producción.'
                : `POST /auth/local respondió HTTP ${login.status()} (sin detalle sensible).`,
        )
    }

    const payload = (await login.json()) as { token?: string; rut?: string }
    if (!payload.token) {
        throw new Error('POST /auth/local no devolvió token.')
    }

    const infoRes = await request.get(`${BACKEND_URL}/usuarios/${payload.rut ?? rut}`, {
        headers: {
            Authorization: `Bearer ${payload.token}`,
            rut: String(payload.rut ?? rut),
        },
    })
    if (!infoRes.ok()) {
        throw new Error(`GET /usuarios/<rut> respondió HTTP ${infoRes.status()} (sin detalle sensible).`)
    }

    const user = (await infoRes.json()) as UserInfo
    const { role, profile } = pickRole(user)
    const nombres = user.nombres ?? ''
    const apellidos = user.apellidos ?? ''

    return {
        logged: true,
        refresh: false,
        route: '/home',
        user: {
            rut: String(user.rut ?? payload.rut ?? rut),
            dv: null,
            name: nombres || null,
            last_name: apellidos || null,
            sur_last_name: null,
            short_name: `${nombres.substring(0, 1)}${apellidos.substring(0, 1)}`.toUpperCase() || null,
            email: user.correo ?? null,
        },
        token: payload.token,
        refresh_token: null,
        theme: 'lightTheme',
        size: 0,
        profile: {
            oae_id: role.oae_id,
            oae: role.oae,
            profile: {
                profile_id: profile.perfil_id,
                name: profile.nombre,
                label: profile.perfil_etiqueta,
                policies: policiesOf(profile.politicas),
                is_first_login: Boolean(role.primer_ingreso),
            },
        },
        profiles: user.roles,
    }
}

export function saveLocalSession(session: LocalSession): void {
    mkdirSync(AUTH_DIR, { recursive: true })
    writeFileSync(LOCAL_SESSION_PATH, JSON.stringify(session), { encoding: 'utf8' })
}
