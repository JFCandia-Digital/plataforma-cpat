<script setup>
import { useAlertsStore } from '~/stores/alerts.store'
const alertsStore = useAlertsStore()
</script>

<template>
    <Teleport to="body">
        <div class="alerts" role="status">
            <template v-for="(alert, index) of alertsStore.allAlert" :key="alert.id || index">
                <v-slide-y-transition>
                    <v-alert
                        v-show="alert.show"
                        class="pa-3"
                        closable
                        elevation="2"
                        :text="alert.text"
                        :icon="alert.type == 'success' ? 'mdi:mdi-check-circle-outline' : 'mdi:mdi-close-circle-outline'"
                        rounded="0"
                        :color="alert.type == 'success' ? 'c_success' : 'c_error'"
                        variant="outlined"
                    >
                        <template v-slot:close="{ toggle }">
                            <v-btn @click="alertsStore.removeAlert(alert.id)"></v-btn>
                        </template>
                    </v-alert>
                </v-slide-y-transition>
            </template>
        </div>
    </Teleport>
</template>

<style lang="scss">
@use './settings';

.alerts {
    position: fixed;
    top: 72px;
    left: 50%;
    transform: translateX(-50%);
    gap: 8px;
    width: min(640px, calc(100vw - 24px));
    display: flex;
    flex-direction: column;
    z-index: 5000;
    pointer-events: none;
}

.alerts .v-alert {
    width: 100%;
    max-width: 640px;
    max-height: none;
    border-width: 2px;
    background-color: white;
    pointer-events: auto;
    white-space: normal;
}

.alerts .v-alert__prepend {
    z-index: 200;
    width: 28px;
    margin-right: 5px;
}

.alerts .v-alert__prepend i {
    font-size: 18px !important;
    width: 18px;
    height: 18px;
}

.alerts .v-alert__content {
    color: var(--textTitle);
    font-size: 14px;
    font-weight: 400;
}

.alerts .v-alert__close {
    margin-top: -3px;
    color: var(--textTitle);
}
</style>
