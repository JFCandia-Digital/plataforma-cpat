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
})

const text = ref(props.value)
const isValid = ref(true)
const errorMsg = ref('')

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

const validate = () => {
    const selectedMonth = new Date(text.value)
    const currentMonth = new Date()
    const minMonth = new Date(1900, 0, 1)
    isValid.value = selectedMonth < currentMonth && selectedMonth > minMonth
    if (!isValid.value) errorMsg.value = 'El año ingresado debe ser igual o menor a la fecha actual'
    else errorMsg.value = ''
}

const monthInput = ref(null)
const openDatePicker = () => {
    monthInput.value.focus()
}
</script>

<template>
    <v-text-field
        @click="openDatePicker"
        ref="monthInput"
        class="text"
        :value="text"
        :type="'month'"
        :disabled="!props.disabled"
        :style="props.style"
        :error="!isValid"
        :label="props.label"
        variant="outlined"
        :density="!sessionStore.size ? 'compact' : sessionStore.size == 2 ? 'comfortable' : 'default'"
        v-model="text"
        @update:modelValue="updateText"
        :clearable="props.clereable"
        clear-icon="mdi:mdi-close"
        :error-messages="errorMsg"
        
    ></v-text-field>
</template>

<style lang="scss">
@use './settings';

.text .v-label {
    font-size: 16px;
    opacity: 0.8;
    font-weight: 700;
}

.v-field__outline__start,
.v-field__outline__end {
    border-radius: 0 0 0 0 !important;
}

.v-field__outline {
    --v-field-border-opacity: 1;
}

.text input[type='month'] {
    position: relative;
}

.text input[type='month']::-webkit-calendar-picker-indicator {
    position: absolute;
    top: 0;
    right: 0;
    width: 100%;
    height: 100%;
    padding: 0;
    color: transparent;
    background: transparent;
}

.text .v-field__append-inner {
    opacity: 1;
    cursor: default;
}
</style>
