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
    fetchedValue: { type: String },
})

const text = ref(props.value)
const isValid = ref(true)
const errorMsg = ref('')
const label = ref(props.label)

const updateText = () => {
    if (text.value) {
        validate()
        isValid.value && props.event(props.name, text.value)
        return
    }
    props.event(props.name, '')
    isValid.value = true
    errorMsg.value = ''
}

watch(
    () => props.fetchedValue,
    (newValue) => {
        text.value = newValue
    }
)

const validate = () => {
    isValid.value = /^[^\s@]+@[^\s@.]+(?:\.[^\s@.]+)+$/.test(text.value)
    if (!isValid.value) errorMsg.value = 'El correo electrónico ingresado no es válido'
    else {
        errorMsg.value = ''
    }
}
</script>

<template>
    <v-text-field
        class="text"
        :value="text"
        :error="!isValid"
        :style="props.style"
        label="Correo"
        variant="outlined"
        maxLength="50"
        v-model="text"
        :density="!sessionStore.size ? 'compact' : sessionStore.size == 2 ? 'comfortable' : 'default'"
        @update:modelValue="updateText"
        :clearable="props.clereable"
        clear-icon="mdi:mdi-close"
        :error-messages="errorMsg"
    ></v-text-field>
</template>

<style lang="scss">
@use './settings';

.text .v-label {
    opacity: 0.8;
    font-weight: 400;
}

.v-field__outline__start,
.v-field__outline__end {
    border-radius: 0 0 0 0 !important;
}

.v-field__outline {
    --v-field-border-opacity: 1;
}
</style>
