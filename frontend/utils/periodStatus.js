/**
 * Indica si el período está deshabilitado (fuera de plazo).
 * Solo cuenta como deshabilitado cuando `habilitado` llegó desde el API y es falso:
 * mientras el período no ha cargado (undefined/null) no se marca como fuera de período.
 */
export function isPeriodDisabled(period) {
    return period?.habilitado != null && !period.habilitado
}
