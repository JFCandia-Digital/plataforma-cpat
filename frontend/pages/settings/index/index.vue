<script setup>
import { VSkeletonLoader } from 'vuetify/labs/VSkeletonLoader'
import { useSessionStore } from '~/stores/session.store'
import { useRouter } from '~/.nuxt/vue-router'
const sessionStore = useSessionStore()
const router = useRouter()
</script>

<template>
    <v-container fluid class="pa-0">
        <UtilsUtilityBar :items="['Inicio', 'Configuración']" />
        <CardsSection>
            <TransitionsSlideX>
                <v-row justify="space-between">
                    <v-col sm="12" md="6" lg="8">
                        <TextsTitleSection>Configuración </TextsTitleSection>
                        <TextsTextSection>En construcción </TextsTextSection>
                        <v-skeleton-loader
                            class="bg-transparent"
                            :style="'margin-left: -17px'"
                            type="list-item-three-line"
                        ></v-skeleton-loader>
                    </v-col>
                </v-row>
            </TransitionsSlideX>
        </CardsSection>
    </v-container>
</template>
