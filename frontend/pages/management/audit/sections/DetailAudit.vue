<script setup>
import VueJsonPretty from 'vue-json-pretty'
import 'vue-json-pretty/lib/styles.css'

import JsonExcel from 'vue-json-excel3'
import { ClickOutside } from 'vuetify/lib/directives/index.mjs'
import moment from '~/utils/customMoment'

const router = useRouter()
const props = defineProps({
    details: { type: Object },
})
const downloaddata = ref(null)
const filename = ref(null)
onMounted(() => {
    if (Array.isArray(props.details.detalle)) {
        downloaddata.value = props.details.detalle.map((item) => flattenObj(item))
    } else {
        downloaddata.value = [flattenObj(props.details.detalle)]
    }

    downloaddata.value[0].ministerio = props.details.ministerio_seguimiento
    downloaddata.value[0].oae = props.details.nombre_institucion
    downloaddata.value[0].event_date = props.details.fecha_creacion
    downloaddata.value[0].rut = props.details.usuario_id
    downloaddata.value[0].ip = props.details.direccion_ip
    downloaddata.value[0].registro_afectado = props.details.registro_afectado
    downloaddata.value[0].nombre_periodo = props.details.nombre_periodo
    downloaddata.value[0].seccion = props.details.seccion

    filename.value = props.details.seccion.replace('/', '_')
})

const discard = () => {
    router.push('/management/audit')
}
const saveData = () => {}

const json_data = [
    {
        name: 'Tony Peña',
        city: 'New York',
        country: 'United States',
        birthdate: '1978-03-15',
        phone: {
            mobile: '1-541-754-3010',
            landline: '(541) 754-3010',
        },
    },
    {
        name: 'Thessaloniki',
        city: 'Athens',
        country: 'Greece',
        birthdate: '1987-11-23',
        phone: {
            mobile: '+1 855 275 5071',
            landline: '(2741) 2621-244',
        },
    },
]

const flattenObj = (ob) => {
    let result = {}
    for (const i in ob) {
        if (typeof ob[i] === 'object' && !Array.isArray(ob[i])) {
            const temp = flattenObj(ob[i])
            for (const j in temp) {
                if (j == 'id_alternativas_escogidas') {
                    result[i + '_' + j] = temp[j].join(',')
                } else {
                    result[i + '_' + j] = temp[j]
                }
            }
        } else {
            result[i] = ob[i]
        }
    }
    return result
}
</script>

<template>
    <v-row class="mt-8">
        <v-col cols="6" class="py-0">
            <v-text-field
                class="table-search-input my-2"
                color="c_primary"
                hide-detail
                base-color="darkText"
                readonly
                rounded="false"
                density="comfortable"
                label="Ministerio de seguimiento"
                variant="outlined"
                :outlined="true"
                :value="props.details.ministerio_seguimiento"
                :model-value="props.details.ministerio_seguimiento"
            />
        </v-col>
        <v-col cols="6" class="py-0">
            <v-text-field
                class="table-search-input my-2"
                color="c_primary"
                hide-detail
                base-color="darkText"
                readonly
                rounded="false"
                density="comfortable"
                label="Nombre de la institución"
                variant="outlined"
                :outlined="true"
                :value="props.details.nombre_institucion"
                :model-value="props.details.nombre_institucion"
            />
        </v-col>
        <v-col cols="6" class="py-0">
            <v-text-field
                class="table-search-input my-2"
                color="c_primary"
                hide-detail
                base-color="darkText"
                readonly
                rounded="false"
                density="comfortable"
                label="Fecha de evento"
                variant="outlined"
                :outlined="true"
                :value="moment.utc(props.details.fecha_creacion).format('DD-MM-YYYY HH:mm')"
                :model-value="props.details.fecha_creacion"
            />
        </v-col>
        <v-col cols="6" class="py-0">
            <v-text-field
                class="table-search-input my-2"
                color="c_primary"
                hide-detail
                base-color="darkText"
                readonly
                rounded="false"
                density="comfortable"
                label="Usuario ejecutor"
                variant="outlined"
                :outlined="true"
                :value="props.details.usuario_id"
                :model-value="props.details.usuario_id"
            />
        </v-col>

        <v-col cols="6" class="py-0">
            <v-text-field
                class="table-search-input my-2"
                color="c_primary"
                hide-detail
                base-color="darkText"
                readonly
                rounded="false"
                density="comfortable"
                label="Dirección IP"
                variant="outlined"
                :outlined="true"
                :value="props.details.direccion_ip"
                :model-value="props.details.direccion_ip"
            />
        </v-col>
        <v-col cols="6" class="py-0">
            <v-text-field
                class="table-search-input my-2"
                color="c_primary"
                hide-detail
                base-color="darkText"
                readonly
                rounded="false"
                density="comfortable"
                label="Registro afectado"
                variant="outlined"
                :outlined="true"
                :value="props.details.registro_afectado"
                :model-value="props.details.registro_afectado"
            />
        </v-col>

        <v-col cols="6" class="py-0">
            <v-text-field
                class="table-search-input my-2"
                color="c_primary"
                hide-detail
                base-color="darkText"
                readonly
                rounded="false"
                density="comfortable"
                label="Periodo"
                variant="outlined"
                :outlined="true"
                :value="props.details.periodo"
                :model-value="props.details.periodo"
            />
        </v-col>
        <v-col cols="6" class="py-0">
            <v-text-field
                class="table-search-input my-2"
                color="c_primary"
                hide-detail
                base-color="darkText"
                readonly
                rounded="false"
                density="comfortable"
                label="Sección"
                variant="outlined"
                :outlined="true"
                :value="props.details.seccion"
                :model-value="props.details.seccion"
            />
        </v-col>
        <v-col cols="12" class="py-0">
            <v-col cols="12" class="py-0">
                <TextsSubtitleSection class="my-5">Detalles en JSON</TextsSubtitleSection>
            </v-col>

            <v-col cols="12" class="py-0">
                <vue-json-pretty :data="props.details.detalle" :showLineNumber="true" :showLine="false" :itemHeight="24" />
            </v-col>
        </v-col>

        <v-row justify="end">
            <v-col cols="auto" style="display: flex; gap: 8px; margin: 24px 0px 0px 0px">
                <InputsBtnSecondary :event="discard" icon="material-symbols:arrow-back"> Atras </InputsBtnSecondary>

                <JsonExcel :data="downloaddata" type="xlsx" :name="`auditoria_${filename}.xlsx`">
                    <InputsBtnPrimary :icon="'material-symbols:save-outline'" :event="saveData"> Descargar </InputsBtnPrimary>
                </JsonExcel>
            </v-col>
        </v-row>
    </v-row>
</template>
