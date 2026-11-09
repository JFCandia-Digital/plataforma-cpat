<script setup>
import { VSkeletonLoader } from 'vuetify/labs/VSkeletonLoader'
</script>

<template>
    <div class="inline-flex justify-between w-100">
        <div class="inline-flex">
            <v-skeleton-loader
                :style="'margin-left: -17px'"
                class="bg-transparent pt-1"
                min-width="100"
                type="list-item"
            ></v-skeleton-loader>
            <v-skeleton-loader
                :style="'margin-left: -17px;'"
                class="bg-transparent pt-1"
                min-width="100"
                type="list-item"
            ></v-skeleton-loader>
        </div>
    </div>
</template>
