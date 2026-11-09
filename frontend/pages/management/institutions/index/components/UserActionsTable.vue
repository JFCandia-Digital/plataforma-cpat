<script setup>
import { useSessionStore } from "~/stores/session.store";
const sessionStore = useSessionStore();
const router = useRouter();

const props = defineProps({
  item: { type: Object },
  reloadTable: { type: Function },
});

const editItem = () => {
  router.push("/management/institutions/institution/" + props.item?.data[1]);
  sessionStore.setRoute("/management/institutions/institution/");
};
</script>

<template>
  <v-row :style="'min-width: 70px;'">
    <v-col class="inline-flex items-center justify-center">
      <div class="inline-flex items-center">
        <InputsBtnTerciaryIcon
          :icon="'mdi:pencil-outline'"
          :event="editItem"
          :size="'x-small'"
        />
      </div>
    </v-col>
  </v-row>
</template>
