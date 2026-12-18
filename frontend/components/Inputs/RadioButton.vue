<script setup>
import { useSessionStore } from '~/stores/session.store'
const sessionStore = useSessionStore()

const props = defineProps({
    name: { type: String },
    event: { type: Function },
    columnName: { type: String, default: 'name' },
    columnValue: { type: String, default: 'id' },
    items: { type: Array, default: [] },
    label: { type: String, default: '' },
    value: { type: Number },
    disabled: { type: Boolean, default: true },
    hint: { type: String },
    outerLabel: { type: Boolean, default: false },
    digitalizacion: { type: Number },
})

const selected = ref(props.value)

const casillaUnicaIds = ['771', '773', '774']
const isCasillaUnicaOption = (item) => casillaUnicaIds.includes(String(item?.[props.columnValue] ?? ''))
const isCasillaUnicaSelected = () => casillaUnicaIds.includes(String(selected.value ?? ''))

const handleCasillaUnicaClick = (e, item) => {
    if (isCasillaUnicaOption(item)) {
        e.preventDefault()
        e.stopPropagation()
    }
}

const shouldDisableRadio = (item) => {
    if (isCasillaUnicaOption(item)) return true
    if (!props.disabled) return true
    if (isCasillaUnicaSelected()) return true
    return false
}

onMounted(() => {})

const updateSelected = () => {
    if (isCasillaUnicaSelected() && String(props.value ?? '') !== String(selected.value ?? '')) {
        selected.value = props.value
        return
    }
    props.event(props.name, selected.value)
}

watch(
    () => props.value,
    (newValue) => {
        selected.value = newValue
    }
)

watch(
    () => props.digitalizacion,
    (newNivelDigitalizacion) => {
        checkValueRecord(newNivelDigitalizacion)
    }
)

const checkValueRecord = (nivel_id) => {
    if ([103, 104].includes(selected.value) && props.name == '28' && nivel_id == 83) {
        selected.value = null
    }

    updateSelected()
}
</script>

<template>
    <template v-if="outerLabel">
        <p class="label-question mb-2" :class="{ 'disabled-colortext': !props.disabled }" :style="'var(--darkText)'">
            {{ label }}
        </p>
        <p class="label-description mb-2" :style="'var(--darkText)'">{{ hint }}</p>

        <v-radio-group
            class="radio_button"
            :class="props.disabled ? 'text-text' : 'text-disabled '"
            inline
            v-model="selected"
            :disabled="!props.disabled"
            @update:modelValue="updateSelected"
            :density="!sessionStore.size ? 'compact' : sessionStore.size == 2 ? 'comfortable' : 'default'"
            :aria-label="label"
        >
            <template v-for="(item, index) of props.items" :key="index">
                <v-radio
                    :label="item[props.columnName]"
                    class="mb-2 text-text"
                    :color="'c_primary'"
                    :value="item[props.columnValue]"
                    :disabled="shouldDisableRadio(item)"
                    @click="(e) => handleCasillaUnicaClick(e, item)"
                    style="margin-left: 8px; width: 32%"
                >
                </v-radio>
            </template>
        </v-radio-group>
    </template>
    <template v-else>
        <v-radio-group
            class="radio_button"
            :class="props.disabled ? 'text-text' : 'text-disabled'"
            inline
            :label="props.label"
            v-model="selected"
            :disabled="!props.disabled"
            @update:modelValue="updateSelected"
            :density="!sessionStore.size ? 'compact' : sessionStore.size == 2 ? 'comfortable' : 'default'"
        >
            <template v-for="(item, index) of props.items" :key="index">
                <v-radio
                    :label="item[props.columnName]"
                    class="mb-2 text-text"
                    :color="'c_primary'"
                    :value="item[props.columnValue]"
                    :disabled="shouldDisableRadio(item)"
                    @click="(e) => handleCasillaUnicaClick(e, item)"
                    style="margin-left: 8px; width: 32%"
                >
                </v-radio>
            </template>
        </v-radio-group>
    </template>
</template>

<style lang="scss">
@use './settings';
.v-label {
    opacity: 1;
    font-weight: 700;
    font-size: 16px;
}

.v-selection-control .v-label {
    padding-left: 14px !important;
    opacity: 0.9 !important;
    font-weight: 400 !important;
    font-size: 14px;
}

.v-input--disabled .v-input__control {
    background-color: inherit !important;
}

.v-selection-control--disabled .v-selection-control__wrapper {
    opacity: 0.2;
}

.v-selection-control--disabled {
    label {
        color: black;
    }
}

.disabled-colortext {
    color: #757575 !important;
}
</style>
