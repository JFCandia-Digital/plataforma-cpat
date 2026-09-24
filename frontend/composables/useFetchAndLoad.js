import { ref, onBeforeUnmount } from 'vue'

export const useFetchAndLoad = () => {
    const loading = ref(false)
    let controller

    const callToFetch = async (request) => {
        if (request.controller) controller = request.controller
        loading.value = true
        let result = {}
        try {
            result = await request.call
        } catch (err) {
            loading.value = false
            throw err
        }
        loading.value = false
        return result
    }

    const cancelToFetch = () => {
        loading.value = false
        controller && controller.abort()
    }

    // onBeforeUnmount(() => {
    //     cancelToFetch()
    // })

    return [loading, callToFetch]
}
