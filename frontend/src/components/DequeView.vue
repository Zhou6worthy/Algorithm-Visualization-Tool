<script setup lang="ts">
import QueueView from "./QueueView.vue";
import type { AnimationStep, VisualState } from "../types";

defineProps<{
  step: AnimationStep | null;
  state?: VisualState | null;
  options?: Record<string, unknown>;
}>();
</script>

<template>
  <div class="deque-view" data-testid="deque-view">
    <QueueView :step="step" :state="state" :options="options" deque />
  </div>
</template>
