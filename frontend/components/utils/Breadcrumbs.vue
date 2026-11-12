<script setup>
import { useSessionStore } from '~~/stores/session.store'
import { useRouter } from '#imports'
import { useRecordStore } from '~/stores/record.store'
import { menuItems } from '../layout/menu'
const sessionStore = useSessionStore()
const recordStore = useRecordStore()
const router = useRouter()

const props = defineProps({
    items: { type: Array, default: ['Inicio'] },
})

const view = ref('')
const showDialog = ref(false)

const navigateTo = (route) => {
    if (recordStore.answersUnsaved) {
        showDialog.value = true
        view.value = route
        return
    }
    router.push(route)
    sessionStore.setRoute(route)
}

const getItemStyle = (isLast) => ({
    'text-decoration': 'underline',
    'padding-left': '0',
    'font-weight': '500',
    'font-size': 16 + sessionStore.size + 'px',
    cursor: isLast ? 'default' : 'pointer',
})

const buildItem = (label, isLast) => {
    const path = menuItems.find((obj) => obj.label == label)
    const base = { disabled: false, color: isLast ? 'title' : 'text', style: getItemStyle(isLast) }

    if (!path || label == 'Gestión') return { ...base, title: label }
    if (!path.label) return null

    return {
        ...base,
        title: path.label,
        href: isLast ? null : path.path,
        path: path.path,
        onClick: () => navigateTo(path.path),
    }
}

const getItems = () => props.items.map((label, index) => buildItem(label, index === props.items.length - 1)).filter(Boolean)
const onExit = () => {
    showDialog.value = false
    recordStore.removeRecord()
    router.push(view.value)
    sessionStore.setRoute(view.value)
}
</script>

<template>
    <v-breadcrumbs class="pl-0 pt-0" density="compact">
        <template v-for="(item, index) in getItems()" :key="index">
            <v-dialog v-model="showDialog" width="600">
                <template v-slot:activator="{ props }">
                    <v-breadcrumbs-item :disabled="item.disabled" :color="item.color" :style="item.style" @click="item.onClick">
                        {{ item.title }}
                    </v-breadcrumbs-item>
                </template>
                <v-card class="py-2 text-text">
                    <v-card-text :style="'font-size: 18px !important; font-weight: 500;'">
                        ¿Estás seguro de querer salir del registro?
                    </v-card-text>
                    <v-divider></v-divider>
                    <v-card-text class="my-8 w-100 text-center"> Hay respuestas sin guardar en el registro actual </v-card-text>
                    <v-card-actions>
                        <v-spacer></v-spacer>
                        <InputsBtnSecondary class="px-4" :event="() => (showDialog = false)"> Cancelar </InputsBtnSecondary>
                        <InputsBtnPrimary class="px-4" :event="onExit"> Salir</InputsBtnPrimary>
                    </v-card-actions>
                </v-card>
            </v-dialog>
            <v-breadcrumbs-divider v-if="index < getItems().length - 1">
                <v-icon :size="22 + sessionStore.size" icon="mdi:mdi-menu-right"></v-icon>
            </v-breadcrumbs-divider>
        </template>
    </v-breadcrumbs>
</template>
