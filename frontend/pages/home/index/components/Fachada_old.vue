<script setup>
//import Welcome from './Welcome.vue'
import Welcome from './Welcome.vue'
import PeriodState from './PeriodState.vue'
import { useSessionStore } from '~/stores/session.store'
import DialogHome from './DialogHome.vue'
import { useAlertsStore } from '~/stores/alerts.store'
import { useRouter } from '#imports'
import { patchPeriodsOaesDetailService } from '~/services/periods/patchPeriodsOaesDetail.service'
import { getPeriodsStatusService } from '~/services/periods/getPeriodsStatus.service'
import { getPeriodStateAdapter } from '~/adapters/periods/getPeriodState.adapter'

const props = defineProps({
    reloadPage: { type: Function },
})

const sessionStore = useSessionStore()
const alertsStore = useAlertsStore()
const router = useRouter()
const openDialog = ref(sessionStore?.period && sessionStore.period?.teamCount < 1)
const isNewCTD = () => {
    return (
        !!sessionStore.profile?.profile?.profile_id &&
        !!sessionStore.profile?.profile?.profile_id &&
        sessionStore.profile?.profile?.profile_id == 2 &&
        sessionStore?.period &&
        sessionStore.period?.teamCount < 1
    )
}

const handleDialog = (value) => {
    openDialog.value = value
}

const configPeriodState = [
    {
        profile: ['coordinador_de_transformacion_digital'],
        transactions: [true],
        case: ['autoridad_institucional'],
        states: [
            {
                state: 'En proceso',
                stateLabelHome: 'En proceso',
                showPrimaryBtn: true,
                disabledPrimaryBtn: !(sessionStore.period?.completedRecords && sessionStore.period?.completedTransactions),
                disabledPrimaryBtnFunc: () =>
                    !(sessionStore.period?.completedRecords && sessionStore.period?.completedTransactions),
                actionPrimaryBtn: () => setPeriodState('En validación por la autoridad'),
                textPrimaryBtn: 'Enviar validación',
                showSecondaryBtn: false,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: '',
                text: !(sessionStore.period?.completedRecords && sessionStore.period?.completedTransactions)
                    ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
                    : 'Puedes enviar el registro de procedimientos administrativos y tramitaciones a la autoridad institucional',
                textRender: () =>
                    !(sessionStore.period?.completedRecords && sessionStore.period?.completedTransactions)
                        ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
                        : 'Puedes enviar el registro de procedimientos administrativos y tramitaciones a la autoridad institucional',
            },
            {
                state: 'Habilitado por la DGD',
                stateLabelHome: 'En proceso',
                showPrimaryBtn: true,
                disabledPrimaryBtn: !(sessionStore.period?.completedRecords && sessionStore.period?.completedTransactions),
                disabledPrimaryBtnFunc: () =>
                    !(sessionStore.period?.completedRecords && sessionStore.period?.completedTransactions),
                actionPrimaryBtn: () => setPeriodState('En validación por la autoridad'),
                textPrimaryBtn: 'Enviar validación',
                showSecondaryBtn: false,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: '',
                text: !(sessionStore.period?.completedRecords && sessionStore.period?.completedTransactions)
                    ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
                    : 'Puedes enviar el registro de procedimientos administrativos y tramitaciones a la autoridad institucional',
                textRender: () =>
                    !(sessionStore.period?.completedRecords && sessionStore.period?.completedTransactions)
                        ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
                        : 'Puedes enviar el registro de procedimientos administrativos y tramitaciones a la autoridad institucional',
            },
            {
                state: 'En validación por la autoridad',
                stateLabelHome: 'En proceso',
                showPrimaryBtn: false,
                disabledPrimaryBtn: false,
                disabledPrimaryBtnFunc: null,
                actionPrimaryBtn: () => {},
                textPrimaryBtn: '',
                showSecondaryBtn: false,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: '',
                text: 'El registro se encuentra en validación por la autoridad institucional',
                textRender: () => '',
            },
            {
                state: 'Aprobado por la autoridad',
                stateLabelHome: 'Registro formalizado',
                showPrimaryBtn: false,
                disabledPrimaryBtn: false,
                disabledPrimaryBtnFunc: null,
                actionPrimaryBtn: () => {},
                textPrimaryBtn: '',
                showSecondaryBtn: false,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: '',
                text: 'El registro fue formalizado por la autoridad institucional',
                textRender: () => '',
            },
            {
                state: 'Rechazado por la autoridad',
                stateLabelHome: 'En proceso',
                showPrimaryBtn: true,
                disabledPrimaryBtn: !(sessionStore.period?.completedRecords && sessionStore.period?.completedTransactions),
                disabledPrimaryBtnFunc: () =>
                    !(sessionStore.period?.completedRecords && sessionStore.period?.completedTransactions),
                actionPrimaryBtn: () => setPeriodState('En validación por la autoridad'),
                textPrimaryBtn: 'Enviar validación',
                showSecondaryBtn: false,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: '',
                text: 'La autoridad institucional ha rechazado el registro, puedes revisarlo y volver a enviarlo a validación',
                textRender: () => '',
            },
            {
                state: 'Cerrado por la DGD',
                stateLabelHome: 'Registro formalizado',
                showPrimaryBtn: false,
                disabledPrimaryBtn: false,
                disabledPrimaryBtnFunc: null,
                actionPrimaryBtn: () => {},
                textPrimaryBtn: '',
                showSecondaryBtn: false,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: '',
                text: 'El registro fue formalizado por la autoridad institucional',
                textRender: () => '',
            },
        ],
    },
    {
        profile: ['autoridad_institucional'],
        transactions: [true],
        case: ['autoridad_institucional'],
        states: [
            {
                state: 'En proceso',
                stateLabelHome: 'En proceso',
                showPrimaryBtn: true,
                disabledPrimaryBtn: true,
                disabledPrimaryBtnFunc: null,
                actionPrimaryBtn: () => {},
                textPrimaryBtn: 'Formalizar registro CPAT',
                showSecondaryBtn: true,
                disabledSecondaryBtn: true,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: 'Rechazar registro CPAT',
                text: !(sessionStore.period?.completedRecords && sessionStore.period?.completedTransactions)
                    ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
                    : 'El CTD puede enviar el registro de procedimientos administrativos y tramitaciones a la autoridad institucional',
                textRender: () =>
                    !(sessionStore.period?.completedRecords && sessionStore.period?.completedTransactions)
                        ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
                        : 'El CTD puede enviar el registro de procedimientos administrativos y tramitaciones a la autoridad institucional',
            },
            {
                state: 'Habilitado por la DGD',
                stateLabelHome: 'En proceso',
                showPrimaryBtn: true,
                disabledPrimaryBtn: true,
                disabledPrimaryBtnFunc: null,
                actionPrimaryBtn: () => {},
                textPrimaryBtn: 'Formalizar registro CPAT',
                showSecondaryBtn: true,
                disabledSecondaryBtn: true,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: 'Rechazar registro CPAT',
                text: !(sessionStore.period?.completedRecords && sessionStore.period?.completedTransactions)
                    ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
                    : 'El CTD puede enviar el registro de procedimientos administrativos y tramitaciones a la autoridad institucional',
                textRender: () =>
                    !(sessionStore.period?.completedRecords && sessionStore.period?.completedTransactions)
                        ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
                        : 'El CTD puede enviar el registro de procedimientos administrativos y tramitaciones a la autoridad institucional',
            },
            {
                state: 'En validación por la autoridad',
                stateLabelHome: 'En proceso',
                showPrimaryBtn: true,
                disabledPrimaryBtn: !sessionStore.period?.completedRecords,
                disabledPrimaryBtnFunc: () => !sessionStore.period?.completedRecords,
                actionPrimaryBtn: () => setPeriodState('Aprobado por la autoridad'),
                textPrimaryBtn: 'Formalizar registro CPAT',
                showSecondaryBtn: true,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => setPeriodState('Rechazado por la autoridad'),
                textSecondaryBtn: 'Rechazar registro CPAT',
                text: 'Puedes formalizar o rechazar el registro de tu institución',
                textRender: () => '',
            },
            {
                state: 'Aprobado por la autoridad',
                stateLabelHome: 'Registro formalizado',
                showPrimaryBtn: false,
                disabledPrimaryBtn: false,
                disabledPrimaryBtnFunc: null,
                actionPrimaryBtn: () => {},
                textPrimaryBtn: '',
                showSecondaryBtn: false,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: '',
                text: 'El registro fue formalizado por la autoridad institucional',
                textRender: () => '',
            },
            {
                state: 'Rechazado por la autoridad',
                stateLabelHome: 'En proceso',
                showPrimaryBtn: true,
                disabledPrimaryBtn: true,
                disabledPrimaryBtnFunc: null,
                actionPrimaryBtn: () => {},
                textPrimaryBtn: 'Formalizar registro CPAT',
                showSecondaryBtn: true,
                disabledSecondaryBtn: true,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: 'Rechazar registro CPAT',
                text: 'La autoridad institucional ha rechazado el registro, el CTD podrá enviarte nuevamente el registro',
                textRender: () => '',
            },
            {
                state: 'Cerrado por la DGD',
                stateLabelHome: 'Registro formalizado',
                showPrimaryBtn: false,
                disabledPrimaryBtn: false,
                disabledPrimaryBtnFunc: null,
                actionPrimaryBtn: () => {},
                textPrimaryBtn: '',
                showSecondaryBtn: false,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: '',
                text: 'El registro fue formalizado por la autoridad institucional',
                textRender: () => '',
            },
        ],
    },
    // {
    //     profile: 'editor invitado_institucional',
    //     transactions: true,
    //     case: 'autoridad_institucional',
    //     states: [
    //         {
    //             state: 'En proceso',
    //             stateLabelHome: 'En proceso',
    //             showPrimaryBtn: false,
    //             disabledPrimaryBtn: false,
    //             disabledPrimaryBtnFunc: null,
    //             actionPrimaryBtn: () => {},
    //             textPrimaryBtn: '',
    //             showSecondaryBtn: false,
    //             disabledSecondaryBtn: false,
    //             actionSecondaryBtn: () => {},
    //             textSecondaryBtn: '',
    //             text: !(sessionStore.period?.completedRecords && sessionStore.period?.completedTransactions)
    //                 ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
    //                 : 'El CTD puede enviar el registro de procedimientos administrativos y tramitaciones a la autoridad institucional',
    //             textRender: () =>
    //                 !(sessionStore.period?.completedRecords && sessionStore.period?.completedTransactions)
    //                     ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
    //                     : 'El CTD puede enviar el registro de procedimientos administrativos y tramitaciones a la autoridad institucional',
    //         },
    //         {
    //             state: 'Habilitado por la DGD',
    //             stateLabelHome: 'En proceso',
    //             showPrimaryBtn: false,
    //             disabledPrimaryBtn: false,
    //             disabledPrimaryBtnFunc: null,
    //             actionPrimaryBtn: () => {},
    //             textPrimaryBtn: '',
    //             showSecondaryBtn: false,
    //             disabledSecondaryBtn: false,
    //             actionSecondaryBtn: () => {},
    //             textSecondaryBtn: '',
    //             text: !(sessionStore.period?.completedRecords && sessionStore.period?.completedTransactions)
    //                 ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
    //                 : 'El CTD puede enviar el registro de procedimientos administrativos y tramitaciones a la autoridad institucional',
    //             textRender: () =>
    //                 !(sessionStore.period?.completedRecords && sessionStore.period?.completedTransactions)
    //                     ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
    //                     : 'El CTD puede enviar el registro de procedimientos administrativos y tramitaciones a la autoridad institucional',
    //         },
    //         {
    //             state: 'En validación por la autoridad',
    //             stateLabelHome: 'En validación por la autoridad',
    //             showPrimaryBtn: false,
    //             disabledPrimaryBtn: false,
    //             disabledPrimaryBtnFunc: null,
    //             actionPrimaryBtn: () => {},
    //             textPrimaryBtn: '',
    //             showSecondaryBtn: false,
    //             disabledSecondaryBtn: false,
    //             actionSecondaryBtn: () => {},
    //             textSecondaryBtn: '',
    //             text: 'El registro se encuentra en validación por la autoridad institucional',
    //             textRender: () => '',
    //         },
    //         {
    //             state: 'Aprobado por la autoridad',
    //             stateLabelHome: 'Registro formalizado',
    //             showPrimaryBtn: false,
    //             disabledPrimaryBtn: false,
    //             disabledPrimaryBtnFunc: null,
    //             actionPrimaryBtn: () => {},
    //             textPrimaryBtn: '',
    //             showSecondaryBtn: false,
    //             disabledSecondaryBtn: false,
    //             actionSecondaryBtn: () => {},
    //             textSecondaryBtn: '',
    //             text: 'El registro fue formalizado por la autoridad institucional',
    //             textRender: () => '',
    //         },
    //         {
    //             state: 'Rechazado por la autoridad',
    //             stateLabelHome: 'En proceso',
    //             showPrimaryBtn: false,
    //             disabledPrimaryBtn: false,
    //             disabledPrimaryBtnFunc: null,
    //             actionPrimaryBtn: () => {},
    //             textPrimaryBtn: '',
    //             showSecondaryBtn: false,
    //             disabledSecondaryBtn: false,
    //             actionSecondaryBtn: () => {},
    //             textSecondaryBtn: '',
    //             text: 'La autoridad institucional ha rechazado el registro, puedes revisarlo y volver a enviarlo a validación',
    //             textRender: () => '',
    //         },
    //         {
    //             state: 'Cerrado por la DGD',
    //             stateLabelHome: 'Registro formalizado',
    //             showPrimaryBtn: false,
    //             disabledPrimaryBtn: false,
    //             disabledPrimaryBtnFunc: null,
    //             actionPrimaryBtn: () => {},
    //             textPrimaryBtn: '',
    //             showSecondaryBtn: false,
    //             disabledSecondaryBtn: false,
    //             actionSecondaryBtn: () => {},
    //             textSecondaryBtn: '',
    //             text: 'El registro fue formalizado por la autoridad institucional',
    //             textRender: () => '',
    //         },
    //     ],
    // },
    {
        profile: ['coordinador_de_transformacion_digital'],
        transactions: [false],
        case: ['autoridad_institucional'],
        states: [
            {
                state: 'En proceso',
                stateLabelHome: 'En proceso',
                showPrimaryBtn: true,
                disabledPrimaryBtn: !sessionStore.period?.completedRecords,
                disabledPrimaryBtnFunc: () => !sessionStore.period?.completedRecords,
                actionPrimaryBtn: () => setPeriodState('En validación por la autoridad'),
                textPrimaryBtn: 'Enviar validación',
                showSecondaryBtn: false,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: '',
                text: !sessionStore.period?.completedRecords
                    ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
                    : 'Puedes enviar el registro de procedimientos administrativos y tramitaciones a la autoridad institucional',
                textRender: () =>
                    !sessionStore.period?.completedRecords
                        ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
                        : 'Puedes enviar el registro de procedimientos administrativos y tramitaciones a la autoridad institucional',
            },
            {
                state: 'Habilitado por la DGD',
                stateLabelHome: 'En proceso',
                showPrimaryBtn: true,
                disabledPrimaryBtn: !sessionStore.period?.completedRecords,
                disabledPrimaryBtnFunc: () => !sessionStore.period?.completedRecords,
                actionPrimaryBtn: () => setPeriodState('En validación por la autoridad'),
                textPrimaryBtn: 'Enviar validación',
                showSecondaryBtn: false,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: '',
                text: !sessionStore.period?.completedRecords
                    ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
                    : 'Puedes enviar el registro de procedimientos administrativos y tramitaciones a la autoridad institucional',
                textRender: () =>
                    !sessionStore.period?.completedRecords
                        ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
                        : 'Puedes enviar el registro de procedimientos administrativos y tramitaciones a la autoridad institucional',
            },
            {
                state: 'En validación por la autoridad',
                stateLabelHome: 'En validación por la autoridad',
                showPrimaryBtn: false,
                disabledPrimaryBtn: false,
                disabledPrimaryBtnFunc: null,
                actionPrimaryBtn: () => {},
                textPrimaryBtn: '',
                showSecondaryBtn: false,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: '',
                text: 'El registro se encuentra en validación por la autoridad institucional',
                textRender: () => '',
            },
            {
                state: 'Aprobado por la autoridad',
                stateLabelHome: 'Registro formalizado',
                showPrimaryBtn: false,
                disabledPrimaryBtn: false,
                disabledPrimaryBtnFunc: null,
                actionPrimaryBtn: () => {},
                textPrimaryBtn: '',
                showSecondaryBtn: false,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: '',
                text: 'El registro fue formalizado por la autoridad institucional',
                textRender: () => '',
            },
            {
                state: 'Rechazado por la autoridad',
                stateLabelHome: 'Rechazado por la autoridad',
                showPrimaryBtn: true,
                disabledPrimaryBtn: !sessionStore.period?.completedRecords,
                disabledPrimaryBtnFunc: () => !sessionStore.period?.completedRecords,
                actionPrimaryBtn: () => setPeriodState('En validación por la autoridad'),
                textPrimaryBtn: 'Enviar validación',
                showSecondaryBtn: false,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: '',
                text: 'La autoridad institucional ha rechazado el registro, puedes revisarlo y volver a enviarlo a validación',
                textRender: () => '',
            },
            {
                state: 'Cerrado por la DGD',
                stateLabelHome: 'Registro formalizado',
                showPrimaryBtn: false,
                disabledPrimaryBtn: false,
                disabledPrimaryBtnFunc: null,
                actionPrimaryBtn: () => {},
                textPrimaryBtn: '',
                showSecondaryBtn: false,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: '',
                text: 'El registro fue formalizado por la autoridad institucional',
                textRender: () => '',
            },
        ],
    },
    {
        profile: ['autoridad_institucional'],
        transactions: [false],
        case: ['autoridad_institucional'],
        states: [
            {
                state: 'En proceso',
                stateLabelHome: 'En proceso',
                showPrimaryBtn: true,
                disabledPrimaryBtn: true,
                disabledPrimaryBtnFunc: null,
                actionPrimaryBtn: () => {},
                textPrimaryBtn: 'Formalizar registro CPAT',
                showSecondaryBtn: true,
                disabledSecondaryBtn: true,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: 'Rechazar registro CPAT',
                text: !sessionStore.period?.completedRecords
                    ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
                    : 'El CTD puede enviar el registro de procedimientos administrativos y tramitaciones a la autoridad institucional',
                textRender: () =>
                    !sessionStore.period?.completedRecords
                        ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
                        : 'El CTD puede enviar el registro de procedimientos administrativos y tramitaciones a la autoridad institucional',
            },
            {
                state: 'Habilitado por la DGD',
                stateLabelHome: 'En proceso',
                showPrimaryBtn: true,
                disabledPrimaryBtn: true,
                disabledPrimaryBtnFunc: null,
                actionPrimaryBtn: () => {},
                textPrimaryBtn: 'Formalizar registro CPAT',
                showSecondaryBtn: true,
                disabledSecondaryBtn: true,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: 'Rechazar registro CPAT',
                text: !sessionStore.period?.completedRecords
                    ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
                    : 'El CTD puede enviar el registro de procedimientos administrativos y tramitaciones a la autoridad institucional',
                textRender: () =>
                    !sessionStore.period?.completedRecords
                        ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
                        : 'El CTD puede enviar el registro de procedimientos administrativos y tramitaciones a la autoridad institucional',
            },
            {
                state: 'En validación por la autoridad',
                stateLabelHome: 'En proceso',
                showPrimaryBtn: true,
                disabledPrimaryBtn: !sessionStore.period?.completedRecords,
                disabledPrimaryBtnFunc: () => !sessionStore.period?.completedRecords,
                actionPrimaryBtn: () => setPeriodState('Aprobado por la autoridad'),
                textPrimaryBtn: 'Formalizar registro CPAT',
                showSecondaryBtn: true,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => setPeriodState('Rechazado por la autoridad'),
                textSecondaryBtn: 'Rechazar registro CPAT',
                text: 'Puedes formalizar o rechazar el registro de tu institución',
                textRender: () => '',
            },
            {
                state: 'Aprobado por la autoridad',
                stateLabelHome: 'Registro formalizado',
                showPrimaryBtn: false,
                disabledPrimaryBtn: false,
                disabledPrimaryBtnFunc: null,
                actionPrimaryBtn: () => {},
                textPrimaryBtn: '',
                showSecondaryBtn: false,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: '',
                text: 'El registro fue formalizado por la autoridad institucional',
                textRender: () => '',
            },
            {
                state: 'Rechazado por la autoridad',
                stateLabelHome: 'Rechazado por la autoridad',
                showPrimaryBtn: false,
                disabledPrimaryBtn: false,
                disabledPrimaryBtnFunc: null,
                actionPrimaryBtn: () => {},
                textPrimaryBtn: '',
                showSecondaryBtn: false,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: '',
                text: 'La autoridad institucional ha rechazado el registro, el CTD podrá enviarte nuevamente el registro',
                textRender: () => '',
            },
            {
                state: 'Cerrado por la DGD',
                stateLabelHome: 'Registro formalizado',
                showPrimaryBtn: false,
                disabledPrimaryBtn: false,
                disabledPrimaryBtnFunc: null,
                actionPrimaryBtn: () => {},
                textPrimaryBtn: '',
                showSecondaryBtn: false,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: '',
                text: 'El registro fue formalizado por la autoridad institucional',
                textRender: () => '',
            },
        ],
    },
    // {
    //     profile: 'editor invitado_institucional',
    //     transactions: false,
    //     case: 'autoridad_institucional',
    //     states: [
    //         {
    //             state: 'En proceso',
    //             stateLabelHome: 'En proceso',
    //             showPrimaryBtn: false,
    //             disabledPrimaryBtn: false,
    //             disabledPrimaryBtnFunc: null,
    //             actionPrimaryBtn: () => {},
    //             textPrimaryBtn: '',
    //             showSecondaryBtn: false,
    //             disabledSecondaryBtn: false,
    //             actionSecondaryBtn: () => {},
    //             textSecondaryBtn: '',
    //             text: !sessionStore.period?.completedRecords
    //                 ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
    //                 : 'El CTD puede enviar el registro de procedimientos administrativos y tramitaciones a la autoridad institucional',
    //             textRender: () =>
    //                 !sessionStore.period?.completedRecords
    //                     ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
    //                     : 'El CTD puede enviar el registro de procedimientos administrativos y tramitaciones a la autoridad institucional',
    //         },
    //         {
    //             state: 'Habilitado por la DGD',
    //             stateLabelHome: 'En proceso',
    //             showPrimaryBtn: false,
    //             disabledPrimaryBtn: false,
    //             disabledPrimaryBtnFunc: null,
    //             actionPrimaryBtn: () => {},
    //             textPrimaryBtn: '',
    //             showSecondaryBtn: false,
    //             disabledSecondaryBtn: false,
    //             actionSecondaryBtn: () => {},
    //             textSecondaryBtn: '',
    //             text: !sessionStore.period?.completedRecords
    //                 ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
    //                 : 'El CTD puede enviar el registro de procedimientos administrativos y tramitaciones a la autoridad institucional',
    //             textRender: () =>
    //                 !sessionStore.period?.completedRecords
    //                     ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
    //                     : 'El CTD puede enviar el registro de procedimientos administrativos y tramitaciones a la autoridad institucional',
    //         },
    //         {
    //             state: 'En validación por la autoridad',
    //             stateLabelHome: 'En validación por la autoridad',
    //             showPrimaryBtn: false,
    //             disabledPrimaryBtn: false,
    //             disabledPrimaryBtnFunc: null,
    //             actionPrimaryBtn: () => {},
    //             textPrimaryBtn: '',
    //             showSecondaryBtn: false,
    //             disabledSecondaryBtn: false,
    //             actionSecondaryBtn: () => {},
    //             textSecondaryBtn: '',
    //             text: 'El registro se encuentra en validación por la autoridad institucional',
    //             textRender: () => '',
    //         },
    //         {
    //             state: 'Aprobado por la autoridad',
    //             stateLabelHome: 'Registro formalizado',
    //             showPrimaryBtn: false,
    //             disabledPrimaryBtn: false,
    //             disabledPrimaryBtnFunc: null,
    //             actionPrimaryBtn: () => {},
    //             textPrimaryBtn: '',
    //             showSecondaryBtn: false,
    //             disabledSecondaryBtn: false,
    //             actionSecondaryBtn: () => {},
    //             textSecondaryBtn: '',
    //             text: 'El registro fue formalizado por la autoridad institucional',
    //             textRender: () => '',
    //         },
    //         {
    //             state: 'Rechazado por la autoridad',
    //             stateLabelHome: 'En proceso',
    //             showPrimaryBtn: false,
    //             disabledPrimaryBtn: false,
    //             disabledPrimaryBtnFunc: null,
    //             actionPrimaryBtn: () => {},
    //             textPrimaryBtn: '',
    //             showSecondaryBtn: false,
    //             disabledSecondaryBtn: false,
    //             actionSecondaryBtn: () => {},
    //             textSecondaryBtn: '',
    //             text: 'La autoridad institucional ha rechazado el registro, puedes revisarlo y volver a enviarlo a validación',
    //             textRender: () => '',
    //         },
    //         {
    //             state: 'Cerrado por la DGD',
    //             stateLabelHome: 'Registro formalizado',
    //             showPrimaryBtn: false,
    //             disabledPrimaryBtn: false,
    //             disabledPrimaryBtnFunc: null,
    //             actionPrimaryBtn: () => {},
    //             textPrimaryBtn: '',
    //             showSecondaryBtn: false,
    //             disabledSecondaryBtn: false,
    //             actionSecondaryBtn: () => {},
    //             textSecondaryBtn: '',
    //             text: 'El registro fue formalizado por la autoridad institucional',
    //             textRender: () => '',
    //         },
    //     ],
    // },
    {
        profile: ['coordinador_de_transformacion_digital'],
        transactions: [true],
        case: ['coordinador_de_transformacion_digital'],
        states: [
            {
                state: 'En proceso',
                stateLabelHome: 'En proceso',
                showPrimaryBtn: true,
                disabledPrimaryBtn: !(sessionStore.period?.completedRecords && sessionStore.period?.completedTransactions),
                disabledPrimaryBtnFunc: () =>
                    !(sessionStore.period?.completedRecords && sessionStore.period?.completedTransactions),
                actionPrimaryBtn: () => setPeriodState('Enviado por el CTD'),
                textPrimaryBtn: 'Enviar actualización',
                showSecondaryBtn: false,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: '',
                text: !(sessionStore.period?.completedRecords && sessionStore.period?.completedTransactions)
                    ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
                    : 'Puedes formalizar el registro de procedimientos administrativos y tramitaciones',
                textRender: () =>
                    !(sessionStore.period?.completedRecords && sessionStore.period?.completedTransactions)
                        ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
                        : 'Puedes formalizar el registro de procedimientos administrativos y tramitaciones',
            },
            {
                state: 'Habilitado por la DGD',
                stateLabelHome: 'En proceso',
                showPrimaryBtn: true,
                disabledPrimaryBtn: !(sessionStore.period?.completedRecords && sessionStore.period?.completedTransactions),
                disabledPrimaryBtnFunc: () =>
                    !(sessionStore.period?.completedRecords && sessionStore.period?.completedTransactions),
                actionPrimaryBtn: () => setPeriodState('Enviado por el CTD'),
                textPrimaryBtn: 'Enviar actualización',
                showSecondaryBtn: false,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: '',
                text: !(sessionStore.period?.completedRecords && sessionStore.period?.completedTransactions)
                    ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
                    : 'Puedes formalizar el registro de procedimientos administrativos y tramitaciones',
                textRender: () =>
                    !(sessionStore.period?.completedRecords && sessionStore.period?.completedTransactions)
                        ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
                        : 'Puedes formalizar el registro de procedimientos administrativos y tramitaciones',
            },
            {
                state: 'Enviado por el CTD',
                stateLabelHome: 'Registro formalizado',
                showPrimaryBtn: false,
                disabledPrimaryBtn: false,
                disabledPrimaryBtnFunc: null,
                actionPrimaryBtn: () => {},
                textPrimaryBtn: '',
                showSecondaryBtn: false,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: '',
                text: 'El registro fue formalizado por tu institución',
                textRender: () => '',
            },
            {
                state: 'Cerrado por la DGD',
                stateLabelHome: 'Registro formalizado',
                showPrimaryBtn: false,
                disabledPrimaryBtn: false,
                disabledPrimaryBtnFunc: null,
                actionPrimaryBtn: () => {},
                textPrimaryBtn: '',
                showSecondaryBtn: false,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: '',
                text: 'El registro fue formalizado por tu institución',
                textRender: () => '',
            },
        ],
    },
    {
        profile: ['autoridad_institucional'],
        transactions: [true],
        case: ['coordinador_de_transformacion_digital'],
        states: [
            {
                state: 'En proceso',
                stateLabelHome: 'En proceso',
                showPrimaryBtn: false,
                disabledPrimaryBtn: false,
                disabledPrimaryBtnFunc: null,
                actionPrimaryBtn: () => {},
                textPrimaryBtn: '',
                showSecondaryBtn: false,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: '',
                text: !(sessionStore.period?.completedRecords && sessionStore.period?.completedTransactions)
                    ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
                    : 'El CTD puede formalizar el registro de procedimientos administrativos y tramitaciones',
                textRender: () =>
                    !(sessionStore.period?.completedRecords && sessionStore.period?.completedTransactions)
                        ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
                        : 'El CTD puede formalizar el registro de procedimientos administrativos y tramitaciones',
            },
            {
                state: 'Enviado por el CTD',
                stateLabelHome: 'Enviado por el CTD',
                showPrimaryBtn: false,
                disabledPrimaryBtn: false,
                disabledPrimaryBtnFunc: null,
                actionPrimaryBtn: () => {},
                textPrimaryBtn: '',
                showSecondaryBtn: false,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: '',
                text: 'El registro fue formalizado por tu institución',
                textRender: () => '',
            },
            {
                state: 'En validación por la autoridad',
                stateLabelHome: 'En proceso',
                showPrimaryBtn: false,
                disabledPrimaryBtn: false,
                disabledPrimaryBtnFunc: null,
                actionPrimaryBtn: () => {},
                textPrimaryBtn: '',
                showSecondaryBtn: false,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: '',
                text: 'El registro se encuentra en validación por la autoridad institucional',
                textRender: () => '',
            },
            {
                state: 'Aprobado por la autoridad',
                stateLabelHome: 'Registro formalizado',
                showPrimaryBtn: false,
                disabledPrimaryBtn: false,
                disabledPrimaryBtnFunc: null,
                actionPrimaryBtn: () => {},
                textPrimaryBtn: '',
                showSecondaryBtn: false,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: '',
                text: 'El registro fue formalizado por la autoridad institucional',
                textRender: () => '',
            },
            {
                state: 'Rechazado por la autoridad',
                stateLabelHome: 'En proceso',
                showPrimaryBtn: true,
                disabledPrimaryBtn: !(sessionStore.period?.completedRecords && sessionStore.period?.completedTransactions),
                disabledPrimaryBtnFunc: () =>
                    !(sessionStore.period?.completedRecords && sessionStore.period?.completedTransactions),
                actionPrimaryBtn: () => setPeriodState('En validación por la autoridad'),
                textPrimaryBtn: 'Enviar validación',
                showSecondaryBtn: false,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: '',
                text: 'La autoridad institucional ha rechazado el registro, puedes revisarlo y volver a enviarlo a validación',
                textRender: () => '',
            },
            {
                state: 'Cerrado por la DGD',
                stateLabelHome: 'Registro formalizado',
                showPrimaryBtn: false,
                disabledPrimaryBtn: false,
                disabledPrimaryBtnFunc: null,
                actionPrimaryBtn: () => {},
                textPrimaryBtn: '',
                showSecondaryBtn: false,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: '',
                text: 'El registro fue formalizado por la autoridad institucional',
                textRender: () => '',
            },
            {
                state: 'Habilitado por la DGD',
                stateLabelHome: 'En proceso',
                showPrimaryBtn: false,
                disabledPrimaryBtn: false,
                disabledPrimaryBtnFunc: null,
                actionPrimaryBtn: () => {},
                textPrimaryBtn: '',
                showSecondaryBtn: false,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: '',
                text: !(sessionStore.period?.completedRecords && sessionStore.period?.completedTransactions)
                    ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
                    : 'El CTD puede formalizar el registro de procedimientos administrativos y tramitaciones',
                textRender: () =>
                    !(sessionStore.period?.completedRecords && sessionStore.period?.completedTransactions)
                        ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
                        : 'El CTD puede formalizar el registro de procedimientos administrativos y tramitaciones',
            },
        ],
    },
    // {
    //     profile: 'editor invitado_institucional',
    //     transactions: true,
    //     case: 'coordinador_de_transformacion_digital',
    //     states: [
    //         {
    //             state: 'En proceso',
    //             stateLabelHome: 'En proceso',
    //             showPrimaryBtn: false,
    //             disabledPrimaryBtn: false,
    //             disabledPrimaryBtnFunc: null,
    //             actionPrimaryBtn: () => {},
    //             textPrimaryBtn: '',
    //             showSecondaryBtn: false,
    //             disabledSecondaryBtn: false,
    //             actionSecondaryBtn: () => {},
    //             textSecondaryBtn: '',
    //             text: !(sessionStore.period?.completedRecords && sessionStore.period?.completedTransactions)
    //                 ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
    //                 : 'El CTD puede formalizar el registro de procedimientos administrativos y tramitaciones',
    //             textRender: () =>
    //                 !(sessionStore.period?.completedRecords && sessionStore.period?.completedTransactions)
    //                     ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
    //                     : 'El CTD puede formalizar el registro de procedimientos administrativos y tramitaciones',
    //         },
    //         {
    //             state: 'Habilitado por la DGD',
    //             stateLabelHome: 'En proceso',
    //             showPrimaryBtn: false,
    //             disabledPrimaryBtn: false,
    //             disabledPrimaryBtnFunc: null,
    //             actionPrimaryBtn: () => {},
    //             textPrimaryBtn: '',
    //             showSecondaryBtn: false,
    //             disabledSecondaryBtn: false,
    //             actionSecondaryBtn: () => {},
    //             textSecondaryBtn: '',
    //             text: !(sessionStore.period?.completedRecords && sessionStore.period?.completedTransactions)
    //                 ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
    //                 : 'El CTD puede formalizar el registro de procedimientos administrativos y tramitaciones',
    //             textRender: () =>
    //                 !(sessionStore.period?.completedRecords && sessionStore.period?.completedTransactions)
    //                     ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
    //                     : 'El CTD puede formalizar el registro de procedimientos administrativos y tramitaciones',
    //         },
    //         {
    //             state: 'Enviado por el CTD',
    //             stateLabelHome: 'Enviado por el CTD',
    //             showPrimaryBtn: false,
    //             disabledPrimaryBtn: false,
    //             disabledPrimaryBtnFunc: null,
    //             actionPrimaryBtn: () => {},
    //             textPrimaryBtn: '',
    //             showSecondaryBtn: false,
    //             disabledSecondaryBtn: false,
    //             actionSecondaryBtn: () => {},
    //             textSecondaryBtn: '',
    //             text: 'El registro fue formalizado por tu institución',
    //             textRender: () => '',
    //         },
    //         {
    //             state: 'Cerrado por la DGD',
    //             stateLabelHome: 'Enviado por el CTD',
    //             showPrimaryBtn: false,
    //             disabledPrimaryBtn: false,
    //             disabledPrimaryBtnFunc: null,
    //             actionPrimaryBtn: () => {},
    //             textPrimaryBtn: '',
    //             showSecondaryBtn: false,
    //             disabledSecondaryBtn: false,
    //             actionSecondaryBtn: () => {},
    //             textSecondaryBtn: '',
    //             text: 'El registro fue formalizado por tu institución',
    //             textRender: () => '',
    //         },
    //     ],
    // },
    {
        profile: ['coordinador_de_transformacion_digital'],
        transactions: [false],
        case: ['coordinador_de_transformacion_digital'],
        states: [
            {
                state: 'En proceso',
                stateLabelHome: 'En proceso',
                showPrimaryBtn: true,
                disabledPrimaryBtn: !sessionStore.period?.completedRecords,
                disabledPrimaryBtnFunc: () => !sessionStore.period?.completedRecords,
                actionPrimaryBtn: () => setPeriodState('Enviado por el CTD'),
                textPrimaryBtn: 'Enviar actualización',
                showSecondaryBtn: false,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: '',
                text: !sessionStore.period?.completedRecords
                    ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
                    : 'Puedes formalizar el registro de procedimientos administrativos y tramitaciones',
                textRender: () =>
                    !sessionStore.period?.completedRecords
                        ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
                        : 'Puedes formalizar el registro de procedimientos administrativos y tramitaciones',
            },
            {
                state: 'Habilitado por la DGD',
                stateLabelHome: 'En proceso',
                showPrimaryBtn: true,
                disabledPrimaryBtn: !sessionStore.period?.completedRecords,
                disabledPrimaryBtnFunc: () => !sessionStore.period?.completedRecords,
                actionPrimaryBtn: () => setPeriodState('Enviado por el CTD'),
                textPrimaryBtn: 'Enviar actualización',
                showSecondaryBtn: false,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: '',
                text: !sessionStore.period?.completedRecords
                    ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
                    : 'Puedes formalizar el registro de procedimientos administrativos y tramitaciones',
                textRender: () =>
                    !sessionStore.period?.completedRecords
                        ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
                        : 'Puedes formalizar el registro de procedimientos administrativos y tramitaciones',
            },
            {
                state: 'Cerrado por el CTD',
                stateLabelHome: 'Registro formalizado',
                showPrimaryBtn: false,
                disabledPrimaryBtn: false,
                disabledPrimaryBtnFunc: null,
                actionPrimaryBtn: () => {},
                textPrimaryBtn: '',
                showSecondaryBtn: false,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: '',
                text: 'El registro fue formalizado por tu institución',
                textRender: () => '',
            },
            {
                state: 'Enviado por el CTD',
                stateLabelHome: 'Registro formalizado',
                showPrimaryBtn: false,
                disabledPrimaryBtn: false,
                disabledPrimaryBtnFunc: null,
                actionPrimaryBtn: () => {},
                textPrimaryBtn: '',
                showSecondaryBtn: false,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: '',
                text: 'El registro fue formalizado por tu institución',
                textRender: () => '',
            },
        ],
    },
    {
        profile: ['autoridad_institucional'],
        transactions: [false],
        case: ['coordinador_de_transformacion_digital'],
        states: [
            {
                state: 'En proceso',
                stateLabelHome: 'En proceso',
                showPrimaryBtn: false,
                disabledPrimaryBtn: false,
                disabledPrimaryBtnFunc: null,
                actionPrimaryBtn: () => {},
                textPrimaryBtn: '',
                showSecondaryBtn: false,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: '',
                text: !sessionStore.period?.completedRecords
                    ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
                    : 'El CTD puede formalizar el registro de procedimientos administrativos y tramitaciones',
                textRender: () =>
                    !sessionStore.period?.completedRecords
                        ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
                        : 'El CTD puede formalizar el registro de procedimientos administrativos y tramitaciones',
            },
            {
                state: 'Enviado por el CTD',
                stateLabelHome: 'Enviado por el CTD',
                showPrimaryBtn: false,
                disabledPrimaryBtn: false,
                disabledPrimaryBtnFunc: null,
                actionPrimaryBtn: () => {},
                textPrimaryBtn: '',
                showSecondaryBtn: false,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: '',
                text: 'El registro fue formalizado por tu institución',
                textRender: () => '',
            },
            {
                state: 'En validación por la autoridad',
                stateLabelHome: 'En proceso',
                showPrimaryBtn: false,
                disabledPrimaryBtn: false,
                disabledPrimaryBtnFunc: null,
                actionPrimaryBtn: () => {},
                textPrimaryBtn: '',
                showSecondaryBtn: false,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: '',
                text: 'El registro se encuentra en validación por la autoridad institucional',
                textRender: () => '',
            },
            {
                state: 'Aprobado por la autoridad',
                stateLabelHome: 'Registro formalizado',
                showPrimaryBtn: false,
                disabledPrimaryBtn: false,
                disabledPrimaryBtnFunc: null,
                actionPrimaryBtn: () => {},
                textPrimaryBtn: '',
                showSecondaryBtn: false,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: '',
                text: 'El registro fue formalizado por la autoridad institucional',
                textRender: () => '',
            },
            {
                state: 'Rechazado por la autoridad',
                stateLabelHome: 'En proceso',
                showPrimaryBtn: true,
                disabledPrimaryBtn: !(sessionStore.period?.completedRecords && sessionStore.period?.completedTransactions),
                disabledPrimaryBtnFunc: () =>
                    !(sessionStore.period?.completedRecords && sessionStore.period?.completedTransactions),
                actionPrimaryBtn: () => setPeriodState('En validación por la autoridad'),
                textPrimaryBtn: 'Enviar validación',
                showSecondaryBtn: false,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: '',
                text: 'La autoridad institucional ha rechazado el registro, puedes revisarlo y volver a enviarlo a validación',
                textRender: () => '',
            },
            {
                state: 'Cerrado por la DGD',
                stateLabelHome: 'Registro formalizado',
                showPrimaryBtn: false,
                disabledPrimaryBtn: false,
                disabledPrimaryBtnFunc: null,
                actionPrimaryBtn: () => {},
                textPrimaryBtn: '',
                showSecondaryBtn: false,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: '',
                text: 'El registro fue formalizado por la autoridad institucional',
                textRender: () => '',
            },
            {
                state: 'Habilitado por la DGD',
                stateLabelHome: 'En proceso',
                showPrimaryBtn: false,
                disabledPrimaryBtn: false,
                disabledPrimaryBtnFunc: null,
                actionPrimaryBtn: () => {},
                textPrimaryBtn: '',
                showSecondaryBtn: false,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: '',
                text: !(sessionStore.period?.completedRecords && sessionStore.period?.completedTransactions)
                    ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
                    : 'El CTD puede formalizar el registro de procedimientos administrativos y tramitaciones',
                textRender: () =>
                    !(sessionStore.period?.completedRecords && sessionStore.period?.completedTransactions)
                        ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
                        : 'El CTD puede formalizar el registro de procedimientos administrativos y tramitaciones',
            },
        ],
    },
    // {
    //     profile: 'editor invitado_institucional',
    //     transactions: false,
    //     case: 'coordinador_de_transformacion_digital',
    //     states: [
    //         {
    //             state: 'En proceso',
    //             stateLabelHome: 'En proceso',
    //             showPrimaryBtn: false,
    //             disabledPrimaryBtn: false,
    //             disabledPrimaryBtnFunc: null,
    //             actionPrimaryBtn: () => {},
    //             textPrimaryBtn: '',
    //             showSecondaryBtn: false,
    //             disabledSecondaryBtn: false,
    //             actionSecondaryBtn: () => {},
    //             textSecondaryBtn: '',
    //             text: !sessionStore.period?.completedRecords
    //                 ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
    //                 : 'El CTD puede formalizar el registro de procedimientos administrativos y tramitaciones',
    //             textRender: () =>
    //                 !sessionStore.period?.completedRecords
    //                     ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
    //                     : 'El CTD puede formalizar el registro de procedimientos administrativos y tramitaciones',
    //         },
    //         {
    //             state: 'Habilitado por la DGD',
    //             stateLabelHome: 'En proceso',
    //             showPrimaryBtn: false,
    //             disabledPrimaryBtn: false,
    //             disabledPrimaryBtnFunc: null,
    //             actionPrimaryBtn: () => {},
    //             textPrimaryBtn: '',
    //             showSecondaryBtn: false,
    //             disabledSecondaryBtn: false,
    //             actionSecondaryBtn: () => {},
    //             textSecondaryBtn: '',
    //             text: !sessionStore.period?.completedRecords
    //                 ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
    //                 : 'El CTD puede formalizar el registro de procedimientos administrativos y tramitaciones',
    //             textRender: () =>
    //                 !sessionStore.period?.completedRecords
    //                     ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
    //                     : 'El CTD puede formalizar el registro de procedimientos administrativos y tramitaciones',
    //         },
    //         {
    //             state: 'Enviado por el CTD',
    //             stateLabelHome: 'Registro formalizado',
    //             showPrimaryBtn: false,
    //             disabledPrimaryBtn: false,
    //             disabledPrimaryBtnFunc: null,
    //             actionPrimaryBtn: () => {},
    //             textPrimaryBtn: '',
    //             showSecondaryBtn: false,
    //             disabledSecondaryBtn: false,
    //             actionSecondaryBtn: () => {},
    //             textSecondaryBtn: '',
    //             text: 'El registro fue formalizado por tu institución',
    //             textRender: () => '',
    //         },
    //         {
    //             state: 'Cerrado por la DGD',
    //             stateLabelHome: 'Registro formalizado',
    //             showPrimaryBtn: false,
    //             disabledPrimaryBtn: false,
    //             disabledPrimaryBtnFunc: null,
    //             actionPrimaryBtn: () => {},
    //             textPrimaryBtn: '',
    //             showSecondaryBtn: false,
    //             disabledSecondaryBtn: false,
    //             actionSecondaryBtn: () => {},
    //             textSecondaryBtn: '',
    //             text: 'El registro fue formalizado por tu institución',
    //             textRender: () => '',
    //         },
    //     ],
    // },
    {
        profile: ['administrador', 'editor', 'invitado_institucional', 'invitado_general'],
        transactions: [false, true],
        case: ['coordinador_de_transformacion_digital', 'autoridad_institucional'],
        states: [
            {
                state: 'En proceso',
                stateLabelHome: 'En proceso',
                showPrimaryBtn: false,
                disabledPrimaryBtn: false,
                disabledPrimaryBtnFunc: null,
                actionPrimaryBtn: () => {},
                textPrimaryBtn: '',
                showSecondaryBtn: false,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: '',
                text: !(sessionStore.period?.completedRecords && sessionStore.period?.completedTransactions)
                    ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
                    : 'Puedes enviar el registro de procedimientos administrativos y tramitaciones a la autoridad institucional',
                textRender: () =>
                    !(sessionStore.period?.completedRecords && sessionStore.period?.completedTransactions)
                        ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
                        : 'Puedes enviar el registro de procedimientos administrativos y tramitaciones a la autoridad institucional',
            },
            {
                state: 'Habilitado por la DGD',
                stateLabelHome: 'En proceso',
                showPrimaryBtn: false,
                disabledPrimaryBtn: false,
                disabledPrimaryBtnFunc: null,
                actionPrimaryBtn: () => {},
                textPrimaryBtn: '',
                showSecondaryBtn: false,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: '',
                text: !(sessionStore.period?.completedRecords && sessionStore.period?.completedTransactions)
                    ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
                    : 'Puedes enviar el registro de procedimientos administrativos y tramitaciones a la autoridad institucional',
                textRender: () =>
                    !(sessionStore.period?.completedRecords && sessionStore.period?.completedTransactions)
                        ? 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
                        : 'Puedes enviar el registro de procedimientos administrativos y tramitaciones a la autoridad institucional',
            },
            {
                state: 'En validación por la autoridad',
                stateLabelHome: 'En proceso',
                showPrimaryBtn: false,
                disabledPrimaryBtn: false,
                disabledPrimaryBtnFunc: null,
                actionPrimaryBtn: () => {},
                textPrimaryBtn: '',
                showSecondaryBtn: false,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: '',
                text: 'El registro se encuentra en validación por la autoridad institucional',
                textRender: () => '',
            },
            {
                state: 'Aprobado por la autoridad',
                stateLabelHome: 'Registro formalizado',
                showPrimaryBtn: false,
                disabledPrimaryBtn: false,
                disabledPrimaryBtnFunc: null,
                actionPrimaryBtn: () => {},
                textPrimaryBtn: '',
                showSecondaryBtn: false,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: '',
                text: 'El registro fue formalizado por la autoridad institucional',
                textRender: () => '',
            },
            {
                state: 'Rechazado por la autoridad',
                stateLabelHome: 'En proceso',
                showPrimaryBtn: false,
                disabledPrimaryBtn: false,
                disabledPrimaryBtnFunc: null,
                actionPrimaryBtn: () => {},
                textPrimaryBtn: '',
                showSecondaryBtn: false,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: '',
                text: 'La autoridad institucional ha rechazado el registro, puedes revisarlo y volver a enviarlo a validación',
                textRender: () => '',
            },
            {
                state: 'Cerrado por la DGD',
                stateLabelHome: 'Registro formalizado',
                showPrimaryBtn: false,
                disabledPrimaryBtn: false,
                disabledPrimaryBtnFunc: null,
                actionPrimaryBtn: () => {},
                textPrimaryBtn: '',
                showSecondaryBtn: false,
                disabledSecondaryBtn: false,
                actionSecondaryBtn: () => {},
                textSecondaryBtn: '',
                text: 'El registro fue formalizado por la autoridad institucional',
                textRender: () => '',
            },
        ],
    },
]

const dataProfiles = ref([
    { id: 2, name: 'coordinador_de_transformacion_digital' },
    { id: 3, name: 'autoridad_institucional' },
])

const [loadingTogglePeriod, callToFetchTogglePeriod] = useFetchAndLoad()
const setPeriodState = (state) => {
    const data = {
        habilitado: true,
        oae_id: sessionStore.profile?.oae_id,
        estado: state,
    }
    const fetch = async () =>
        await callToFetchTogglePeriod(
            patchPeriodsOaesDetailService(
                sessionStore.profile.oae_id,
                sessionStore.user.rut,
                sessionStore.period?.periodo_id,
                data
            )
        )
    const success = (res) => {
        getPeriodData()
        props.reloadPage()
        alertsStore.setAlert({
            type: 'success',
            text: 'La institución fue actualizada exitosamente',
        })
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
                text: 'Ha habido un error al actualizar la institución',
            })
        }
        throw 'ERROR: No se ha podido cambiar el status del periodo:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

const [loadingPeriodData, callToFetchPeriodData] = useFetchAndLoad()
const getPeriodData = () => {
    const fetch = async () =>
        await callToFetchPeriodData(getPeriodsStatusService(sessionStore.profile.oae_id, sessionStore.user.rut))
    const success = (res) => {
        sessionStore.setPeriodActive({
            ...sessionStore.period,
            ...getPeriodStateAdapter(res),
        })
    }
    const failed = (err) => {
        throw 'ERROR: No se han podido obtener datos del periodo:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

const selectPeriodStatusDefault = ref({
    state: 'Error',
    showPrimaryBtn: false,
    disabledPrimaryBtn: false,
    actionPrimaryBtn: () => {},
    textPrimaryBtn: '',
    showSecondaryBtn: false,
    disabledSecondaryBtn: false,
    actionSecondaryBtn: () => {},
    textSecondaryBtn: '',
    text: 'Error al obtener el estado del periodo',
})

const selectPeriodStatusClosed = ref({
    state: 'Error',
    stateLabelHome: 'No hay un período de actualización disponible',
    showPrimaryBtn: false,
    disabledPrimaryBtn: false,
    actionPrimaryBtn: () => {},
    textPrimaryBtn: '',
    showSecondaryBtn: false,
    disabledSecondaryBtn: false,
    actionSecondaryBtn: () => {},
    textSecondaryBtn: '',
    text: 'La información de la plataforma no puede actualizarse ya que no hay un período de actualización vigente.',
})

const selectPeriodUseCase = () => {
    const userProfile = sessionStore.profile?.profile?.name
    const userProfileCase = dataProfiles.value.find((obj) => obj.id == sessionStore.period?.perfil_cierre)?.name
    let PeriodState
    for (const i in configPeriodState) {
        if (
            configPeriodState[i].profile.includes(userProfile) &&
            configPeriodState[i].transactions.includes(sessionStore.period?.transacciones) &&
            configPeriodState[i].case.includes(userProfileCase)
        ) {
            PeriodState = configPeriodState[i]
        }
    }
    const filterStatus = PeriodState

    // const filterStatus = configPeriodState.find(
    //     (obj) =>
    //         obj.profile.includes(userProfile) &&
    //         obj.transactions == sessionStore.period?.transacciones &&
    //         obj.case.includes(userProfileCase)

    // )

    const selectedStatus = filterStatus?.states.find((obj) => obj.state == sessionStore.period?.estado)

    if (
        !!selectedStatus &&
        selectedStatus.disabledPrimaryBtnFunc !== null &&
        selectedStatus.disabledPrimaryBtnFunc !== undefined
    ) {
        selectedStatus.disabledPrimaryBtn = selectedStatus.disabledPrimaryBtnFunc()

        selectedStatus.text = selectedStatus.textRender() !== '' ? selectedStatus.textRender() : selectedStatus.text
    }

    if (sessionStore.period) {
        return !sessionStore.period?.habilitado && ![4, 5, 7].includes(sessionStore.period.estado_id)
            ? selectPeriodStatusClosed.value
            : selectedStatus != undefined
              ? selectedStatus
              : selectPeriodStatusDefault.value
    }
}

const showPeriodState = () => {
    const profileAccepted =
        'administrador autoridad_institucional coordinador_de_transformacion_digital editor invitado_institucional invitado_general'
    return profileAccepted.includes(sessionStore.profile?.profile?.name)
}
</script>

<template>
    <v-row v-if="isNewCTD()">
        <v-col sm="12" md="8">
            <Welcome />
        </v-col>
        <v-col v-if="isNewCTD()" md="4">
            <CardsSection>
                <v-card-title class="d-flex align-center ma-0 pa-1">
                    <v-progress-circular model-value="100" size="50" width="4" color="var(--primary)">
                        <TextsSubtitleSection> 1 </TextsSubtitleSection>
                    </v-progress-circular>
                    <TextsSubtitleSection class="mx-2"> Configurar equipo </TextsSubtitleSection>
                </v-card-title>
                <TextsTextSection class="my-3">
                    El coordinador/a debe crear a la autoridad institucional, editores y/o invitados para que se desplieguen las
                    otras secciones de la plataforma CPAT
                </TextsTextSection>
                <v-card-actions class="d-flex justify-end mt-9 mx-0 px-0 mb-2">
                    <InputsBtnPrimary
                        :icon="'gridicons:add-outline'"
                        :event="
                            () => {
                                sessionStore.setRoute('/team')
                                router.push('/team')
                            }
                        "
                    >
                        Crear equipo de trabajo
                    </InputsBtnPrimary>
                </v-card-actions>
            </CardsSection>
            <DialogHome :dialog="openDialog || openDialog === undefined" @closeModal="() => handleDialog(false)" />
        </v-col>
    </v-row>

    <v-row v-if="showPeriodState() && !isNewCTD()">
        <v-col sm="12">
            <Welcome />
        </v-col>
    </v-row>
    <v-row>
        <v-col sm="12">
            <PeriodState :useCase="selectPeriodUseCase()" />
        </v-col>
    </v-row>
    <v-row v-if="!showPeriodState()">
        <v-col sm="12" lg="12">
            <Welcome />
        </v-col>
    </v-row>
</template>

<style lang="scss">
@use './settings';

.v-card {
    height: 100%;
}
</style>
