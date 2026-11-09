<script setup>
import { Icon } from '@iconify/vue'
import moment from '~/utils/customMoment'
import { useSessionStore } from '~/stores/session.store'
import ModalPeriodState from './ModalPeriodState.vue'
const sessionStore = useSessionStore()

const props = defineProps({
    useCase: { type: Object },
})
</script>

<template>
    <CardsSection>
        <TransitionsSlideX>
            <v-row>
                <v-col>
                    <!-- <TextsTitleSection>Estado de avance </TextsTitleSection> -->
                    <!-- <p v-show="sessionStore.period?.habilitado" >Fecha del periodo</p>
                    <h3 v-show="sessionStore.period?.habilitado" >
                        {{ moment(sessionStore.period?.fecha_inicio).format('DD/MM/YYYY') }} al
                        {{ moment(sessionStore.period?.fecha_fin).format('DD/MM/YYYY') }}
                    </h3> -->

                    <TextsTextSection v-show="sessionStore.period?.habilitado" class="mt-5"> Fecha del periodo </TextsTextSection>
                    <TextsBigTextSection v-show="sessionStore.period?.habilitado" class="mt-0">{{
                        customMoment.utc(sessionStore.period?.fecha_inicio).format('DD/MM/YYYY HH:mm') +
                        ' al ' +
                        customMoment.utc(sessionStore.period?.fecha_fin).format('DD/MM/YYYY HH:mm')
                    }}</TextsBigTextSection>
                    <TextsTextSection class="mt-5">Estado de la institución</TextsTextSection>
                    <div class="inline-flex items-center">
                        <div v-show="props.useCase?.state != 'Error'" class="point success"></div>
                        <div v-show="props.useCase?.state == 'Error'" class="point error"></div>
                        <TextsBigTextSection class="mt-0 ml-2">{{ props.useCase?.stateLabelHome }}</TextsBigTextSection>
                    </div>
                    <div>
                        <ModalPeriodState v-if="true" />
                    </div>

                    <div v-if="[2, 3, 8, 4].includes(sessionStore.profile.profile.profile_id)">
                        <div v-show="props.useCase?.state != 'Error'" class="alert-success mt-2 inline-flex items-center">
                            <TextsTextSection class="ml-3">
                                {{ props.useCase?.text }}
                            </TextsTextSection>
                        </div>
                        <div v-show="props.useCase?.state == 'Error'" class="alert-error mt-3 inline-flex items-center">
                            <Icon
                                style="min-width: 30px"
                                :width="sessionStore.size + 30"
                                :height="sessionStore.size + 30"
                                icon="mdi:alert-circle-outline"
                                color="var(--text)"
                            ></Icon>
                            <TextsTextSection class="ml-3">
                                {{ props.useCase?.text }}
                            </TextsTextSection>
                        </div>
                    </div>

                    <v-row class="mt-3 buttons-">
                        <v-col class="mb-0 pb-0 gap-10 inline-flex" cols="auto">
                            <InputsBtnPrimary
                                v-show="props.useCase?.showSecondaryBtn && !props.useCase?.disabledSecondaryBtn"
                                :event="props.useCase?.actionSecondaryBtn"
                            >
                                {{ props.useCase?.textSecondaryBtn }}
                            </InputsBtnPrimary>
                            <InputsBtnPrimaryDisabled
                                v-show="props.useCase?.disabledSecondaryBtn && props.useCase?.showSecondaryBtn"
                                :event="props.useCase?.actionSecondaryBtn"
                            >
                                {{ props.useCase?.textSecondaryBtn }}
                            </InputsBtnPrimaryDisabled>
                            <InputsBtnPrimary
                                v-show="props.useCase?.showPrimaryBtn && !props.useCase?.disabledPrimaryBtn"
                                :event="props.useCase?.actionPrimaryBtn"
                            >
                                {{ props.useCase?.textPrimaryBtn }}
                            </InputsBtnPrimary>
                            <InputsBtnPrimaryDisabled
                                v-show="props.useCase?.disabledPrimaryBtn && props.useCase?.showPrimaryBtn"
                                :event="props.useCase?.actionPrimaryBtn"
                            >
                                {{ props.useCase?.textPrimaryBtn }}
                            </InputsBtnPrimaryDisabled>
                        </v-col>
                    </v-row>
                </v-col>
            </v-row>
        </TransitionsSlideX>
    </CardsSection>
</template>

<style lang="scss">
@use './settings';

.buttons- {
    justify-content: end;
}

.alert-success {
    width: 100%;
    height: auto;
    border: 2px solid #2f7d33;
    border-radius: 5px;
    padding: 15px;
}
.alert-error {
    width: 100%;
    height: auto;
    border: 2px solid #ccc;
    border-radius: 5px;
    padding: 15px;
}
.point {
    width: 10px;
    height: 10px;
    border-radius: 5px;
}
.success {
    background-color: #2f7d33;
}
.error {
    background-color: #ccc;
}
.card- {
    height: 100%;
}

@media (max-width: 1340px) {
}
</style>
