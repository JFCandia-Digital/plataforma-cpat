<script setup>
// import { BrowserAgent } from '@newrelic/browser-agent/loaders/browser-agent'
// import { Agent } from '@newrelic/browser-agent/loaders/agent'
// import { Ajax } from '@newrelic/browser-agent/features/ajax';
// import { JSErrors } from '@newrelic/browser-agent/features/jserrors';
// import { Metrics } from '@newrelic/browser-agent/features/metrics';
// import { GenericEvents } from '@newrelic/browser-agent/features/generic_events';
// import { PageViewEvent } from '@newrelic/browser-agent/features/page_view_event';
// import { PageViewTiming } from '@newrelic/browser-agent/features/page_view_timing';
// import { SessionTrace } from '@newrelic/browser-agent/features/session_trace';
// import { Spa } from '@newrelic/browser-agent/features/spa';

const env = useRuntimeConfig()

// Populate using values in copy-paste JavaScript snippet.
const options = {
    init: {
        distributed_tracing: { enabled: true },
        privacy: { cookies_enabled: true },
        ajax: { deny_list: [env.public.NR_DENY_LIST] },
    }, // NREUM.init
    info: {
        beacon: env.public.NR_DENY_LIST,
        errorBeacon: env.public.NR_DENY_LIST,
        licenseKey: env.public.NR_LICENSE_KEY,
        applicationID: env.public.NR_APPLICATION_ID,
        sa: env.public.NR_SA,
    }, // NREUM.info
    loader_config: {
        accountID: env.public.NR_ACCOUNT_ID,
        trustKey: env.public.NR_TRUST_KEY,
        agentID: env.public.NR_AGENT_ID,
        licenseKey: env.public.NR_LICENSE_KEY,
        applicationID: env.public.NR_APPLICATION_ID,
    }, // NREUM.loader_config
}

// new BrowserAgent(options)
// new Agent({
//   options,
//   features: [
//     Metrics,
//     PageViewEvent,
//     PageViewTiming,
//     Ajax,
//     JSErrors,
//     Metrics,
//     GenericEvents,
//     PageViewEvent,
//     PageViewTiming,
//     SessionTrace,
//     Spa
//   ]
// })

onMounted(() => {
    console.log('%cBienvenido a CPAT', 'color: #0F69C4; font-size: 24px')
    console.log('%cCatálogo de Procedimientos Administrativos y Tramitaciones', 'color: #666; font-size: 12px')
    // console.log('%c---- Corriendo en ambiente de: ' + env.public.ENV + ' ----', 'color: #999; font-size: 10px')
})
</script>

<template>
    <div>
        <NuxtLayout>
            <NuxtPage />
            <SessionManager />
        </NuxtLayout>
    </div>
</template>
