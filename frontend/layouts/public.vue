<template>
    <v-app>
        <v-container fluid class="ma-0 pa-0">
            <!-- HEADER -->
            <v-row no-gutters>
                <v-col cols="12"><LayoutHeaderPublic /></v-col>
            </v-row>

            <!-- BODY -->
            <v-row no-gutters>
                <v-col cols="12">
                    <!-- CONTENT PAGE -->
                    <LayoutContentPublic>
                        <slot />
                    </LayoutContentPublic>
                </v-col>
            </v-row>

            <!-- FOOTER -->
            <v-row no-gutters>
                <v-col cols="12"><LayoutFooter /></v-col>
            </v-row>
        </v-container>
    </v-app>
</template>
<style lang="scss">
.hiddenCanvasElement {
    display: none !important;
}
</style>
