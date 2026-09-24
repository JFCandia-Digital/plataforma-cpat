<script setup>
import { VSkeletonLoader } from 'vuetify/labs/VSkeletonLoader'
const browserType = ref('');

onMounted(() => {
    const navigator = window.navigator.userAgent.toLowerCase();

    if(navigator.includes('chrome')){
        browserType.value = 'chrome';
    } else {
        browserType.value = 'safari';
    }
});
</script>

<template>
    <v-container :style="'height: 90px'" fluid class="bg-bgPrimary pa-1">
        <v-row justify="space-between">
            <v-col cols="auto" class="d-flex px-5 mx-2 py-6">
                <img id="CPAT_logotipo" src="/img/CPAT_logotipo.svg" :class="browserType" alt="Logo CPAT" />
            </v-col>
            <v-col cols="auto" class="px-10 gap-10 inline-flex items-center">
                <div
                    class="bg-bgSecondary pa-0"
                    :style="'width:56px; height: 56px; border-radius: 50%; opacity: 0.2; overflow: hidden'"
                >
                    <v-skeleton-loader
                        color="bgSecondary"
                        :style="'opacity: 0.9; margin-top: -4px; margin-left: -12px'"
                        type="avatar"
                    ></v-skeleton-loader>
                </div>
            </v-col>
        </v-row>
    </v-container>
</template>


<style lang="scss">
img.chrome {
    width: 85%;
} 

img.safari {
    width: 70%;
} 
</style>
