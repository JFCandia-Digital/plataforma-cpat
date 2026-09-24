<template>
    <CardsSection class="my-3">
        <TransitionsSlideX>
            <v-row class="items-center">
                <v-col md="12">
                    <div class="d-flex align-center">
                        <v-icon class="icon--school" icon="mdi mdi-school-outline" size="large"></v-icon>
                        <h2 class="ml-2">¿Tienes dudas?</h2>
                    </div>
                    <p class="my-4">Si necesitas ver una capacitación asincrónica o ver el CPAT de otras instituciones</p>

                    <InputsBtnPrimary class="px-4 text--resource" :event="() => goToPath('resources')"
                        >Ir a recursos informativos</InputsBtnPrimary
                    >
                </v-col>
            </v-row>
        </TransitionsSlideX>
    </CardsSection>
</template>


<script setup>
import { useRouter } from '~/.nuxt/vue-router'
import { useSessionStore } from '~/stores/session.store'

const router = useRouter()
const sessionStore = useSessionStore()

const goToPath = (route) => {
    router.push(route)
}
</script>

<style>
.icon--school {
    background-color: #f2f2f2;
    border-radius: 4px;
    padding: 24px;
    font-size: 24px;
    color: #0f69c4;
}

.text--resource u {
    text-decoration: none;
}

@media (min-width: 1920px) {
    .icon--school::before {
        font-size: 30px;
    }
}
</style>