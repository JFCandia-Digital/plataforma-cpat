export default defineNuxtRouteMiddleware((to) => {
    const session = process.client && sessionStorage.getItem('session')
    if (!session) return navigateTo('/auth/access-denied')

    const { logged } = JSON.parse(session)
    if (!logged) return navigateTo('/auth/access-denied')
})
