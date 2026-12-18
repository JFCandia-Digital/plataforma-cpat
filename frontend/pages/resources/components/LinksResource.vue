<script setup>
/** components */
import { Icon } from '@iconify/vue'
import { safeRichText } from '~/helpers/richText'

/** variables reactivas */
const filterText = ref('')
const handleFilterItems = ref([])

/** props */
const props = defineProps({
    resource: { type: Array },
})

const filterTable = () => {
    try {
        if (filterText.value) {
            const search = new RegExp(filterText.value, 'i')
            handleFilterItems.value = props.resource.filter(
                (item) => search.test(item.title || '') || search.test(item.doc_description || '')
            )
        } else {
            handleFilterItems.value = [...props.resource]
        }
    } catch (e) {
        // console.error('Error en la expresión regular:', e)
        handleFilterItems.value = [...props.resource]
    }
}

onMounted(() => {
    filterTable()
})

watch(() => props.resource, filterTable)

const onNavigate = (link) => {
    window.open(link, '_blank')
}
</script>

<template>
    <v-container class="pa-0 my-4">
        <!-- Buscador -->
        <v-row>
            <v-col class="py-0">
                <v-text-field
                    class="table-search-input mt-2 mb-5"
                    v-model="filterText"
                    @update:modelValue="filterTable"
                    color="c_primary"
                    hide-details
                    base-color="textDark"
                    clearable
                    rounded="false"
                    density="comfortable"
                    clear-icon="mdi:mdi-close"
                    append-inner-icon="mdi:mdi-magnify"
                    label="Busca por título o descripción"
                    variant="outlined"
                    :outlined="true"
                ></v-text-field>
            </v-col>
        </v-row>

        <!-- Recursos -->
        <v-row>
            <v-col sm="12" v-if="handleFilterItems.length === 0">
                <div class="m-auto">
                    <p>No hay recursos para mostrar</p>
                </div>
            </v-col>
            <v-col sm="12" class="py-0" v-for="(resource, index) of handleFilterItems" :key="resource.id || index">
                <div class="resource-link">
                    <v-card class="my-2" variant="outlined">
                        <ul>
                            <li class="d-flex align-center">
                                <v-sheet class="d-flex align-center justify-center flex-shrink-0">
                                    <Icon color="c_primary" :width="30" icon="mdi:web"></Icon>
                                </v-sheet>

                                <div class="mx-4" style="min-width: 0">
                                    <p class="font-weight-medium mb-1">{{ resource.title }}</p>
                                    <div
                                        v-if="resource.doc_description"
                                        class="document-description text-body-2"
                                        v-html="safeRichText(resource.doc_description)"
                                    ></div>
                                </div>

                                <v-btn class="ms-auto flex-shrink-0" color="c_primary" @click="onNavigate(resource.url_resource)">
                                    Abrir enlace
                                </v-btn>
                            </li>
                        </ul>
                    </v-card>
                </div>
            </v-col>
        </v-row>
    </v-container>
</template>

<style lang="scss">
.resource-link {
    .v-card {
        border: 1px solid #9e9e9e;
        ul {
            padding: 2%;

            button u {
                padding: 0px;
                box-sizing: initial;
                text-decoration: none;
            }

            li .v-sheet {
                width: 50px;
                height: 50px;
                background-color: #eee;
                border-radius: 8px;
                svg {
                    width: 90%;
                    color: #0f69c4;
                }
            }
        }
    }
}
</style>
