<script setup>
import { useSessionStore } from '~/stores/session.store'
import DetailAudit from "../sections/DetailAudit";
import { getDetailByIdService } from '~/services/audit/getDetailById.service'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'


const route = useRoute()
const router = useRouter()
const audit_id = ref(route.params?.audit_id)
const formData = ref()

onMounted(() => {
   getData(audit_id.value);
})
const [loadingData, callToFetchData] = useFetchAndLoad()

const getData = (id) =>{
   
  const fetch = async () => await callToFetchData(getDetailByIdService(id))
  const success = (res) => {
    
     formData.value= res[0];
  }

  const failed = (err) => {
      if (err?.response && err.response?.data) {
          Object.keys(err.response.data).map((obj) => {
              alertsStore.setAlert({
                  type: 'failed',
                  text: err.response.data[obj],
              })
          })
      } else {
          alertsStore.setAlert({
              type: 'failed',
              text: 'No se han podido obtener las instituciones',
          })
      }
      throw 'ERROR: No se han podido obtener las instituciones:: ' + err
  }
  useAsync(fetch, success, failed, () => { })

}

</script>

<template>
      <v-container fluid class="pa-0">
        <UtilsUtilityBar :items="['Inicio', 'Auditoría', 'Detalles']" />
        
        <CardsSection>
            <TransitionsSlideX>
                <v-row justify="space-between" v-if="!!formData">
                    <v-col>
                        <TextsTitleSection>Detalle de auditoría </TextsTitleSection>
                     <DetailAudit :details="formData"/>
                    </v-col>
                </v-row>
                <v-row v-if="!!!formData">
                            <v-col>
                                <v-skeleton-loader class="mt-5" type="article"></v-skeleton-loader>
                            </v-col>
                        </v-row>
            </TransitionsSlideX>
        </CardsSection>
    </v-container>
</template>

<style lang="scss">
@use './settings';
</style>
