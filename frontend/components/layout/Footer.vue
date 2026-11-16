<template>
    <v-footer
        :style="'height: 77px; position: absolute; width: 100%'"
        class="d-flex bg-bgPrimary pb-0 items-center justify-center border border-gray"
    >
        <v-row justify="space-between">
            <v-col cols="auto" class="d-flex px-5 mx-2 py-6"> </v-col>
            <v-col cols="auto" class="px-6 gap-9 d-flex flex-column mb-0 pa-0">
                <v-card-text class="text-terciary px-0" :style="'font-weight:500; font-size: 16px; text-align: left;'">
                    Versión 4.0.13
                </v-card-text>
                <img src="/img/GOB_franja.svg" alt="" />
            </v-col>
        </v-row>
    </v-footer>
</template>
