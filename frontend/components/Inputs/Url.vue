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
    hint: { type: String },
    outerLabel: { type: Boolean, default: false },
})

const text = ref(props.value)
const isValid = ref(true)
const errorMsg = ref('')

const updateText = (event) => {
    text.value = event
    if (text.value) {
        isValid.value = validate()
        if (!isValid.value) {
            errorMsg.value = 'La url ingresada no es válida'
            props.event(props.name, '')
            return
        }
        errorMsg.value = ''
        const textValue = text.value.replace(/(\r\n|\n|\r)/gm, '')
        isValid.value ? props.event(props.name, textValue) : props.event(props.name, '')
        return
    }
    props.event(props.name, '')
    isValid.value = true
    errorMsg.value = ''
}

const validate = () => {
    const regex = new RegExp(
        '^(?:(https?|sftp|ftp):\\/\\/(?:www\\.)?|www\\.)(([a-z\\d-]([a-z\\d-]*[a-z\\d-])*)\\.)+[a-z]{2,}(?:\\/[A-Za-z\\d%_.~+…#-]*)*(?:\\?[;&A-Za-z\\d%_.~+=…#-]*)?(?:\\#[A-Za-z\\d_]*)?$'
    )
    return regex.test(text.value)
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
            :error="!isValid"
            :style="props.style"
            variant="outlined"
            v-model="text"
            :disabled="!props.disabled"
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
            :error="!isValid"
            :style="props.style"
            :label="props.label"
            variant="outlined"
            v-model="text"
            :disabled="!props.disabled"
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
