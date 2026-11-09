<script setup>
import { usePolicie, blockedByMissingTeam } from '~/composables/usePolicie'
import ProcessesForm from './components/ProcessesForm.vue'
import { useSessionStore } from '~/stores/session.store'
const sessionStore = useSessionStore()

onBeforeMount(() => {
    if (!usePolicie('view_periods') || blockedByMissingTeam(sessionStore.period)) router.push('/auth/access-denied')
})
</script>

<template>
    <v-container fluid class="pa-0">
        <UtilsUtilityBar :items="['Inicio', 'Gestión', 'Periodos de actualización', 'Editar periodo']" />
        <CardsSection>
            <TransitionsSlideX>
                <v-row justify="space-between">
                    <v-col sm="12">
                        <TextsTitleSection>Editar periodo de actualización </TextsTitleSection>
                        <div class="py-10">
                            <processes-form />
                        </div>
                    </v-col>
                </v-row>
            </TransitionsSlideX>
        </CardsSection>
    </v-container>
</template>
