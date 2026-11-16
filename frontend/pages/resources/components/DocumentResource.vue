<script setup>
import { VuePDF, usePDF } from '@tato30/vue-pdf'
import axios from 'axios'
import { Icon } from '@iconify/vue'

/** helpers */
import formatDate from '~/helpers/utils'
import { safeRichText } from '~/helpers/richText'

/** variables reactivas */
const filterText = ref('')
const pdfReferences = ref({})
const imagePreviews = ref({})
const previewFailed = ref({})
const previewLoading = ref({})
const filteredSelection = ref([])
const handleFilterItems = ref([])
const blobUrls = []

/** props */
const props = defineProps({
    resource: { type: Array },
})

// Minúsculas, sin tildes y sin etiquetas HTML, para comparar texto plano.
const normalizeText = (value) =>
    String(value || '')
        .replace(/<[^>]*>/g, ' ')
        .normalize('NFD')
        .replace(/[̀-ͯ]/g, '')
        .toLowerCase()

// Se llama desde @update:modelValue, que entrega el texto escrito; se lee filterText en vez del argumento.
const filterResources = () => {
    const list = props.resource || []
    const term = normalizeText(filterText.value).trim()
    if (!term) {
        handleFilterItems.value = [...list]
        return
    }
    handleFilterItems.value = list.filter((item) =>
        [item.title, item.doc_title, item.doc_description].some((field) => normalizeText(field).includes(term))
    )
}

const previewUrl = (item) => {
    const base = API_BASE
    if (item.url_preview) {
        return item.url_preview.startsWith('http') ? item.url_preview : `${base}${item.url_preview}`
    }
    return `${base}/contenidos/archivo/${item.id}`
}

const loadPreview = async (item) => {
    if (!item?.id) return
    if (pdfReferences.value[item.id] || imagePreviews.value[item.id] || previewFailed.value[item.id]) return
    const kind = String(item.document_type || '').toLowerCase()
    if (kind !== 'pdf' && kind !== 'png') {
        previewFailed.value[item.id] = true
        return
    }
    previewLoading.value[item.id] = true
    try {
        const { data, headers } = await axios.get(previewUrl(item), {
            responseType: 'blob',
        })
        const ctype = String(headers['content-type'] || data.type || '')
        if (!data || data.size === 0 || ctype.includes('json') || ctype.includes('html')) {
            previewFailed.value[item.id] = true
            return
        }
        if (kind === 'png' || ctype.startsWith('image/')) {
            const objectUrl = URL.createObjectURL(data)
            blobUrls.push(objectUrl)
            imagePreviews.value[item.id] = objectUrl
            return
        }
        // pdf.js with a blob: URL later fetches /<uuid> on this origin (ERR_FILE_NOT_FOUND).
        const bytes = new Uint8Array(await data.arrayBuffer())
        pdfReferences.value[item.id] = usePDF(
            { data: bytes },
            {
                onError: () => {
                    previewFailed.value[item.id] = true
                },
            }
        )
    } catch (e) {
        previewFailed.value[item.id] = true
    } finally {
        previewLoading.value[item.id] = false
    }
}

const initializePreviews = () => {
    ;(props.resource || []).forEach((item) => {
        loadPreview(item)
    })
}

const downloadDocument = async (resource) => {
    try {
        const { data, headers } = await axios.get(`${previewUrl(resource)}?download=1`, { responseType: 'blob' })
        const ctype = String(headers['content-type'] || data.type || '')
        if (!data || data.size === 0 || ctype.includes('json')) {
            return
        }
        const href = URL.createObjectURL(data)
        const link = document.createElement('a')
        const ext = String(resource.document_type || 'pdf').replace(/^\./, '')
        link.href = href
        link.download = `${resource.title || resource.doc_title || 'documento'}.${ext}`
        link.click()
        URL.revokeObjectURL(href)
    } catch (e) {
        /* el icono de ficha ya cubre el fallo de almacén */
    }
}

const previewIcon = (resource) => {
    const kind = String(resource.document_type || '').toLowerCase()
    if (kind === 'png' || kind === 'jpg' || kind === 'jpeg') return 'mdi:file-image-outline'
    return 'mdi:file-pdf-box'
}

watch(
    () => props.resource,
    (newResource) => {
        const list = newResource || []
        filterResources()
        if (list.length > 0) {
            initializePreviews()
            filteredSelection.value = [...new Set(list.map((element) => element.document_type))]
        }
    },
    { immediate: true }
)

onBeforeUnmount(() => {
    Object.values(pdfReferences.value || {}).forEach((ref) => {
        try {
            ref?.pdf?.value?.destroy?.()
        } catch {
            /* worker already gone */
        }
    })
    blobUrls.forEach((url) => URL.revokeObjectURL(url))
})
</script>

<template>
    <v-container class="pa-0 my-4">
        <!-- Buscador -->
        <v-row>
            <v-col class="py-0">
                <TextsSubtitleSection>Busca recursos </TextsSubtitleSection>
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
        <v-row align="stretch">
            <v-col sm="12" v-if="handleFilterItems.length === 0">
                <div class="m-auto">
                    <p>No hay recursos para mostrar</p>
                </div>
            </v-col>
            <v-col
                cols="12"
                sm="6"
                md="4"
                lg="3"
                class="py-0 my-5"
                v-for="(resource, index) of handleFilterItems"
                :key="resource.id || index"
            >
                <div class="resource-item h-100">
                    <VuePDF
                        v-if="pdfReferences[resource.id]?.pdf"
                        class="mb-5"
                        :pdf="pdfReferences[resource.id]?.pdf"
                        :scale="1"
                        :key="resource.id"
                    />
                    <img
                        v-else-if="imagePreviews[resource.id]"
                        class="resource-preview mb-5"
                        :src="imagePreviews[resource.id]"
                        :alt="resource.title"
                    />
                    <div v-else class="resource-preview-fallback mb-5" :class="{ 'is-loading': previewLoading[resource.id] }">
                        <Icon :icon="previewIcon(resource)" :width="64" />
                    </div>

                    <div class="resource-item-content mb-5">
                        <p class="mb-4 font-weight-medium">
                            {{ formatDate(resource.publication_date) }}
                        </p>
                        <h2 class="mb-2">{{ resource.title }}</h2>
                        <div class="document-description" v-html="safeRichText(resource.doc_description)"></div>
                    </div>

                    <v-btn class="btn-download mt-auto" color="c_primary" @click="() => downloadDocument(resource)">
                        Descargar
                    </v-btn>
                </div>
            </v-col>
        </v-row>
    </v-container>
</template>

<style lang="scss">
.textLayer {
    display: none !important;
}

.resource-item {
    position: relative;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    height: 100%;

    .resource-item-content {
        flex-grow: 1;
        overflow: hidden;
        display: flex;
        flex-direction: column;

        h2 {
            font-size: 20px;
        }

        .document-description {
            max-height: 6em;
            line-height: 1.5em;
            flex-grow: 1;
            overflow: hidden;
            text-overflow: ellipsis;

            a {
                color: #0f69c4;
            }
        }
    }

    .resource-preview,
    .resource-preview-fallback {
        height: 211px;
        max-height: 224px;
        width: 163px;
        border: 1px solid #9e9e9e;
        object-fit: cover;
        background: #f5f5f5;
    }

    .resource-preview-fallback {
        display: flex;
        align-items: center;
        justify-content: center;
        color: #0f69c4;
    }

    div {
        --scale-factor: 0 !important;

        canvas {
            height: 211px !important;
            max-height: 224px;
            width: 163px !important;
            border: 1px solid #9e9e9e;
        }
    }

    button {
        display: block;
        margin: 2% 0;
    }

    button.btn-type {
        width: 20%;
        margin: 5% 0;
    }

    button.btn-download {
        width: 50%;
    }
}

@media (max-width: 480px) {
    .resource-item div canvas,
    .resource-item .resource-preview,
    .resource-item .resource-preview-fallback {
        height: 40vh !important;
        width: 100% !important;
    }
}

@media (max-width: 768px) {
}

@media (max-width: 1024px) {
}

@media (min-width: 1024px) and (max-width: 1920px) {
}
</style>
