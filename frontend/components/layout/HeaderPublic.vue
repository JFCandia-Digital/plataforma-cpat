<script setup>
import { useSessionStore } from '~/stores/session.store'
import { useRouter } from '~/.nuxt/vue-router'
import { Icon } from '@iconify/vue'
const sessionStore = useSessionStore()
const router = useRouter()
const browserType = ref('');


onMounted(() => {
    const navigator = window.navigator.userAgent.toLowerCase();

    if(navigator.includes('chrome')){
        browserType.value = 'chrome';
    } else {
        browserType.value = 'safari';
    }
});

</script>

<template>
    <v-container :style="'height: 90px'" fluid class="bg-bgPrimary pa-1">
        <v-row justify="space-between">
            <v-col cols="auto" class="d-flex px-5 mx-2 py-6">
                <img src="/img/CPAT_logotipo.svg" :class="browserType" alt="Logo CPAT" />
            </v-col>
            <v-col cols="auto" class="px-10 gap-10 inline-flex items-center"> </v-col>
        </v-row>
    </v-container>
</template>


<style lang="scss">
img.chrome {
    width: 75%;
} 

img.safari {
    width: 60%;
} 
</style>
