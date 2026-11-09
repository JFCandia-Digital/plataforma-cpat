export const accessRules = {
    administrador: ['/grupos'],
    coordinador_de_transformacion_digital: [''],
    autoridad_institucional: [''],
    editor: [''],
    encargado_del_indicador: [''],
    invitado_general: [''],
    invitado_ministerial: [''],
    invitado_institucional: [''],
}

export const hasNotAccess = (profile, endpoint) => {
    // Nombre histórico: true = el perfil *tiene* esa excepción (p.ej. admin no llama GET /grupos).
    // No invertir. No usarlo como permiso de menú.
    const allowedEndpoints = accessRules[profile] || []
    return allowedEndpoints.includes(endpoint)
}

/** Implementar el resto de mapeo de accesos para el resto de perfiles */
// 1	administrador
// 2	coordinador_de_transformacion_digital
// 3	autoridad_institucional
// 4	editor
// 5	encargado_del_indicador
// 6	invitado_general
// 7	invitado_ministerial
// 8	invitado_institucional
