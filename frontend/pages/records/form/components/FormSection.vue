<script setup>
import FormQuestion from './FormQuestion.vue'
import FormButtons from './FormButtons.vue'
import { useRecordStore } from '~/stores/record.store'
import { useSessionStore } from '~/stores/session.store'

const sessionStore = useSessionStore()
const recordStore = useRecordStore()
const NivelDigitalizacion = ref(null)
const props = defineProps({
    code_institution: { type: String, required: true },
    sections: {
        type: Object,
        required: true,
        default: {
            Identificación:
                'Esta sección permite conocer aspectos generales de cada tipo de registro (procedimiento administrativo y otras tramitaciones), como su nombre, descripción, área responsable, cómo inicia y finaliza, así como el tipo de función que cumple en la institución, delimitando su alcance.',
            'Marco normativo':
                'Esta sección identifica el marco normativo y regulatorio que da origen al procedimiento administrativo y/o trámite a  caracterizar, entendiendo que éstos se desprenden del mandato y funciones establecidas para cada institución.',
            'Usuarios(as)':
                'Esta sección permite conocer aspectos claves para los(as) usuarios(as) que utilizan e interactúan con los procedimientos administrativos u otras tramitaciones, cómo si requiere pago, a quién está dirigido, o si se encuentra disponible de forma estacional. Esta sección se habilitará exclusivamente para 2 tipos de  registros: a) procedimientos administrativos de función específica y b) otras tramitaciones.',
            'Soporte electrónico':
                'Esta sección permite conocer el soporte electrónico que utiliza cada procedimiento administrativo y otras tramitaciones, el alcance de la digitalización, los canales de atención disponibles, así como el soporte utilizado por el expediente electrónico que almacena todo lo que acontece en el contexto de la tramitación',
            'Identidad digital':
                'Esta sección permite conocer las herramientas utilizadas para corroborar la identidad de los(as) solicitantes y quienes participan en la tramitación del procedimiento administrativo u otras tramitaciones, tales como el mecanismo de autenticación y la firma electrónica avanzada.',
            Notificaciones:
                'Esta sección permite conocer cómo se notifica a los(as) interesados(as) en el contexto de la tramitación del procedimiento administrativo u otras tramitaciones a caracterizar, así como también, las comunicaciones que se practican entre órganos de la administración y con los (as) interesados en este contexto.',
            'Datos y documentos ':
                'Esta sección permite conocer los datos, documentos y expedientes requeridos en el contexto de la tramitación del procedimiento administrativo u otras tramitaciones a caracterizar, y la forma en que éstos son intercambiados entre órganos de la Administración del Estado',
            'Información adicional':
                'Esta sección permite agregar de forma opcional información adicional, no contenida en las otras de preguntas de caracterización, relevante respecto al procedimiento administrativo y/o trámite caracterizado.',
        },
    },
})

const description = ref(props.sections)

watch(
    () => props.sections,
    (newValue) => {
        description.value = newValue
    }
)

const showQuestion = ({ id_pregunta, indice, seccion }) => {
    const show = !!recordStore.activeQuestions.find(
        (obj) => obj.id_pregunta == id_pregunta && obj.indice == indice && obj.seccion == recordStore.currentSection.name
    )
    return show
}

const setNivel = (d) => {
    NivelDigitalizacion.value = d
}
</script>

<template>
    <CardsSection>
        <TransitionsSlideX>
            <v-row justify="space-between">
                <v-col sm="12">
                    <v-slide-x-transition>
                        <div>
                            <TextsTitleSection>{{ recordStore.currentSection?.label }}</TextsTitleSection>
                            <TextsTextSection class="mt-1 mb-10">
                                {{ description[recordStore.currentSection?.label] }}
                            </TextsTextSection>
                            <div v-for="(question, index) of recordStore.questions" :key="index">
                                <form-question
                                    v-if="showQuestion(question)"
                                    :question="question"
                                    :code-institutions="props.code_institution"
                                    :nivel_digitalizacion="NivelDigitalizacion"
                                    @setNivel="setNivel"
                                />
                            </div>
                        </div>
                    </v-slide-x-transition>
                </v-col>
            </v-row>
            <v-row v-if="recordStore.info?.state !== 'Eliminado'" class="mt-7 mb-2 mx-0" justify="space-between">
                <form-buttons v-if="sessionStore.period?.habilitado || sessionStore.profile?.profile.profile_id == 1" />
            </v-row>
        </TransitionsSlideX>
    </CardsSection>
</template>
