<script setup lang="ts">
import { computed } from "vue";
import GraphView from "./GraphView.vue";
import type { AnimationStep, VisualState } from "../types";

const props = defineProps<{
  step: AnimationStep | null;
  state?: VisualState | null;
  options?: Record<string, unknown>;
}>();

const merged = computed(() => ({ ...(props.options ?? {}), directed: true }));
</script>

<template>
  <div class="directed-graph-view" data-testid="directed-graph-view">
    <GraphView :step="step" :state="state" :options="merged" />
  </div>
</template>
