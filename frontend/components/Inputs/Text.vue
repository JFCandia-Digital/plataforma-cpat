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
    fetchedValue: { type: String },
    hint: { type: String },
    outerLabel: { type: Boolean, default: false },
})

const text = ref(props.value)

const updateText = () => {
    if (text.value) {
        const textValue = text.value.replace(/(\r\n|\n|\r)/gm, "")
        props.event(props.name, textValue)
        return
    }
    props.event(props.name, '')
    errorMsg.value = ''
}

watch(
    () => props.fetchedValue,
    (newValue) => {
        text.value = newValue
    }
)
</script>

<template>
    <template v-if="outerLabel">
        <p class="label-question mb-2" :style="'var(--darkText)'">{{ label }}</p>
        <p class="label-description mb-2" :style="'var(--darkText)'">{{ hint }}</p>

        <v-text-field
            v-bind:aria-label="props.label"
            class="text"
            :disabled="!props.disabled"
            :value="text"
            :style="props.style"
            variant="outlined"
            :density="!sessionStore.size ? 'compact' : sessionStore.size == 2 ? 'comfortable' : 'default'"
            v-model="text"
            @update:modelValue="updateText"
            :clearable="props.clereable"
            clear-icon="mdi:mdi-close"
            @focus="$emit('focus')"  
            @blur="$emit('blur')"
        ></v-text-field>
    </template>
    <template v-else>
        <v-text-field
            class="text"
            :disabled="!props.disabled"
            :value="text"
            :style="props.style"
            :label="props.label"
            variant="outlined"
            :density="!sessionStore.size ? 'compact' : sessionStore.size == 2 ? 'comfortable' : 'default'"
            v-model="text"
            @update:modelValue="updateText"
            :clearable="props.clereable"
            clear-icon="mdi:mdi-close"
            @focus="$emit('focus')"  
            @blur="$emit('blur')"
        >
        </v-text-field>
    </template>
</template>

<style lang="scss">
@use './settings';

.text .v-label {
    opacity: 1;
    font-weight: 400;
    font-size: 14px;
}

.v-field__outline__start,
.v-field__outline__end {
    border-radius: 0 0 0 0 !important;
}

.v-field__outline {
    --v-field-border-opacity: 1;
}

.label-question {
    font-size: 16px;
    font-weight: 700;
    line-height: 18px;
}

.label-description {
    font-size: 14px;
    font-weight: 400;
    line-height: 18px;
}

.v-field__outline__start,
.v-field__outline__end {
    border-radius: 0 0 0 0 !important;
}
</style>
