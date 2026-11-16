import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { getPeriodsStatusService } from '~/services/periods/getPeriodsStatus.service'
import { getPeriodStateAdapter } from '~/adapters/periods/getPeriodState.adapter'
import { getTeamService } from '~/services/team/getTeam.service'
import { getTeamAdapter } from '~/adapters/team/getTeam.adapter'
import { useSessionStore } from '~/stores/session.store'
import { useAlertsStore } from '~/stores/alerts.store'
import { showApiErrors } from '~/utils/apiErrorMessages'

// Perfiles del equipo de trabajo que cuentan para teamCount.
const TEAM_PROFILE_IDS = new Set([3, 4, 8])
// Perfil 1 admin y 6 invitado general no arman equipo de trabajo.
const NO_TEAM_PROFILE_IDS = new Set([1, 6])

/**
 * Carga en la sesión el estado del período de la institución y el equipo de trabajo.
 *
 * @param {Object} options
 * @param {boolean} [options.alertOnTeamError] muestra alerta si falla la carga del equipo.
 */
export const usePeriodStatus = ({ alertOnTeamError = false } = {}) => {
    const sessionStore = useSessionStore()
    const alertsStore = useAlertsStore()

    const [loadingTeam, callToFetchTeam] = useFetchAndLoad()
    const loadTeamCount = () => {
        const fetch = async () => await callToFetchTeam(getTeamService(sessionStore.profile.oae_id, sessionStore.user.rut))
        const success = (data) => {
            const team = getTeamAdapter(data.Items)
            const count = team.filter((obj) => TEAM_PROFILE_IDS.has(obj.perfil_id)).length
            sessionStore.setPeriodActive({ ...sessionStore.period, teamCount: count })
            sessionStore.setTeamOae({ ...sessionStore.team, teamOae: team })
        }
        const failed = (err) => {
            if (alertOnTeamError) showApiErrors(alertsStore, err, 'No se han podido obtener registros de equipos de trabajo')
            throw new Error('ERROR: No se han podido obtener registros de equipos de trabajo:: ' + err)
        }
        useAsync(fetch, success, failed, () => {})
    }

    const [loadingPeriod, callToFetchPeriod] = useFetchAndLoad()
    /**
     * @param {Object} options
     * @param {boolean} [options.withTeam] después del período carga el equipo (si el perfil arma equipo).
     */
    const loadPeriodStatus = ({ withTeam = false } = {}) => {
        const fetch = async () =>
            await callToFetchPeriod(getPeriodsStatusService(sessionStore.profile.oae_id, sessionStore.user.rut))
        const success = (res) => {
            if (!res) return
            const period = getPeriodStateAdapter(res)
            sessionStore.setPeriodActive({
                ...sessionStore.period,
                ...period,
                ...(period?.habilitado ? {} : { habilitado: false, periodo_abierto: false }),
            })
            if (withTeam && !NO_TEAM_PROFILE_IDS.has(Number(sessionStore.profile?.profile?.profile_id))) {
                loadTeamCount()
            }
        }
        const failed = (err) => {
            throw new Error('ERROR: No se han podido obtener datos del periodo:: ' + err)
        }
        useAsync(fetch, success, failed, () => {})
    }

    return { loadPeriodStatus, loadTeamCount, loadingPeriod, loadingTeam }
}
