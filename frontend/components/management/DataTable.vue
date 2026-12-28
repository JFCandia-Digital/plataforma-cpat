<script setup>
import { Icon } from '@iconify/vue'
import { VDataTable } from 'vuetify/labs/VDataTable'
import { computed, ref, useSlots, watch } from 'vue'
import { useSessionStore } from '~/stores/session.store'
import { onFilterTable } from '~~/utils/table.utility'

/**
 * Tabla de gestión con buscador, contador, cabecera ordenable, paginación y loader.
 *
 * Slots:
 * - filters: filtros adicionales bajo el buscador (selects, "Filtros avanzados"…).
 * - toolbar: botones entre el buscador y la tabla.
 * - empty: contenido cuando no hay datos.
 * - item.<columna>: se reenvían tal cual a v-data-table (columnas con formato, acciones…).
 */
const props = defineProps({
    items: { type: Array, required: true },
    headers: { type: Array, required: true },
    loading: { type: Boolean, default: false },
    searchLabel: { type: String, default: 'Buscar' },
    // (items, { textFilter, selectFilters }) => items filtrados
    filterFn: { type: Function, default: onFilterTable },
    // [{ column, value }] de los filtros que maneja el padre (slot #filters)
    selectFilters: { type: Array, default: () => [] },
    // Columnas que van en headers solo para tenerlas en item.columns; no se muestran.
    hiddenColumns: { type: Array, default: () => [] },
    pageSizes: { type: Array, default: () => [10, 15, 25, 50] },
    initialItemsPerPage: { type: Number, default: 10 },
    // Orden inicial de v-data-table, p. ej. [{ key: 'last_update', order: 'desc' }]
    initialSortBy: { type: Array, default: () => [] },
})

const sessionStore = useSessionStore()
const slots = useSlots()
const itemSlots = computed(() => Object.keys(slots).filter((name) => name.startsWith('item.')))

const textFilter = ref('')
const handleItems = computed(() =>
    textFilter.value || props.selectFilters.length
        ? props.filterFn(props.items, { textFilter: textFilter.value || '', selectFilters: props.selectFilters })
        : props.items
)

// Sin datos y con slot #empty se muestra ese contenido en vez de la tabla vacía.
const showEmpty = computed(() => !props.loading && !props.items.length && !!slots.empty)

const sortBy = ref(props.initialSortBy)
const itemsPerPage = ref(props.initialItemsPerPage)
const numPage = ref(1)
const refresh = ref(0)
const pageCount = computed(() => Math.ceil(handleItems.value.length / itemsPerPage.value))
const rangeText = computed(() => {
    const total = handleItems.value.length
    const end = Math.min(numPage.value * itemsPerPage.value, total)
    return `Mostrando ${(numPage.value - 1) * itemsPerPage.value + 1} - ${end} de ${total}`
})

// Al recargar datos o filtrar se vuelve a la primera página y se redibuja la paginación.
watch(handleItems, () => {
    numPage.value = 1
    refresh.value++
})

const setItemsPerPage = (value) => {
    itemsPerPage.value = Number.parseInt(value, 10)
    numPage.value = 1
    refresh.value++
}
</script>

<template>
    <v-row>
        <v-col class="pa-0 px-3">
            <v-text-field
                class="table-search-input mt-2 mb-5"
                v-model="textFilter"
                color="c_primary"
                hide-details
                base-color="darkText"
                clearable
                rounded="false"
                density="comfortable"
                clear-icon="mdi:mdi-close"
                append-inner-icon="mdi:mdi-magnify"
                :label="searchLabel"
                variant="outlined"
                :outlined="true"
            ></v-text-field>
        </v-col>
    </v-row>
    <slot name="filters" />
    <v-row v-if="$slots.toolbar" justify="end" class="mr-0 mt-2">
        <slot name="toolbar" />
    </v-row>
    <v-row>
        <v-col>
            <p v-show="!loading && !showEmpty" style="text-align: end; padding: 0px">{{ rangeText }}</p>
        </v-col>
    </v-row>
    <v-row v-if="showEmpty" class="mb-5 mx-0">
        <slot name="empty" />
    </v-row>
    <v-row class="mt-4" v-show="!loading && !showEmpty">
        <v-col class="pa-3">
            <v-data-table
                :style="'font-size: ' + (sessionStore.size + 16) + 'px'"
                :headers="headers"
                v-model:page="numPage"
                v-model:sort-by="sortBy"
                :items="handleItems"
                color="c_primary"
                :items-per-page="itemsPerPage"
                class="elevation-0 text-text"
                no-data-text="No hay datos disponibles"
            >
                <template v-slot:headers="{ columns, isSorted, toggleSort }">
                    <tr :class="'text-white'">
                        <template v-for="column in columns" :key="column.key">
                            <td
                                v-if="!hiddenColumns.includes(column.key)"
                                :style="'background-color: var(--tableHeader) !important'"
                            >
                                <button
                                    type="button"
                                    :class="column.key == 'actions' ? ' inline-flex items-center justify-center' : ''"
                                    class="btn-reset mr-2 cursor-pointer"
                                    @click="() => toggleSort(column)"
                                >
                                    {{ column.title }}
                                </button>
                                <template v-if="isSorted(column)">
                                    <Icon icon="mi:sort"></Icon>
                                </template>
                            </td>
                        </template>
                    </tr>
                </template>

                <template v-for="name in itemSlots" :key="name" #[name]="slotProps">
                    <slot :name="name" v-bind="slotProps" />
                </template>

                <template v-for="key in hiddenColumns" :key="'hidden-' + key" #[`item.${key}`]>
                    <div class="hidden"></div>
                </template>

                <template v-slot:bottom>
                    <v-row class="mt-2">
                        <v-col></v-col>
                        <v-col cols="auto" class="inline-flex items-center gap-10" align-self="end">
                            <TextsTextSection>Mostrar</TextsTextSection>
                            <v-select
                                :model-value="itemsPerPage"
                                class="pa-2 pagination-select"
                                :items="pageSizes"
                                density="compact"
                                hide-details
                                variant="outlined"
                                no-data-text="No hay registros"
                                menu-icon="mdi:mdi-chevron-down"
                                aria-label="Cantidad de registros por página"
                                @update:model-value="setItemsPerPage"
                            ></v-select>
                            <p>{{ rangeText }}</p>
                            <v-pagination
                                v-show="handleItems.length > itemsPerPage"
                                :key="refresh"
                                class="pagination-page"
                                rounded="0"
                                density="compact"
                                v-model="numPage"
                                :length="pageCount"
                                :total-visible="7"
                            ></v-pagination>
                        </v-col>
                    </v-row>
                </template>
            </v-data-table>
        </v-col>
    </v-row>
    <v-row v-if="loading" class="mb-5 mt-7 mx-0">
        <v-col sm="12" class="border py-8 px-3" :style="'border-radius: 6px; min-height: 180px'">
            <div class="flex justify-center items-center h-100">
                <v-progress-circular indeterminate color="c_primary"></v-progress-circular>
            </div>
        </v-col>
    </v-row>
</template>

<style lang="scss">
@use './settings';

.table-search-input .v-field__outline {
    --v-field-border-width: 2px;
    --v-field-border-opacity: 1;
}

// Esquinas rectas en los campos outlined: 4 clases para superar a las reglas de Vuetify
// (p. ej. `.v-locale--is-ltr .v-field--variant-outlined .v-field__outline__start`, 3 clases).
.table-search-input .v-field.v-field--variant-outlined .v-field__outline__start,
.table-search-input .v-field.v-field--variant-outlined .v-field__outline__end,
.filter-select .v-field.v-field--variant-outlined .v-field__outline__start,
.filter-select .v-field.v-field--variant-outlined .v-field__outline__end,
.pagination-select .v-field.v-field--variant-outlined .v-field__outline__start,
.pagination-select .v-field.v-field--variant-outlined .v-field__outline__end {
    border-radius: 0;
}

.table-search-input .v-icon {
    color: var(--primary);
    opacity: 1;
}

.pagination-select .v-field__outline {
    --v-field-border-opacity: 1;
}

.pagination-page .v-pagination__item.v-pagination__item--is-active {
    background-color: var(--primary);
    color: white;
}

.pagination-page .v-pagination__item {
    color: var(--primary);
    border-bottom: 1px solid var(--primary);
}

// 3 clases: ya supera al padding de Vuetify (`.v-table > .v-table__wrapper > table > tbody > tr > td`).
.v-data-table__td.v-data-table-column--align-start:has(> .hidden) {
    padding: 0;
    margin: 0;
}

.v-table__wrapper {
    overflow: hidden;
}
</style>
