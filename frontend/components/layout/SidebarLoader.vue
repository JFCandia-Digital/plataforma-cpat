<script setup>
import { VSkeletonLoader } from 'vuetify/labs/VSkeletonLoader'
</script>

<template>
    <v-container class="container- bg-bgPrimary px-0 px-lg-2 py-6">
        <!-- Placeholders visuales del menú; ocultos a lectores de pantalla. -->
        <div class="bg-bgPrimary d-flex flex-column" aria-hidden="true">
            <v-skeleton-loader
                :style="'opacity: 0.1; border-radius: 16px;'"
                class="bg-bgSecondary ma-0 my-2 desktop"
                min-width="230"
                type="avatar, chip"
            ></v-skeleton-loader>
            <v-skeleton-loader
                :style="'opacity: 0.1; border-radius: 16px;'"
                class="bg-bgSecondary ma-0 my-2 desktop"
                min-width="230"
                type="avatar, chip"
            ></v-skeleton-loader>
            <v-skeleton-loader
                :style="'opacity: 0.1; border-radius: 16px;'"
                class="bg-bgSecondary ma-0 my-2 tablet"
                min-width="70"
                type="avatar"
            ></v-skeleton-loader>
            <v-skeleton-loader
                :style="'opacity: 0.1; border-radius: 16px;'"
                class="bg-bgSecondary ma-0 my-2 tablet"
                min-width="70"
                type="avatar"
            ></v-skeleton-loader>
        </div>
    </v-container>
</template>

<style lang="scss">
@use './settings';

.container- {
    min-height: calc(100vh - 167px);
    min-width: 270px;
    width: 270px;
}

.desktop {
    display: inherit;
}

.tablet {
    display: none;
}

@media (max-width: 1280px) {
    .container- {
        min-width: 100px;
        width: 100px;
        min-height: calc(100vh - 167px);
    }

    .desktop {
        display: none;
    }

    .tablet {
        display: inherit;
    }
}
</style>
