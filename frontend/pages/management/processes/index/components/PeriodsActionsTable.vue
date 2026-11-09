<script setup>
import { useSessionStore } from "~/stores/session.store";
const sessionStore = useSessionStore();
const router = useRouter();

const props = defineProps({
  item: { type: Object },
  reloadTable: { type: Function },
});

const editItem = () => {
  router.push("/management/processes/detail/" + props.item?.id);
  sessionStore.setRoute("/management/processes/detail");
};
</script>

<template>
  <v-row :style="'min-width: 50px;'">
    <v-col>
      <div class="inline-flex items-center justify-center w-100">
        <InputsBtnTerciaryIcon
          :icon="'mdi:pencil-outline'"
          :event="editItem"
          :size="'x-small'"
        />
      </div>
    </v-col>
  </v-row>
</template>
