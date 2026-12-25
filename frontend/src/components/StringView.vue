<script setup lang="ts">
import { computed } from "vue";
import type { AnimationStep, VisualState } from "../types";
import { optionString } from "./state";

const props = defineProps<{
  step: AnimationStep | null;
  state?: VisualState | null;
  options?: Record<string, unknown>;
}>();

const options = computed(() => props.options ?? {});
const stringState = computed(() => props.state?.string ?? props.step?.state_after.string ?? null);
const chars = computed(() => Array.from(stringState.value?.value ?? ""));
const matched = computed(() => new Set(stringState.value?.matched_indices ?? []));
const active = computed(() => new Set(stringState.value?.active_indices ?? []));
const pointers = computed(() => stringState.value?.pointers ?? {});
const activeRange = computed(() => stringState.value?.active_range ?? null);
const emptyText = computed(() => optionString(options.value, "empty_text", "空字符串"));
const name = computed(() => stringState.value?.name ?? optionString(options.value, "name", "s"));

function pointerLabels(index: number): string[] {
  return Object.entries(pointers.value)
    .filter(([, value]) => Number(value) === index)
    .map(([key]) => `${key}=${index}`);
}

function inRange(index: number): boolean {
  const range = activeRange.value;
  if (!range || range.length !== 2) return true;
  return index >= range[0] && index <= range[1];
}
</script>

<template>
  <div class="string-view" data-testid="string-view" :data-length="chars.length">
    <div class="string-name">{{ name }}</div>
    <div v-if="chars.length" class="string-cells">
      <div
        v-for="(char, index) in chars"
        :key="index"
        class="string-cell"
        :class="{
          matched: matched.has(index),
          active: active.has(index) || pointerLabels(index).length,
          'in-range': activeRange && inRange(index),
          'outside-range': activeRange && !inRange(index),
        }"
      >
        <span v-if="pointerLabels(index).length" class="string-pointer">{{ pointerLabels(index).join(" · ") }}</span>
        <span class="string-char">{{ char === " " ? "␠" : char }}</span>
        <span class="string-index">{{ index }}</span>
      </div>
    </div>
    <div v-else class="empty-state">{{ emptyText }}</div>
    <div v-if="stringState?.pattern" class="string-pattern">pattern = {{ stringState.pattern }}</div>
    <div v-if="stringState?.note" class="string-note">{{ stringState.note }}</div>
  </div>
</template>
