<script setup>
import { Icon } from '@iconify/vue'
import moment from '~/utils/customMoment'
import { useSessionStore } from '~/stores/session.store'
import { useRecordStore } from '~/stores/record.store'

const sessionStore = useSessionStore()
const recordStore = useRecordStore()
</script>

<template>
    <CardsSection class="py-3" :style="'height: 125px'">
        <v-row justify="space-between">
            <v-col class="py-0" cols="auto">
                <TextsSubtitleSection>Estado de avance del registro</TextsSubtitleSection>
            </v-col>
            <v-col class="pb-0" cols="auto">
                <Icon
                    style="margin-top: 7px"
                    :width="18 + sessionStore.size"
                    :height="18 + sessionStore.size"
                    icon="material-symbols:edit-outline"
                    :color="recordStore.answersUnsaved ? '#bbb' : 'transparent'"
                ></Icon>
            </v-col>
        </v-row>
        <v-row>
            <v-col class="pt-0">
                <div>
                    <v-progress-linear
                        class="mt-0"
                        :model-value="Number.parseInt(recordStore.getPercentAnswered)"
                        bg-color="bg-softHighlight"
                        color="c_primary"
                    ></v-progress-linear>
                </div>
            </v-col>
        </v-row>
        <v-row v-bind="tooltip" justify="space-between" class="mt-0 pt-0">
            <v-col cols="auto" class="pt-0 mt-1">
                <p class="pa-0 ma-0 text-text font-bold" :style="{ fontSize: sessionStore.size + 16 + 'px' }">0%</p>
            </v-col>
            <v-col cols="auto" class="pt-0 mt-1" v-if="recordStore.getPercentAnswered !== 'NaN'">
                <div class="percent-number">
                    {{ recordStore.getPercentAnswered + '%' }}
                </div>
            </v-col>
            <v-col cols="auto" class="pt-0 mt-1">
                <p class="pa-0 ma-0 text-text font-bold" :style="{ fontSize: sessionStore.size + 16 + 'px' }">100%</p>
            </v-col>
        </v-row>
        <v-row class="mt-0 pt-0">
            <v-col>
                <div class="inline-flex gap-10">
                    <p class="pa-0 ma-0 text-text font-bold text-14">Última actualización:</p>
                    <p class="pa-0 ma-0 text-text font-normal text-14">
                        {{ moment(recordStore.info.update_at).format('DD MMMM [del] YYYY - HH:mm') }}
                        <span v-if="recordStore.info?.modified_by">, {{ recordStore.info.modified_by }}</span>
                    </p>
                </div>
            </v-col>
        </v-row>
    </CardsSection>
</template>

<style lang="scss">
@use './settings';

.percent-number {
    display: flex;
    justify-content: center;
    margin: -2px 0 0;
    width: 60px;
    border: 1px solid var(--primary);
    padding: 2px 5px;
    border-radius: 10px;
    font-size: 14px;
    font-weight: 500;
}
</style>
