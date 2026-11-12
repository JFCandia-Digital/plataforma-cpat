<template>
    <FaqForm :faqId="route.params?.faq_id" />
</template>

<script setup>
import FaqForm from '~/components/management/FaqForm.vue'

const route = useRoute()
</script>
