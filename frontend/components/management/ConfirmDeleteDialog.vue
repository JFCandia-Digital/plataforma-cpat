<script setup>
/**
 * Diálogo de confirmación (eliminar, salir sin guardar…). El botón que lo abre queda en el componente padre (v-model).
 */
const open = defineModel({ type: Boolean, default: false })

defineProps({
    title: { type: String, required: true },
    // Texto que identifica lo que se elimina (nombre, pregunta, periodo…)
    detail: { type: String, default: '' },
    onConfirm: { type: Function, required: true },
    confirmLabel: { type: String, default: 'Eliminar' },
})
</script>

<template>
    <v-dialog v-model="open" width="600">
        <v-card class="py-2 text-text">
            <v-card-text :style="'font-size: 18px !important; font-weight: 500;'">{{ title }}</v-card-text>
            <v-divider></v-divider>
            <v-card-text class="my-8 w-100 text-center">{{ detail }}</v-card-text>
            <v-card-actions>
                <v-spacer></v-spacer>
                <InputsBtnSecondary class="px-4" :event="() => (open = false)"> Cancelar </InputsBtnSecondary>
                <InputsBtnPrimary class="px-4" :event="onConfirm"> {{ confirmLabel }}</InputsBtnPrimary>
            </v-card-actions>
        </v-card>
    </v-dialog>
</template>
