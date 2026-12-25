<script setup lang="ts">
import { computed } from "vue";
import type { AnimationStep, VisualState } from "../types";
import { fmt, optionString } from "./state";

const props = defineProps<{
  step: AnimationStep | null;
  state?: VisualState | null;
  options?: Record<string, unknown>;
}>();

const options = computed(() => props.options ?? {});
const state = computed(() => props.state ?? props.step?.state_after ?? null);
const emptyText = computed(() => optionString(options.value, "empty_text", "暂无指针"));
const values = computed<unknown[]>(() => {
  if (state.value?.array) return state.value.array.values;
  if (state.value?.string) return Array.from(state.value.string.value);
  return [];
});
const pointers = computed(() => ({
  ...(state.value?.string?.pointers ?? {}),
  ...(state.value?.array?.pointers ?? {}),
}));
const left = computed(() => pointers.value.left ?? null);
const right = computed(() => pointers.value.right ?? null);
const leftValue = computed(() => (left.value !== null ? values.value[left.value] : undefined));
const rightValue = computed(() => (right.value !== null ? values.value[right.value] : undefined));
const distance = computed(() =>
  left.value !== null && right.value !== null ? Math.abs(right.value - left.value) : null,
);
</script>

<template>
  <div class="two-pointers-view" data-testid="two-pointers-view">
    <div v-if="left !== null || right !== null" class="two-pointer-cards">
      <div class="two-pointer-card left" :class="{ active: left !== null }">
        <span class="pointer-name">left</span>
        <span class="pointer-target">{{ left ?? "—" }}</span>
        <span class="pointer-value">{{ leftValue !== undefined ? fmt(leftValue) : "—" }}</span>
      </div>
      <div class="two-pointer-distance">
        <span>距离</span>
        <b>{{ distance ?? "—" }}</b>
      </div>
      <div class="two-pointer-card right" :class="{ active: right !== null }">
        <span class="pointer-name">right</span>
        <span class="pointer-target">{{ right ?? "—" }}</span>
        <span class="pointer-value">{{ rightValue !== undefined ? fmt(rightValue) : "—" }}</span>
      </div>
    </div>
    <div v-else class="empty-state">{{ emptyText }}</div>
    <div v-if="values.length" class="two-pointer-strip">
      <span
        v-for="(value, index) in values"
        :key="index"
        class="two-pointer-cell"
        :class="{ left: index === left, right: index === right, between: left !== null && right !== null && index > left && index < right }"
      >{{ fmt(value) }}</span>
    </div>
  </div>
</template>
