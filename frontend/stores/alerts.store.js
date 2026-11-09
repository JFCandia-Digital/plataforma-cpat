import { defineStore } from 'pinia'

export const useAlertsStore = defineStore('alerts', {
    state: () => ({
        alerts: [],
        historical: [],
    }),
    actions: {
        setAlert(newAlert) {
            const id = Math.floor(Math.random() * 100000)
            if (this.alerts.length) {
                for (let index in this.alerts) {
                    this.alerts[index].show = false

                    setTimeout(() => {
                        this.alerts.splice(index, 1)
                    }, 300)
                }
            }
            this.alerts.push({ id, show: false, ...newAlert })
            this.historical.push({ id, ...newAlert })

            const holdMs = newAlert.type === 'failed' ? 9000 : 4700
            const hideAt = holdMs
            const removeAt = holdMs + 300

            setTimeout(() => {
                const index = this.alerts.findIndex((obj) => obj.id == id)
                if (index != -1) this.alerts[index].show = true
            }, 300)

            setTimeout(() => {
                const index = this.alerts.findIndex((obj) => obj.id == id)
                if (index != -1) this.alerts[index].show = false
            }, hideAt)

            setTimeout(() => {
                const index = this.alerts.findIndex((obj) => obj.id == id)
                if (index != -1) this.alerts.splice(index, 1)
            }, removeAt)
        },
        removeAlert(alertId) {
            const index = this.alerts.findIndex((obj) => obj.id == alertId)
            if (index != -1) this.alerts.splice(index, 1)
        },
        removeHistorical(alertId) {
            const index = this.historical.findIndex((obj) => obj.id == alertId)
            if (index != -1) this.historical.splice(index, 1)
        },
        clearHistorical() {
            this.historical = []
        },
    },
    getters: {
        allAlert() {
            return this.alerts
        },
        AllHistorical() {
            return this.historical
        },
    },
})
