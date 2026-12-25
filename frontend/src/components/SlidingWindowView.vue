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
const emptyText = computed(() => optionString(options.value, "empty_text", "暂无窗口"));
const values = computed<unknown[]>(() => {
  if (state.value?.array) return state.value.array.values;
  if (state.value?.string) return Array.from(state.value.string.value);
  return [];
});
const range = computed(() => state.value?.array?.active_range ?? state.value?.string?.active_range ?? null);
const left = computed(() => state.value?.array?.pointers?.left ?? state.value?.string?.pointers?.left ?? null);
const right = computed(() => state.value?.array?.pointers?.right ?? state.value?.string?.pointers?.right ?? null);
const windowStart = computed(() => range.value?.[0] ?? left.value ?? 0);
const windowEnd = computed(() => range.value?.[1] ?? right.value ?? values.value.length - 1);
const windowValues = computed(() =>
  windowEnd.value >= windowStart.value ? values.value.slice(windowStart.value, windowEnd.value + 1) : [],
);
const windowLength = computed(() => Math.max(0, windowEnd.value - windowStart.value + 1));
</script>

<template>
  <div class="sliding-window-view" data-testid="sliding-window-view" :data-window-length="windowLength">
    <div v-if="values.length" class="window-track">
      <span class="window-pointer left">L={{ windowStart }}</span>
      <span class="window-cells">
        <span
          v-for="(value, index) in values"
          :key="index"
          class="window-cell"
          :class="{ inside: index >= windowStart && index <= windowEnd }"
        >{{ fmt(value) }}</span>
      </span>
      <span class="window-pointer right">R={{ windowEnd }}</span>
    </div>
    <div v-else class="empty-state">{{ emptyText }}</div>
    <div class="window-summary">
      <span>窗口长度 <b>{{ windowLength }}</b></span>
      <span>窗口内容 <code>{{ windowValues.map(fmt).join(", ") || "—" }}</code></span>
    </div>
  </div>
</template>
