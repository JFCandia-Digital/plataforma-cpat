<script setup>
import { useSessionStore } from '~/stores/session.store'
import { useRouter } from '#imports'
import { getNoInstitutionsService } from '~/services/users/getInstitutions.service'
import { getSeccionService } from '~/services/audit/getSeccion.service'
import TableFiltersAudit from './sections/TableFilters.vue'
import { useAlertsStore } from '~/stores/alerts.store'
const alertsStore = useAlertsStore()

const [loadingData, callToFetchData] = useFetchAndLoad()
const sessionStore = useSessionStore()
const router = useRouter()
const filterInstitution = ref(null)
const refresh = ref(1)
const fecha_inicio = ref(null)
const fecha_fin = ref(null)
const formData = ref({})
const params = ref({
    regs_pagina: 10,
    ultimo_reg: 0,
    order_by: 'id',
    order_dir: 'desc',
})
const institutionsList = ref()
const seccionList = ref()
const filterSeccion = ref()
const registro = ref()

onMounted(async () => {
    await geListInstitutions()
    await geListSeccion()
    !!sessionStore.auditfilter?.fecha_inicio
        ? (fecha_inicio.value = sessionStore.auditfilter?.fecha_inicio)
        : (fecha_inicio.value = '')
    !!sessionStore.auditfilter?.fecha_fin ? (fecha_fin.value = sessionStore.auditfilter?.fecha_fin) : (fecha_fin.value = '')
    !!sessionStore.auditfilter?.seccion
        ? (filterSeccion.value = {
              name: sessionStore.auditfilter?.seccion,
              value: sessionStore.auditfilter?.seccion,
          })
        : (filterSeccion.value = undefined)
    !!sessionStore.auditfilter?.registro ? (registro.value = sessionStore.auditfilter?.registro) : (registro.value = '')
    !!sessionStore.auditfilter?.oae_id
        ? (filterInstitution.value = sessionStore.auditfilter?.oae_id)
        : (filterInstitution.value = undefined)

    handleItems()
})

const setFormData = (name, value) => {
    if (name == 'fecha_inicio') {
        params.value.fecha_inicio = value
    } else if (name == 'fecha_fin') {
        params.value.fecha_fin = value
    } else {
        params.value[name] = value
    }
}

const geListInstitutions = () => {
    const fetch = async () => await callToFetchData(getNoInstitutionsService())
    const success = (res) => {
        const data = res.Items
        institutionsList.value = data.map(({ descripcion, id }) => ({
            name: descripcion,
            value: id,
        }))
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
    useAsync(fetch, success, failed, () => {})
}

const geListSeccion = () => {
    const fetch = async () => await callToFetchData(getSeccionService())
    const success = (res) => {
        seccionList.value = res.map(({ seccion }) => ({
            name: seccion,
            value: seccion,
        }))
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
                text: 'No se han podido obtener las secciones',
            })
        }
        throw 'ERROR: No se han podido obtener las secciones:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

const handleItems = () => {
    params.value.oae_id = filterInstitution.value?.value ? filterInstitution.value : ''
    params.value.fecha_inicio = fecha_inicio.value ? fecha_inicio.value : ''
    params.value.fecha_fin = fecha_fin.value ? fecha_fin.value : ''
    params.value.seccion = filterSeccion.value?.value ? filterSeccion.value.value : ''
    params.value.registro_afectado = registro.value ? Number(registro.value) : ''

    sessionStore.setAuditFilter(params.value)

    refresh.value++
}

const updateParams = (changes) => {
    Object.entries(changes).forEach(([key, value]) => {
        if (value === undefined) {
            delete params.value[key]
        } else {
            params.value[key] = value
        }
    })
}
</script>

<template>
    <v-container fluid class="pa-0">
        <UtilsUtilityBar :items="['Inicio', 'Auditoría']" />
        <CardsSection>
            <TransitionsSlideX>
                <v-row justify="space-between">
                    <v-col>
                        <TextsTitleSection>Auditoría </TextsTitleSection>
                        <v-row class="mt-8">
                            <v-col class="py-0" cols="12">
                                <v-autocomplete
                                    v-model="filterInstitution"
                                    :items="institutionsList"
                                    item-title="name"
                                    item-value="value"
                                    density="compact"
                                    hide-detail
                                    return-object
                                    label="Filtrar por institución"
                                    variant="outlined"
                                    menu-icon="mdi:mdi-chevron-down"
                                    clear-icon="mdi:mdi-close"
                                    :loading="loadingData"
                                    no-data-text="No hay datos disponibles"
                                    clearable="true"
                                />
                            </v-col>

                            <v-col cols="6" class="py-0">
                                <v-autocomplete
                                    v-model="filterSeccion"
                                    :items="seccionList"
                                    item-title="name"
                                    item-value="value"
                                    density="compact"
                                    hide-detail
                                    return-object
                                    label="Filtrar por sección"
                                    variant="outlined"
                                    menu-icon="mdi:mdi-chevron-down"
                                    clear-icon="mdi:mdi-close"
                                    :loading="loadingData"
                                    no-data-text="No hay datos disponibles"
                                    clearable="true"
                                />
                            </v-col>
                            <v-col cols="6" class="py-0">
                                <v-text-field
                                    class="text"
                                    :value="registro"
                                    label="Filtrar por registro afectado"
                                    variant="outlined"
                                    :density="!sessionStore.size ? 'compact' : sessionStore.size == 2 ? 'comfortable' : 'default'"
                                    v-model="registro"
                                    clear-icon="mdi:mdi-close"
                                    clearable="true"
                                    hide-details
                                ></v-text-field>
                            </v-col>

                            <v-col cols="6" class="py-0">
                                <v-text-field
                                    class="text"
                                    :value="fecha_inicio"
                                    :type="'datetime-local'"
                                    label="Fecha de inicio"
                                    variant="outlined"
                                    :density="!sessionStore.size ? 'compact' : sessionStore.size == 2 ? 'comfortable' : 'default'"
                                    v-model="fecha_inicio"
                                    clearable="true"
                                    clear-icon="mdi:mdi-close"
                                    hide-details
                                ></v-text-field>
                            </v-col>
                            <v-col cols="6" class="py-0">
                                <v-text-field
                                    class="text"
                                    :value="fecha_fin"
                                    :type="'datetime-local'"
                                    label="Fecha de fin"
                                    variant="outlined"
                                    :density="!sessionStore.size ? 'compact' : sessionStore.size == 2 ? 'comfortable' : 'default'"
                                    v-model="fecha_fin"
                                    clearable="true"
                                    clear-icon="mdi:mdi-close"
                                    hide-details
                                ></v-text-field>
                            </v-col>

                            <v-col cols="6" class="py-4">
                                <InputsBtnPrimary :event="handleItems" icon="material-symbols:manage-search">
                                    Aplicar Filtros
                                </InputsBtnPrimary>
                            </v-col>
                        </v-row>
                        <TableFiltersAudit v-if="!loadingData" :key="refresh" :params="params" @updateParams="updateParams" />

                        <v-row v-if="loadingData">
                            <v-col cols="12" class="py-0">
                                <v-progress-circular
                                    style="position: relative; left: 50%; transform: translateX(-50%); height: 300px"
                                    indeterminate
                                    color="c_primary"
                                ></v-progress-circular>
                            </v-col>
                        </v-row>
                    </v-col>
                </v-row>
            </TransitionsSlideX>
        </CardsSection>
    </v-container>
</template>
