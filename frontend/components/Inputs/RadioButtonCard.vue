<script setup>
import { useSessionStore } from '~/stores/session.store'
const sessionStore = useSessionStore()

const props = defineProps({
    name: { type: String },
    event: { type: Function },
    columnName: { type: String, default: 'name' },
    columnValue: { type: String, default: 'id' },
    columnDesc: { type: String, default: 'desc' },
    items: { type: Array, default: [] },
    label: { type: String, default: '' },
    value: { type: Number },
    disabled: { type: Boolean, default: true },
    hint: { type: String },
    outerLabel: { type: Boolean, default: false },
})

const selected = ref(props.value)
const updateSelected = () => {
    props.event(props.name, selected.value)
}

const onClickCard = (item) => {
    selected.value = item[props.columnValue]
    props.event(props.name, selected.value)
}
</script>

<template>
    <template v-if="outerLabel">
        <p class="label-question mb-2" :style="'var(--darkText)'">{{ label }}</p>
        <p class="label-description mb-2" :style="'var(--darkText)'">{{ hint }}</p>

        <v-radio-group
            class="radio_button_card"
            inline
            :class="props.disabled ? 'text-text' : 'text-disabled'"
            v-model="selected"
            :disabled="!props.disabled"
            @update:modelValue="updateSelected"
            :density="!sessionStore.size ? 'compact' : sessionStore.size == 2 ? 'comfortable' : 'default'"
        >
            <template v-for="(item, index) of props.items" :key="index">
                <div
                    @click="() => onClickCard(item)"
                    @keydown.enter="() => onClickCard(item)"
                    class="border pa-2 mr-2 mb-2 cursor-pointer"
                    :class="
                        (props.value == 210 || props.value == 211) && props.name !== '88'
                            ? selected == item['id_alternativa_selected']
                                ? 'selected-radio radio_card '
                                : 'radio_card'
                            : selected == item[props.columnValue]
                              ? 'selected-radio radio_card '
                              : 'radio_card'
                    "
                >
                    <v-radio
                        :label="item[props.columnName]"
                        class="mr-10 align_radio"
                        :color="'c_primary'"
                        :value="
                            (props.value == 210 || props.value == 211) && props.name !== '88'
                                ? item['id_alternativa_selected']
                                : item[props.columnValue]
                        "
                    ></v-radio>
                    <v-card-text class="desc py-0 pl-10 pr-2 ma-0">{{ item[props.columnDesc] }}</v-card-text>
                </div>
            </template>
        </v-radio-group>
    </template>
    <template v-else>
        <v-radio-group
            class="radio_button_card"
            inline
            :class="props.disabled ? 'text-text' : 'text-disabled'"
            :label="props.label"
            v-model="selected"
            :disabled="!props.disabled"
            @update:modelValue="updateSelected"
            :density="!sessionStore.size ? 'compact' : sessionStore.size == 2 ? 'comfortable' : 'default'"
        >
            <template v-for="(item, index) of props.items" :key="index">
                <div
                    @click="() => onClickCard(item)"
                    @keydown.enter="() => onClickCard(item)"
                    class="border pa-2 mr-2 mb-2 cursor-pointer"
                    :class="selected == item[props.columnValue] ? 'selected-radio radio_card ' : 'radio_card'"
                >
                    <v-radio
                        :label="item[props.columnName]"
                        class="mr-10 align_radio"
                        :color="'c_primary'"
                        :value="item[props.columnValue]"
                    ></v-radio>
                    <v-card-text class="desc py-0 pl-10 pr-2 ma-0">{{ item[props.columnDesc] }}</v-card-text>
                </div>
            </template>
        </v-radio-group>
    </template>
</template>

<style lang="scss">
@use './settings';

.v-selection-control {
    align-items: flex-start;
    margin-bottom: 4px;
}

.radio_button_card .v-label {
    opacity: 1;
    font-weight: 700;
    font-size: 16px;
}

.v-selection-control .v-label {
    padding-left: 13px;
    opacity: 0.9;
    font-weight: 500;
}

.desc {
    opacity: 0.8;
    margin-top: -10px !important;
    margin-left: 2px !important;
}

.selected-radio {
    color: var(--darkText);
    border: 1px solid transparent !important;
    background-color: var(--softPrimary) !important;
}

.selected-radio:has(.v-selection-control--disabled) {
    background-color: #e0e0e0 !important;
}

.align_radio {
    label {
        margin-top: 4px;
    }
}

.radio_card {
    border-radius: 10px;
    width: 32%;
    position: relative;

    @media (max-width: 1280px) {
        width: 100%;
    }
}
</style>
