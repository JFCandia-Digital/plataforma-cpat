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
    start: { type: String, default: '2000-01-01 00:00:00' },
    enabled: { type: Boolean, default: true },
    initialDate: { type: String, default: '2000-01-01' },
    type: {
        type: String,
        default: 'date',
        validator: (value) => ['date', 'time', 'datetime-local'].includes(value),
    },
})

const text = ref(props.value)
const initialValue = ref(props.initialDate)
const startDate = ref(props.start)

const isValid = ref(true)
const errorMsg = ref('')

const updateText = () => {
    if (text.value) {
        validate()
        props.event(props.name, text.value)
        return
    }
    props.event(props.name, '')
    isValid.value = true
    errorMsg.value = ''
}

const validate = () => {
    if (props.type === 'time') {
        const selectedTime = new Date(`${initialValue.value}T${text.value}`)
        const startTime = new Date(`${props.start}`)
        isValid.value = selectedTime > startTime
        if (!isValid.value) errorMsg.value = 'La hora ingresada debe ser mayor a la hora de inicio'
        if (isValid.value) errorMsg.value = ''

        return
    }
    const selectedDateTime = new Date(text.value)
    const startDatetime = new Date(props.start)
    isValid.value = selectedDateTime >= startDatetime

    if (!isValid.value) errorMsg.value = 'La fecha ingresada debe ser mayor a la fecha de inicio'
    if (isValid.value) errorMsg.value = ''
}

watch([() => props.initialDate, () => props.start], ([newInitialTimeDate, newInitialDate]) => {
    initialValue.value = newInitialTimeDate
    startDate.value = newInitialDate
    updateText()
})
</script>

<template>
    <v-text-field
        :disabled="!props.enabled"
        class="text"
        :value="props.enabled ? text : ((text = ''), (isValid = true), (errorMsg = ''))"
        :type="props.type"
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
