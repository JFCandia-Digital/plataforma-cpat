<script setup>
import { VSkeletonLoader } from 'vuetify/labs/VSkeletonLoader'

definePageMeta({ layout: 'loader' })
</script>

<template>
    <v-container fluid class="pa-0">
        <UtilsUtilityBarLoader />
        <CardsSection>
            <v-skeleton-loader type="article"></v-skeleton-loader>
        </CardsSection>
    </v-container>
</template>
