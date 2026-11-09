<script setup>
import { useSessionStore } from '~/stores/session.store'
const sessionStore = useSessionStore()

const props = defineProps({
    name: { type: String },
    event: { type: Function },
    label: { type: String, default: '' },
    clereable: { type: Boolean, default: true },
    hideDetails: { type: Boolean, default: false },
    style: { type: String, default: 'width: 100%' },
    value: { type: String },
    disabled: { type: Boolean, default: true },
    outerLabel: { type: Boolean, default: false },
    hint: { type: String },
})

const text = ref(props.value ? props.value : null)
const isValid = ref(true)
const errorMsg = ref('')

const updateText = (event) => {
    text.value = event
    if (text.value) {
        validate()
        props.event(props.name, text.value)
        return
    }
    props.event(props.name, '')
    isValid.value = false
    errorMsg.value = 'El nombre no puede estar en blanco'
}

const validate = () => {
    const regex = /^(?![0-9\s]+$)[a-zA-Z0-9\s,.?!()[\]{}\-_¿¡=%&/$#ºª;:ñÑáéíóúÁÉÍÓÚ"'·|\\ç+\*´@¢¬÷“”]*$/
    isValid.value = regex.test(text.value)
    if (!isValid.value) {
        errorMsg.value = 'El nombre ingresado no es válido, no debe contener solo números'
    } else {
        errorMsg.value = ''
    }
}
</script>

<template>
    <template v-if="outerLabel">
        <p class="label-question mb-2" :style="'var(--darkText)'">{{ label }}</p>
        <p class="label-description mb-2" :style="'var(--darkText)'">{{ hint }}</p>

        <v-text-field
            v-bind:aria-label="props.label"
            class="text"
            :value="text"
            :disabled="!props.disabled"
            :style="props.style"
            :error="!isValid"
            variant="outlined"
            v-model="text"
            :density="!sessionStore.size ? 'compact' : sessionStore.size == 2 ? 'comfortable' : 'default'"
            @update:modelValue="updateText"
            :clearable="props.clereable"
            clear-icon="mdi:mdi-close"
            :error-messages="errorMsg"
        ></v-text-field>
    </template>
    <template v-else>
        <v-text-field
            class="text"
            :value="text"
            :disabled="!props.disabled"
            :style="props.style"
            :error="!isValid"
            :label="props.label"
            variant="outlined"
            v-model="text"
            :density="!sessionStore.size ? 'compact' : sessionStore.size == 2 ? 'comfortable' : 'default'"
            @update:modelValue="updateText"
            :clearable="props.clereable"
            clear-icon="mdi:mdi-close"
            :error-messages="errorMsg"
        ></v-text-field>
    </template>
</template>

<style lang="scss">
@use './settings';

.text .v-label {
    opacity: 0.8;
    font-weight: 700;
    font-size: 16px;
}

.v-field__outline__start,
.v-field__outline__end {
    border-radius: 0 0 0 0 !important;
}

.v-field__outline {
    --v-field-border-opacity: 1;
}
</style>
