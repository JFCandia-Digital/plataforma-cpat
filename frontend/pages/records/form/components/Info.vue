<script setup>
import { useRoute } from 'vue-router'
import { Icon } from '@iconify/vue'
import { useSessionStore } from '~~/stores/session.store'
import { useRecordStore } from '~/stores/record.store'
const sessionStore = useSessionStore()
const recordStore = useRecordStore()
const router = useRouter()

const props = defineProps({
    records: { type: Array, required: true },
})

const editTypeRecord = () => {
    recordStore.setInfo({
        ...recordStore.info,
        new_record: false,
        loading: true,
    })
    router.push('/records/type')
    sessionStore.setRoute('/records/type')
}

const getTypeRecord = () => {
    // console.log(props.records)
    const type = props.records.find((obj) => obj.id == recordStore.info.type_record)
    return type?.nombre || '--'
}

const getIdRecord = () => {
    return recordStore.info.code || null
}
</script>

<template>
    <CardsSection class="py-3 mb-0" :style="'height: auto'">
        <v-row justify="space-between">
            <v-col cols="auto" class="pt-0">
                <TextsSubtitleSection>Tipo de registro</TextsSubtitleSection>
            </v-col>
            <v-col v-show="recordStore.info?.edit_type_record" cols="auto" class="pt-0 pb-3">
                <div @click="editTypeRecord" class="cursor-pointer">
                    <Icon
                        class="text-c_primary mt-1"
                        :width="24 + sessionStore.size"
                        :height="24 + sessionStore.size"
                        icon="material-symbols:edit-outline"
                    ></Icon>
                    <v-tooltip activator="parent" location="top"> Cambiar tipo de registro </v-tooltip>
                </div>
            </v-col>
        </v-row>
        <v-row>
            <v-col md="12">
                <TextsTextSection>{{ getTypeRecord() }}</TextsTextSection>
            </v-col>
            <v-col md="12" v-if="getIdRecord()">
                <v-chip color="c_primary" variant="outlined"> Código {{ getIdRecord() }} </v-chip>
            </v-col>
        </v-row>
    </CardsSection>
</template>
