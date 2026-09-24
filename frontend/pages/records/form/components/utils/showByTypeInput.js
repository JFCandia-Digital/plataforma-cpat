export const showByTypeInput = {
    'select-option': ({ tipo_respuesta_render }) => {
        return tipo_respuesta_render == 'select-option'
    },
    'select-option-integration': ({ tipo_respuesta_render }) => {
        return tipo_respuesta_render == 'select-option-integration'
    },
    'select-option-no-search': ({ tipo_respuesta_render }) => {
        return tipo_respuesta_render == 'select-option-no-search'
    },
    'text': ({ tipo_respuesta_render, tipo_validacion }) => {
        return tipo_respuesta_render == 'text' && tipo_validacion == 'text'
    },
    'validacion-nombre': ({ tipo_respuesta_render, tipo_validacion }) => {
        return tipo_respuesta_render == 'text' && tipo_validacion == 'validacion_nombre'
    },
    'validacion-url': ({ tipo_respuesta_render, tipo_validacion }) => {
        return tipo_respuesta_render == 'text' && tipo_validacion == 'validacion_url'
    },

    'decimal': ({ tipo_respuesta_render, tipo_validacion }) => {
        return tipo_respuesta_render == 'decimal'  && tipo_validacion == 'text'
    }, 
    'number': ({ tipo_respuesta_render }) => {
        return tipo_respuesta_render == 'number'
    },
    'date': ({ tipo_respuesta_render }) => {
        return tipo_respuesta_render == 'date'
    },
    'text-area': ({ tipo_respuesta_render }) => {
        return tipo_respuesta_render == 'text-area'
    },
    'radio-button': ({ tipo_respuesta_render }) => {
        return tipo_respuesta_render == 'radio-button'
    },
    'radio-button-card': ({ tipo_respuesta_render }) => {
        return tipo_respuesta_render == 'radio-button-card'
    },
    'multiple-options': ({ tipo_respuesta_render }) => {
        return tipo_respuesta_render == 'multiple-options'
    },
}

export const typeInput = {
    'select-option': 'alternative',
    'select-option-integration': 'alternative',
    'select-option-no-search': 'alternative',
    'text': 'text',
    'number': 'text',
    'decimal': 'text',
    'date': 'text',
    'text-area': 'text',
    'radio-button': 'alternative',
    'radio-button-card': 'alternative',
    'multiple-options': 'alternative',
}
