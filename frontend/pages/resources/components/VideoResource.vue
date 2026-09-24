<script setup>
import { safeRichText } from '~/helpers/richText'

/** variables reactivas */
const filterText = ref('')
const thumbnails = ref({})
const handleFilterItems = ref([])

/** props */
const props = defineProps({
    resource: { type: Array },
})

const filterResources = () => {
    try {
        if (filterText.value) {
            const search = new RegExp(filterText.value, 'i')
            handleFilterItems.value = props.resource.filter((item) => search.test(item.title || ''))
        } else {
            handleFilterItems.value = [...props.resource]
        }
    } catch (e) {
        // console.error('Error en la expresión regular:', e)
        handleFilterItems.value = [...props.resource]
    }
}

const initializeThumbnails = async () => {
    props.resource.forEach((item) => {
        if (item.url_resource && !thumbnails.value[item.id]) {
            const getUrlId = new URL(item.url_resource)
            thumbnails.value[item.id] = `https://www.youtube.com/embed/${getUrlId.searchParams.get('v')}`
        }
    })
    // console.log(thumbnails)
}

onMounted(() => {
    filterResources()
    initializeThumbnails()
})
</script>

<template>
    <v-container class="pa-0 my-4">
        <!-- Buscador -->
        <v-row>
            <v-col class="py-0">
                <v-text-field
                    class="table-search-input mt-2 mb-5"
                    v-model="filterText"
                    @update:modelValue="filterResources"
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
            <v-col sm="5" class="py-0 my-5" v-for="(resource, index) of handleFilterItems" :key="index">
                <div class="resource-item">
                    <iframe
                        :src="thumbnails[resource.id]"
                        frameborder="0"
                        allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
                        allowfullscreen
                    ></iframe>

                    <h3 class="my-4">{{ resource.title }}</h3>
                    <p v-html="safeRichText(resource.doc_description)"></p>
                </div>
            </v-col>
        </v-row>
    </v-container>
</template>


<style lang="scss">
.resource-item {
    position: relative;

    iframe {
        width: 100%;
        height: 33vh;
    }

    p {
        line-height: 1.6;
    }
}
</style>