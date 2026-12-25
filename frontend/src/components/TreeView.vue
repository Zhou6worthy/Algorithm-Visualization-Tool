<script setup lang="ts">
import { computed } from "vue";
import BinaryTreeView from "./BinaryTreeView.vue";
import type { AnimationStep, VisualState } from "../types";

const props = defineProps<{
  step: AnimationStep | null;
  state?: VisualState | null;
  options?: Record<string, unknown>;
}>();

const merged = computed(() => ({ ...(props.options ?? {}), variant: "tree" }));
</script>

<template>
  <div class="tree-view" data-testid="tree-view">
    <BinaryTreeView :step="step" :state="state" :options="merged" />
  </div>
</template>
