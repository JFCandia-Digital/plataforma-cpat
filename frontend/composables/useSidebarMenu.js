import { onMounted, ref } from 'vue'
import { useRouter } from 'nuxt/app'
import { logoutRedirectService } from '~/services/auth/logoutRedirect.service'
import { useSessionStore } from '~~/stores/session.store'
import { useRecordStore } from '~/stores/record.store'

/**
 * Navegación del sidebar (desktop y tablet): submenú de gestión, logout y aviso
 * cuando se sale de un registro con respuestas sin guardar.
 */
export const useSidebarMenu = () => {
    const sessionStore = useSessionStore()
    const recordStore = useRecordStore()
    const router = useRouter()

    const showSubmenu = ref(false)
    const refresh = ref(0)
    const showModalConfirm = ref(false)
    const pendingPath = ref('')

    onMounted(() => {
        if (sessionStore.route.includes('management')) showSubmenu.value = true
        setTimeout(() => {
            refresh.value++
        }, 1500)
    })

    const toogleSubmenu = () => {
        showSubmenu.value = !showSubmenu.value
    }

    const goTo = (path) => {
        router.push(path)
        sessionStore.setRoute(path)
    }

    const onClick = (item) => {
        if (item?.logout) {
            logoutRedirectService()
            goTo(item?.path)
        }
        if (item.path) {
            if (!item.path.includes('management')) showSubmenu.value = false
            goTo(item.path)
        } else {
            toogleSubmenu()
        }
    }

    const onDialog = (item) => {
        if (item.path == null) {
            toogleSubmenu()
            return
        }
        if (recordStore.answersUnsaved) {
            showModalConfirm.value = true
            pendingPath.value = item.path
        } else {
            onClick(item)
        }
    }

    const onExit = () => {
        showModalConfirm.value = false
        recordStore.removeRecord()
        goTo(pendingPath.value)
    }

    // Perfil CTD (profile_id 2): ve el menú de primera vez mientras el equipo no esté completo.
    const isCtdProfile = () => sessionStore.profile?.profile?.profile_id == 2

    return { sessionStore, isCtdProfile, showSubmenu, refresh, showModalConfirm, toogleSubmenu, onDialog, onExit }
}
