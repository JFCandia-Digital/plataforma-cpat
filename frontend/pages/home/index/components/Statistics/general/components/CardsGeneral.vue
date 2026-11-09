<template>
    <v-card
        elevation="0"
        :class="
            hasGraph
                ? 'card-content card-column d-flex justify-space-between align-center'
                : 'py-2 card-content d-flex justify-space-between align-center'
        "
    >
        <div
            :class="hasGraph ? 'd-flex flex-column align-graph' : 'd-flex flex-column align-start'"
            style="width: 80%; overflow: hidden"
        >
            <p
                :style="
                    'font-size: ' +
                    (sessionStore.size + 16) +
                    'px; font-weight: 400; color: var(--text);white-space: pre-wrap; hyphens: initial;line-height:24px'
                "
                class="pa-0 ma-0"
            >
                {{ label }}
            </p>
        </div>

        <v-progress-circular
            v-if="hasGraph"
            class="my-3"
            rotate="360"
            size="140"
            width="11"
            :model-value="props.percentage"
            color="var(--primary)"
        >
            <div class="d-flex flex-column align-center">
                <v-card-text
                    :style="'font-size: ' + (sessionStore.size + 23) + 'px; font-weight: 400; color: var(--text)'"
                    class="pa-0 ma-0"
                >
                    {{ props.percentage || 0 }}%
                </v-card-text>
                {{ props.value }}
            </div>
        </v-progress-circular>
        <v-card-text
            v-else
            :style="
                'position: absolute; right: 20px; font-size: ' +
                (sessionStore.size + 23) +
                'px; font-weight: 400; color: var(--textTitle)'
            "
            class="pa-0 ma-0"
        >
            {{ props.value || 0 }}
        </v-card-text>
    </v-card>
</template>

<script setup>
import { ref } from 'vue'
import { useSessionStore } from '~/stores/session.store'
const sessionStore = useSessionStore()

const props = defineProps({
    label: { type: String, required: true },
    value: { type: String, required: true, default: '0' },
    hasGraph: { type: Boolean, default: false },
    percentage: { type: String, default: '0' },
})
</script>

<style lang="scss" scoped>
.card-content {
    min-height: 68px !important;
    position: relative;
    border-color: var(--borderStatics) !important;
    border-top-width: 1px;
    border-right-width: 1px;
    border-bottom-width: 1px;
    border-left-width: 3px;
    border-top-left-radius: 0;
    border-bottom-left-radius: 0;
    border-top-right-radius: 10px;
    border-bottom-right-radius: 10px;
    padding: 10px 20px;
}

.align-graph {
    align-items: flex-start;
}

@media screen and (max-width: 900px) {
    .card-column {
        flex-direction: column;
        padding: 0;
    }

    .align-graph {
        align-items: center;
        text-align: center;
    }
}
</style>
