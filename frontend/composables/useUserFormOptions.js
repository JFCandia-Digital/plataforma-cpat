import { ref } from 'vue'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { getProfilesService } from '~/services/users/getProfiles.service'
import { getInstitutionsService } from '~/services/users/getInstitutions.service'
import { getProfilesAdapter } from '~/adapters/users/getProfiles.adapter'
import { useAlertsStore } from '~/stores/alerts.store'
import { showApiErrors } from '~/utils/apiErrorMessages'

/**
 * Opciones de los selects de perfil e institución en los formularios de crear/editar usuario.
 *
 * @param {Object} options
 * @param {number[]} [options.allowedProfileIds] si viene, solo se listan esos perfiles.
 * @param {Function} [options.onOaesLoaded] se llama después de cargar las instituciones.
 */
export const useUserFormOptions = ({ allowedProfileIds = null, onOaesLoaded = null } = {}) => {
    const alertsStore = useAlertsStore()
    const profile_list = ref([])
    const oaes_list = ref([])

    const [loadingGetProfile, callToFetchGetProfile] = useFetchAndLoad()
    const getProfiles = () => {
        const fetch = async () => await callToFetchGetProfile(getProfilesService())
        const success = (res) => {
            const profiles = getProfilesAdapter(res.Items).map((obj) => ({ title: obj.label, value: obj.profile_id }))
            profile_list.value = allowedProfileIds
                ? profiles.filter((obj) => allowedProfileIds.includes(Number(obj.value)))
                : profiles
        }
        const failed = (err) => {
            showApiErrors(alertsStore, err, 'No se han podido obtener perfiles')
            throw new Error('ERROR: No se han podido obtener perfiles:: ' + err)
        }
        useAsync(fetch, success, failed, () => {})
    }

    const [loadingGetOaes, callToFetchGetOaes] = useFetchAndLoad()
    const getOaes = () => {
        const fetch = async () => await callToFetchGetOaes(getInstitutionsService())
        const success = (res) => {
            oaes_list.value = res.Items.map((obj) => ({ title: obj.descripcion, value: obj.id }))
            onOaesLoaded?.()
        }
        const failed = (err) => {
            showApiErrors(alertsStore, err, 'No se han podido obtener las instituciones')
            throw new Error('ERROR: No se han podido obtener las instituciones:: ' + err)
        }
        useAsync(fetch, success, failed, () => {})
    }

    return { profile_list, oaes_list, loadingGetProfile, loadingGetOaes, getProfiles, getOaes }
}
