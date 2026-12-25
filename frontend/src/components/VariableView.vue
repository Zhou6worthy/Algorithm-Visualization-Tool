<script setup lang="ts">
import { computed } from "vue";
import type { ClassroomStepView } from "../types";
import { optionNumber, optionString } from "./state";

export interface VariableRow {
  label: string;
  value: string;
  changed?: boolean;
}

const props = defineProps<{
  view?: ClassroomStepView | null;
  rows?: VariableRow[] | null;
  options?: Record<string, unknown>;
}>();

const options = computed(() => props.options ?? {});
const maxRows = computed(() => optionNumber(options.value, "max_rows", 0));
const emptyText = computed(() => optionString(options.value, "empty_text", "暂无变量"));
const variables = computed<VariableRow[]>(() => {
  const source = props.rows ?? props.view?.variables ?? [];
  return maxRows.value > 0 ? source.slice(0, maxRows.value) : source;
});
</script>

<template>
  <div
    v-if="variables.length"
    class="variable-grid"
    data-testid="variable-view"
    :data-variable-count="variables.length"
  >
    <div
      v-for="item in variables"
      :key="item.label"
      class="variable-row"
      :class="{ changed: item.changed }"
      :data-label="item.label"
    >
      <span class="variable-label">{{ item.label }}</span>
      <span class="variable-value">{{ item.value }}</span>
    </div>
  </div>
  <div v-else class="empty-state">{{ emptyText }}</div>
</template>
