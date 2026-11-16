<script setup>
/**
 * Selects de perfil e institución del formulario de editar usuario.
 */
const profileId = defineModel('profileId', { type: [Number, String] })
const oaeId = defineModel('oaeId', { type: [Number, String] })

defineProps({
    profileList: { type: Array, required: true },
    oaesList: { type: Array, required: true },
    profileDisabled: { type: Boolean, default: false },
    oaeDisabled: { type: Boolean, default: false },
    oaeLoading: { type: Boolean, default: false },
})
</script>

<template>
    <v-row class="my-0">
        <v-col cols="auto" sm="12" md="6">
            <v-select
                v-model="profileId"
                class="filter-select"
                density="compact"
                hide-detail
                :items="profileList"
                variant="outlined"
                menu-icon="mdi:mdi-chevron-down"
                label="Selecciona Perfil"
                clearable
                clear-icon="mdi:mdi-close"
                no-data-text="No hay registros"
                :disabled="profileDisabled"
            ></v-select>
        </v-col>
        <v-col cols="auto" sm="12" md="6">
            <v-autocomplete
                v-model="oaeId"
                class="filter-select"
                :items="oaesList"
                density="compact"
                hide-detail
                label="Selecciona Institución"
                variant="outlined"
                menu-icon="mdi:mdi-chevron-down"
                :disabled="oaeDisabled"
                clearable
                clear-icon="mdi:mdi-close"
                :loading="oaeLoading"
                no-data-text="No hay registros"
            ></v-autocomplete>
        </v-col>
    </v-row>
</template>
