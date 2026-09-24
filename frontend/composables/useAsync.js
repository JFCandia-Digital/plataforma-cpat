import { onBeforeUnmount } from 'vue'

function unwrapResult(result) {
    if (result && typeof result === 'object' && 'data' in result && result.data !== undefined) {
        return result.data
    }
    return result
}

export const useAsync = (asyncFn, successFn, failedFn, returnFn) => {
    let isActive = true
        // onBeforeUnmount(() => {
        //     returnFn && returnFn()
        //     isActive = false
        // })
        ; (async () => {
            try {
                const result = await asyncFn()
                if (!isActive) return
                successFn(unwrapResult(result))
            } catch (error) {
                try {
                    if (isActive) failedFn(error)
                } catch (_ignored) {
                    /* failedFn no debe tumbar la vista */
                }
            }
        })()
}
