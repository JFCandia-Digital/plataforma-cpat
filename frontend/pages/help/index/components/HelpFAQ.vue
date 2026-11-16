<script setup>
import { ref } from 'vue'
import { useAsync } from '~/composables/useAsync'
import { getAllFAQService } from '~/services/help/help.service'
import { VSkeletonLoader } from 'vuetify/labs/VSkeletonLoader'

const frequentlyQuestion = ref(null)
const [loadingCreateUser, callToFetchCreateUser] = useFetchAndLoad()

onMounted(() => {
    getFrequentlyQuestion()
})

const getFrequentlyQuestion = () => {
    const fetch = async () => await callToFetchCreateUser(getAllFAQService())

    const success = (res) => {
        frequentlyQuestion.value = res.items
    }
    const failed = (err) => {
        throw new Error('ERROR: No se han podido crear el recurso: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}
</script>

<template>
    <v-container v-if="!loadingCreateUser">
        <v-expansion-panels class="panel-faq" elevation="0">
            <v-expansion-panel
                elevation="0"
                v-for="(faq, index) in frequentlyQuestion"
                :key="index"
                :title="faq.question"
                :text="faq.answer"
            />
        </v-expansion-panels>
    </v-container>

    <div class="mt-5 mx-0 px-0" v-if="loadingCreateUser">
        <v-skeleton-loader type="article"></v-skeleton-loader>
    </div>
</template>

<style lang="scss">
@use './settings';

.v-expansion-panel-title {
    background-color: var(--bgPrimary);
    min-height: 40px !important;
    color: var(--textTitle);
    font-weight: 700;
    opacity: 0.8;
    padding: 20px 10px;

    &__icon {
        font-size: 10px;
        color: var(--darkText);
    }
}

.v-container {
    padding: 16px 0;
}
</style>
