<template>
    <v-app>
        <v-container fluid class="ma-0 pa-0">
            <!-- HEADER -->
            <v-row no-gutters justify="space-between">
                <v-col cols="12"><LayoutHeaderLoader /></v-col>
            </v-row>

            <!-- BODY -->
            <v-row no-gutters>
                <v-col cols="auto" class="w-full inline-flex justify-between">
                    <!-- SIDEBAR -->
                    <LayoutSidebarLoader />

                    <!-- CONTENT PAGE -->
                    <LayoutContentUser>
                        <slot />
                    </LayoutContentUser>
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
