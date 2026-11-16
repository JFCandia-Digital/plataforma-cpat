<script setup>
/**
 * Campos de datos personales del formulario de editar usuario (rut, correo, nombres, apellidos).
 */
defineProps({
    formData: { type: Object, required: true },
    // (name, value) => void, igual que el :event de los Inputs
    setFormData: { type: Function, required: true },
    emailDisabled: { type: Boolean, default: false },
    namesDisabled: { type: Boolean, default: false },
})
</script>

<template>
    <TextsSubtitleSection class="mt-5">Datos personales</TextsSubtitleSection>
    <v-row class="my-0">
        <v-col cols="auto" sm="12" md="6">
            <InputsText
                :name="'rut'"
                :label="'Rut'"
                :event="setFormData"
                :value="`${formData?.rut} - ${formData?.digito_verificador}`"
                :disabled="false"
            ></InputsText>
        </v-col>
        <v-col cols="auto" sm="12" md="6">
            <InputsEmail
                :name="'correo'"
                :label="'Correo'"
                :event="setFormData"
                :value="formData?.correo"
                :disabled="emailDisabled"
            ></InputsEmail>
        </v-col>
    </v-row>
    <v-row class="my-0">
        <v-col cols="auto" sm="12" md="6">
            <InputsText
                :name="'nombres'"
                :label="'Nombres'"
                :event="setFormData"
                :value="formData?.nombres"
                :disabled="namesDisabled"
            ></InputsText>
        </v-col>
        <v-col cols="auto" sm="12" md="6">
            <InputsText
                :name="'apellidos'"
                :label="'Apellidos'"
                :event="setFormData"
                :value="formData?.apellidos"
                :disabled="namesDisabled"
            ></InputsText>
        </v-col>
    </v-row>
</template>
