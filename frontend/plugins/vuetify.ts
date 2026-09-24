// Vuetify
import 'vuetify/styles'
import { createVuetify } from 'vuetify'
import * as components from 'vuetify/components'
import { VDataTable } from 'vuetify/labs/VDataTable'
import * as directives from 'vuetify/directives'
import { aliases, fa } from 'vuetify/iconsets/fa'
import { mdi } from 'vuetify/iconsets/mdi'

import '@mdi/font/css/materialdesignicons.css'
import '@fortawesome/fontawesome-free/css/all.css'



export default defineNuxtPlugin((nuxtApp) => {
    const lightTheme = {
        dark: false,
        colors: {
            main: '#FFFFFF',
            bgPrimary: '#092039',
            bgSubmenuSidebar: '#162C44',
            bgSecondary: '#F2F2F2',
            highlight: '#0F69C4',
            softHighlight: '#CFE1F3',
            avatarBg: '#BFEEFF',
            c_primary: '#0F69C4',
            c_blue: '#0F69C4',
            c_secondary: '#808080',
            c_terciary: '#FFFFFF',
            title: '#00135A',
            text: '#373737',
            disabled: '#c4c4c4',
            darkText: '#373737',
            c_error: '#CE1E2D',
            info: '#2196F3',
            c_success: '#2F7D33',
            c_warning: '#F56B0F',
        },
    }

    const darkTheme = {
        dark: true,
        colors: {
            main: '#1A1A1A',
            bgPrimary: '#000000',
            bgSubmenuSidebar: '#020202',
            bgSecondary: '#1A1A1A',
            highlight: '#FF8601',
            softHighlight: '#FFF1D4',
            avatarBg: '#FFF1D4',
            c_primary: '#FF8601',
            c_blue: '#0F69C4',
            c_secondary: '#808080',
            c_terciary: '#FFFFFF',
            title: '#FF8601',
            text: '#FFFFFF',
            disabled: '#c5c5c5',
            darkText: '#373737',
            c_error: '#CE1E2D',
            info: '#2196F3',
            c_success: '#2F7D33',
            c_warning: '#F56B0F',
        },
    }

    const vuetify = createVuetify({
        ssr: false,
        components: { ...components, VDataTable },
        directives,
        theme: {
            defaultTheme: 'lightTheme',
            themes: {
                lightTheme,
                darkTheme,
            },
        },
        icons: {
            defaultSet: 'fa',
            aliases,
            sets: {
                fa,
                mdi,
            },
        },
    })

    nuxtApp.vueApp.use(vuetify)
})
