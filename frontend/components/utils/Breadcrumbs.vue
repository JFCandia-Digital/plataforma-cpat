<script setup>
import { useSessionStore } from '~~/stores/session.store'
import { useRouter } from '~/.nuxt/vue-router'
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

const getItems = () => {
    const items = []
    for (let i in props.items) {
        const path = menuItems.find((obj) => obj.label == props.items[i])
   
        if (!path || props.items[i] == 'Gestión') {
            items.push({
                title: props.items[i],
                disabled: false,
                color: parseInt(i) + 1 == props.items.length ? 'title' : 'text',
                style: {
                    'text-decoration': 'underline',
                    'padding-left': '0',
                    'font-weight': '500',
                    'font-size': 16 + sessionStore.size + 'px',
                    'cursor': parseInt(i) + 1 == props.items.length ? 'default' : 'pointer',
                },
            })
        }

        if (path?.label && props.items[i] != 'Gestión') {
            items.push({
                title: path.label,
                disabled: false,
                href: parseInt(i) + 1 == props.items.length ? null : path.path,
                color: parseInt(i) + 1 == props.items.length ? 'title' : 'text',
                path: path.path,
                style: {
                    'text-decoration': 'underline',
                    'padding-left': '0',
                    'font-weight': '500',
                    'font-size': 16 + sessionStore.size + 'px',
                    'cursor': parseInt(i) + 1 == props.items.length ? 'default' : 'pointer',
                },
                onClick: () => {
                    if (recordStore.answersUnsaved) {
                        showDialog.value = true
                        view.value = path.path
                    } else {
                        router.push(path.path)
                        sessionStore.setRoute(path.path)
                    }
                },
            })
        }
    }

    return items
}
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
                    <v-breadcrumbs-item
                        :disabled="item.disabled"
                        :color="item.color"
                        :style="item.style"
                        @click="item.onClick"
                    >
                        {{ item.title }}
                    </v-breadcrumbs-item>
                </template>
                <v-card class="py-2 text-text">
                    <v-card-text :style="'font-size: 18px !important; font-weight: 500;'">
                        ¿Estás seguro de querer salir del registro?
                    </v-card-text>
                    <v-divider></v-divider>
                    <v-card-text class="my-8 w-100 text-center">
                        Hay respuestas sin guardar en el registro actual
                    </v-card-text>
                    <v-card-actions>
                        <v-spacer></v-spacer>
                        <InputsBtnSecondary class="px-4" :event="() => (showDialog = false)">
                            Cancelar
                        </InputsBtnSecondary>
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
