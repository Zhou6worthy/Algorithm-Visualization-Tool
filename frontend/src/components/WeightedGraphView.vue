<script setup lang="ts">
import { computed } from "vue";
import GraphView from "./GraphView.vue";
import type { AnimationStep, VisualState } from "../types";

const props = defineProps<{
  step: AnimationStep | null;
  state?: VisualState | null;
  options?: Record<string, unknown>;
}>();

const merged = computed(() => ({ ...(props.options ?? {}), show_weights: true }));
</script>

<template>
  <div class="weighted-graph-view" data-testid="weighted-graph-view">
    <GraphView :step="step" :state="state" :options="merged" />
  </div>
</template>
