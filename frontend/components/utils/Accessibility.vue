<script setup>
import { Icon } from '@iconify/vue'
import { useTheme } from 'vuetify'
import { useSessionStore } from '~~/stores/session.store'
const theme = useTheme()
const sessionStore = useSessionStore()
const size = ref(sessionStore.size)

const toggleTheme = () => {
    theme.global.name.value = theme.global.current.value.dark ? 'lightTheme' : 'darkTheme'
    document.documentElement.setAttribute('data-theme', theme.global.name.value)
    sessionStore.toggleTheme(theme.global.name.value)
}

const decreaseLetterSize = () => {
    sessionStore.size > 0 && sessionStore.setLetterSize(sessionStore.size - 2)
}

const increaseLetterSize = () => {
    sessionStore.size < 4 && sessionStore.setLetterSize(sessionStore.size + 2)
}
</script>

<template>
    <div>
        <v-btn
            aria-label="Contraste"
            class="pa-0"
            color="title"
            density="compact"
            rounded="0"
            variant="outlined"
            :style="
                'width:' +
                (36 + sessionStore.size) +
                'px; min-width:' +
                (36 + sessionStore.size) +
                'px; height:' +
                (36 + sessionStore.size) +
                'px;'
            "
            @click="toggleTheme"
        >
            <Icon
                :width="20 + sessionStore.size"
                :height="20 + sessionStore.size"
                icon="material-symbols:contrast"
                aria-label="Contraste"
            />
        </v-btn>
        <v-btn
            aria-label="Disminuir fuente"
            class="pa-0 mx-1"
            color="title"
            density="compact"
            rounded="0"
            variant="outlined"
            :style="
                'width:' +
                (36 + sessionStore.size) +
                'px; min-width:' +
                (36 + sessionStore.size) +
                'px; height:' +
                (36 + sessionStore.size) +
                'px;'
            "
            @click="decreaseLetterSize()"
        >
            <Icon
                :width="20 + sessionStore.size"
                :height="20 + sessionStore.size"
                icon="material-symbols:text-decrease"
                aria-label="Disminuir fuente"
            />
        </v-btn>
        <v-btn
            aria-label="Aumentar fuente"
            class="pa-0"
            color="title"
            density="compact"
            rounded="0"
            variant="outlined"
            :style="
                'width:' +
                (36 + sessionStore.size) +
                'px; min-width:' +
                (36 + sessionStore.size) +
                'px; height:' +
                (36 + sessionStore.size) +
                'px;'
            "
            @click="increaseLetterSize()"
        >
            <Icon
                aria-label="Aumentar fuente"
                :width="20 + sessionStore.size"
                :height="20 + sessionStore.size"
                icon="material-symbols:text-increase"
            />
        </v-btn>
    </div>
</template>

<style scoped>
.accesiblity-btn {
    padding: 3px;
}
</style>
