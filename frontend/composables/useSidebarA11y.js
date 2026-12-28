import { nextTick, onMounted, watch } from 'vue'

/**
 * Vuetify pinta v-list como listbox y v-list-item sin role. El menú lateral es
 * navegación: se expone como lista con nombre y ítems de lista.
 */
export const useSidebarA11y = (rootRef, refresh, showSubmenu) => {
    const applySidebarA11y = async () => {
        await nextTick()
        const root = rootRef.value?.$el ?? rootRef.value
        if (!root?.querySelectorAll) return

        root.querySelectorAll('.v-list').forEach((list) => {
            list.setAttribute('role', 'list')
            list.removeAttribute('aria-activedescendant')
            if (!list.getAttribute('aria-label')) {
                list.setAttribute('aria-label', 'Menú principal')
            }
        })
        root.querySelectorAll('.v-list .v-list').forEach((list) => {
            list.setAttribute('aria-label', 'Submenú de gestión')
        })
        root.querySelectorAll('.v-list-item').forEach((item) => {
            item.setAttribute('role', 'listitem')
        })
    }

    onMounted(applySidebarA11y)
    watch([refresh, showSubmenu], applySidebarA11y)

    return { applySidebarA11y }
}
