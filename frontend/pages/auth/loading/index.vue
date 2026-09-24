<script setup>
import { VSkeletonLoader } from 'vuetify/labs/VSkeletonLoader'
import { useSessionStore } from '~/stores/session.store'
import { useRouter } from '~/.nuxt/vue-router'
const sessionStore = useSessionStore()
const router = useRouter()

definePageMeta({ layout: 'loader' })

onMounted(() => {
    setTimeout(() => {
        router.push(sessionStore.route)
    }, 1000)
})
</script>

<template>
    <v-container fluid class="pa-0">
        <UtilsUtilityBarLoader />
        <CardsSection>
            <v-skeleton-loader type="article"></v-skeleton-loader>
        </CardsSection>
    </v-container>
</template>
