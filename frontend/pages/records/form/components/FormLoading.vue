<script setup>
import { VSkeletonLoader } from 'vuetify/labs/VSkeletonLoader'
</script>
<template>
    <v-row>
        <v-col :style="'min-width: 290px; max-width: 290px; width: 290px'">
            <CardsSection class="py-1 px-1" :style="'height: 125px'">
                <v-row>
                    <v-col class="py-0">
                        <v-skeleton-loader type="heading"></v-skeleton-loader>
                    </v-col>
                </v-row>
                <v-row>
                    <v-col class="pt-0 mt-0">
                        <v-skeleton-loader type="list-item"></v-skeleton-loader>
                    </v-col>
                </v-row>
            </CardsSection>
        </v-col>
        <v-col :style="'width: calc(100% - 290px)'">
            <CardsSection class="py-3" :style="'height: 125px'">
                <v-row>
                    <v-col class="py-0">
                        <v-skeleton-loader type="heading"></v-skeleton-loader>
                        <v-skeleton-loader class="mx-4" type="divider"></v-skeleton-loader>
                        <v-skeleton-loader type="list-item"></v-skeleton-loader>
                    </v-col>
                </v-row>
                <v-row class="mt-0 pt-0">
                    <v-col>
                        <v-skeleton-loader type="list-item"></v-skeleton-loader>
                    </v-col>
                </v-row>
            </CardsSection>
        </v-col>
    </v-row>
    <v-row>
        <v-col :style="'min-width: 290px; max-width: 290px; width: 290px'">
            <CardsSection class="px-0">
                <v-skeleton-loader type="heading"></v-skeleton-loader>
                <v-skeleton-loader type="heading"></v-skeleton-loader>
                <v-skeleton-loader type="heading"></v-skeleton-loader>
                <v-skeleton-loader type="heading"></v-skeleton-loader>
                <v-skeleton-loader type="heading"></v-skeleton-loader>
                <v-skeleton-loader type="heading"></v-skeleton-loader>
                <v-skeleton-loader type="heading"></v-skeleton-loader>
            </CardsSection>
        </v-col>
        <v-col :style="'width: calc(100% - 290px)'">
            <CardsSection>
                <v-row justify="space-between">
                    <v-col sm="12">
                        <v-skeleton-loader type="article"></v-skeleton-loader>
                        <v-skeleton-loader class="pt-4" type="heading"></v-skeleton-loader>
                        <v-skeleton-loader type="heading"></v-skeleton-loader>
                        <v-skeleton-loader type="heading"></v-skeleton-loader>
                        <v-skeleton-loader type="heading"></v-skeleton-loader>
                        <v-skeleton-loader class="pt-4" type="actions"></v-skeleton-loader>
                    </v-col>
                </v-row>
            </CardsSection>
        </v-col>
    </v-row>
</template>
