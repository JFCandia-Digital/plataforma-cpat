<script setup>
import { ref } from 'vue'
import { useAsync } from '~/composables/useAsync'
import { getMailService } from '~/services/help/getMail.service'

const data = ref(null)

const [loadingCreateUser, callToFetchCreateUser] = useFetchAndLoad()

onMounted(() => {
    getData()
})

const getData = () => {
    const fetch = async () => await callToFetchCreateUser(getMailService())
    const success = (res) => {
      
       data.value=res.items
    }
    const failed = (err) => {
        throw 'ERROR: No se han podido crear el recurso:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}


</script>

<template>
    <v-container fluid class="pa-0 rounded-0" style="margin-top: 20px" v-if="!loadingCreateUser">
        <CardsSection v-for="(item, index) in data" :key="index"  class="card-desk" variant="outlined">
            <h2 class="mt-3">{{item.title}}</h2>
            <TextsTextSection class="mt-3 mb-3">{{ item.content }}</TextsTextSection>
        </CardsSection>
    </v-container>

    <div class="mt-5 mx-0 px-0" v-if="loadingCreateUser">
            <v-skeleton-loader type="article"></v-skeleton-loader>
                                  
    </div>
</template>

<style lang="scss" scoped>
.card-desk {
    border-color: var(--primary);
    border-width: 1px 1px 1px 0px;
    border-radius: 0;
    max-width: 359px;
    position: relative;
    &::before {
        content: '';
        position: absolute;
        top: 0;
        left: 0;
        width: 10px;
        height: 100%;
        background-color: var(--primary);
        z-index: 1;
    }
}
</style>
