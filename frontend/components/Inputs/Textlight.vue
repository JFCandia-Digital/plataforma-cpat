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
    
})

const text = ref(props.value)

const updateText = () => {
    if (text.value) {
        props.event(props.name, text.value)
        return
    }
    props.event(props.name, '')
    errorMsg.value = ''
}
</script>

<template>
    <v-text-field
        class="textth"
        :value="text"
        :style="props.style"
        :label="props.label"
        variant="outlined"
        :density="!sessionStore.size ? 'compact' : sessionStore.size == 2 ? 'comfortable' : 'default'"
        v-model="text"
        @update:modelValue="updateText"
        :clearable="props.clereable"
        clear-icon="mdi:mdi-close"
    ></v-text-field>
</template>

<style lang="scss">
@use './settings';

.textth .v-label {
    opacity: 0.8;
    font-weight: 400 ;
}

.v-field__outline__start,
.v-field__outline__end {
    border-radius: 0 0 0 0 !important;
}

.v-field__outline {
    --v-field-border-opacity: 1;
}
</style>
