<script setup lang="ts">
import { computed } from "vue";
import type { AnimationStep, VisualState } from "../types";
import { fmt, optionString } from "./state";

const props = defineProps<{
  step: AnimationStep | null;
  state?: VisualState | null;
  options?: Record<string, unknown>;
}>();

const array = computed(() => props.state?.array ?? props.step?.state_after.array ?? null);
const values = computed(() => array.value?.values ?? []);
const found = computed(() => new Set(array.value?.found_indices ?? []));
const selected = computed(() => new Set(array.value?.selected_indices ?? []));
const visited = computed(() => new Set(array.value?.visited_indices ?? []));
const inactive = computed(() => new Set(array.value?.inactive_indices ?? []));
const pointers = computed(() => array.value?.pointers ?? {});
const activeRange = computed(() => array.value?.active_range ?? null);
const options = computed(() => props.options ?? {});
const activePointer = computed(() => optionString(options.value, "active_pointer", ""));
const emptyText = computed(() => optionString(options.value, "empty_text", "空数组"));
const foundText = computed(() => optionString(options.value, "found_text", "已找到"));

function isInRange(index: number): boolean {
  const range = activeRange.value;
  if (!range || range.length !== 2) return true;
  return index >= range[0] && index <= range[1];
}

function pointerLabels(index: number): string[] {
  return Object.entries(pointers.value)
    .filter(([, value]) => Number(value) === index)
    .map(([name]) => `${name} = ${index}`);
}

const hasActivePointer = computed(() => {
  if (!activePointer.value) return false;
  return Object.values(pointers.value).some((value) => Number(value) >= 0);
});
</script>

<template>
  <div class="array-wrap" data-testid="array-view" :data-array-length="values.length">
    <div v-if="values.length" class="array-cells">
      <div
        v-for="(value, index) in values"
        :key="index"
        class="array-cell"
        :class="{
          active: pointerLabels(index).length || (hasActivePointer && pointers[activePointer] === index),
          selected: selected.has(index),
          visited: visited.has(index),
          found: found.has(index),
          inactive: inactive.has(index),
          'in-range': activeRange && isInRange(index),
          'outside-range': activeRange && !isInRange(index),
        }"
      >
        <span v-if="pointerLabels(index).length" class="array-pointer">
          {{ pointerLabels(index).join(" · ") }}
        </span>
        <span class="array-value">{{ fmt(value) }}</span>
        <span class="array-index">{{ index }}</span>
      </div>
    </div>
    <div v-else class="empty-state">{{ emptyText }}</div>
    <div v-if="found.size" class="array-found" data-testid="array-found">
      {{ foundText }}：{{ [...found].join(", ") }}
    </div>
    <div
      v-if="array?.target !== null && array?.target !== undefined"
      class="array-target"
      data-testid="array-target"
    >
      target = {{ fmt(array.target) }}
    </div>
  </div>
</template>
