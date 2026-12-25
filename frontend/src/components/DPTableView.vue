<script setup lang="ts">
import { computed } from "vue";
import MatrixView from "./MatrixView.vue";
import type { AnimationStep, VisualState } from "../types";

const props = defineProps<{
  step: AnimationStep | null;
  state?: VisualState | null;
  options?: Record<string, unknown>;
}>();

const mergedOptions = computed(() => ({ ...(props.options ?? {}), variant: "dp", show_headers: true }));
const matrix = computed(() => props.state?.matrix ?? props.step?.state_after.matrix ?? null);
const pathLength = computed(() => matrix.value?.path?.length ?? 0);
</script>

<template>
  <div class="dp-table-view" data-testid="dp-table-view" :data-path-length="pathLength">
    <MatrixView :step="step" :state="state" :options="mergedOptions" />
    <div v-if="pathLength" class="matrix-legend">
      <span class="annotation step">回溯路径 {{ pathLength }} 个单元格</span>
    </div>
  </div>
</template>
