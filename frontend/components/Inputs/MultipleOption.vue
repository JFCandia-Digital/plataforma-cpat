<script setup>
import { useSessionStore } from '~/stores/session.store'

const sessionStore = useSessionStore()

const props = defineProps({
    name: { type: String },
    columnName: { type: String },
    columnValue: { type: String, default: 'id' },
    event: { type: Function },
    items: { type: Array, default: [] },
    label: { type: String, default: '' },
    value: { type: Array, default: [] },
    disabled: { type: Boolean, default: false },
    hint: { type: String },
    outerLabel: { type: Boolean, default: false },
})

const selected = ref([])

const exclusiveOptionsByQuestion = {
    '33': [117, 770],
    '110': [771, 772],
}

const getItemByLabel = (label) => props.items.find((el) => label == el[props.columnName])
const getItemId = (label) => getItemByLabel(label)?.[props.columnValue]

const updateSelected = () => {
    setTimeout(() => {
        let setValue = selected.value
            .map((label) => getItemId(label))
            .filter((value) => value !== undefined)

        const exclusiveIds = exclusiveOptionsByQuestion[props.name] || []
        if (exclusiveIds.length && setValue.length > 1) {
            const selectedExclusive = setValue.filter((id) => exclusiveIds.includes(id))
            if (selectedExclusive.length) {
                const currentExclusive = selectedExclusive[selectedExclusive.length - 1]
                setValue = [currentExclusive]
                selected.value = selected.value.filter((label) => getItemId(label) == currentExclusive)
            }
        }

        props.event(props.name, setValue)
    }, 200)
}

const shouldDisable = (item) => {
    if (!props.disabled) return true

    const exclusiveIds = exclusiveOptionsByQuestion[props.name] || []
    if (!exclusiveIds.length) return false

    const selectedIds = selected.value.map((label) => getItemId(label)).filter((id) => id !== undefined)
    const selectedExclusive = selectedIds.find((id) => exclusiveIds.includes(id))
    if (selectedExclusive === undefined) return false

    return item?.[props.columnValue] != selectedExclusive
}

onMounted(() => {
    selected.value = props.value
        ? props.value
              .map((obj) => props.items.find((el) => obj == el[props.columnValue])?.[props.columnName])
              .filter((label) => label !== undefined)
        : []
})

watch([() => props.items, () => props.value], ([newItemsValue, newValue]) => {
    let optionsId = newValue
        ? newValue
              .map((obj) => props.items.find((el) => obj == el[props.columnValue])?.[props.columnName])
              .filter((label) => label !== undefined)
        : []

    let activeOptions = Object.keys(optionsId).map((key) => optionsId[key])

    const options = newItemsValue.map((item) => item.labels)

    activeOptions = activeOptions.filter((item) => options.includes(item))

    if (optionsId.length > 0) {
        selected.value = activeOptions
    } else {
        selected.value = []
    }
})
</script>

<template>
    <template v-if="outerLabel">
        <p class="label-question mb-2" :style="'var(--darkText)'">{{ label }}</p>
        <p class="label-description mb-2" :style="'var(--darkText)'">{{ hint }}</p>

        <template v-if="props.name === '33'">
            <template v-for="(item, index) of props.items" :key="index">
                <v-checkbox
                    :disabled="shouldDisable(item)"
                    v-bind:aria-label="props.label"
                    @update:model-value="updateSelected"
                    density="compact"
                    v-model="selected"
                    hide-details
                    :label="item[props.columnName]"
                    :value="item[props.columnName]"
                    class="item-multiple-options ml-1"
                    :color="'c_primary'"
                ></v-checkbox>
            </template>
        </template>
        <template v-else>
            <template v-for="(item, index) of props.items" :key="index">
                <v-checkbox
                    :disabled="shouldDisable(item)"
                    v-bind:aria-label="props.label"
                    @update:model-value="updateSelected"
                    density="compact"
                    v-model="selected"
                    hide-details
                    :label="item[props.columnName]"
                    :value="item[props.columnName]"
                    class="item-multiple-options ml-1"
                    :color="'c_primary'"
                ></v-checkbox>
            </template>
        </template>
    </template>

    <template v-else>
        <div>
            <div class="label-multiple-options" :style="props.disabled ? 'var(--darkText)' : 'color:#c4c4c4'">
                <label>{{ props.label }}</label>
            </div>
            <template v-for="(item, index) of props.items" :key="index">
                <v-checkbox
                    :disabled="shouldDisable(item)"
                    v-bind:aria-label="props.label"
                    @update:model-value="updateSelected"
                    :label="item[props.columnName]"
                    density="compact"
                    v-model="selected"
                    hide-details
                    :value="item[props.columnName]"
                    class="item-multiple-options ml-1"
                    :color="'c_primary'"
                ></v-checkbox>
            </template>
        </div>
    </template>
</template>

<style lang="scss">
@use './settings';

.label-multiple-options {
    margin: 10px;
}

.label-multiple-options label {
    font-weight: 700;
    font-size: 16px !important;
}

.item-multiple-options .v-label {
    font-weight: 500 !important;
    font-size: 14px !important;
}
</style>
