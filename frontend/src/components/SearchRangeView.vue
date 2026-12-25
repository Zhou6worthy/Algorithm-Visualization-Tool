<script setup lang="ts">
import { computed } from "vue";
import type { AnimationStep, VisualState } from "../types";
import { optionString } from "./state";

const props = defineProps<{
  step: AnimationStep | null;
  state?: VisualState | null;
  options?: Record<string, unknown>;
}>();

const array = computed(() => props.state?.array ?? props.step?.state_after.array ?? null);
const pointers = computed(() => array.value?.pointers ?? {});
const activeRange = computed(() => array.value?.active_range ?? null);
const hasRange = computed(
  () =>
    Array.isArray(activeRange.value) &&
    activeRange.value.length === 2 &&
    activeRange.value[0] <= activeRange.value[1],
);
const options = computed(() => props.options ?? {});
const emptyText = computed(() => optionString(options.value, "empty_text", "搜索区间为空"));
const rangeLabel = computed(() => optionString(options.value, "range_label", "active range"));
const rangeText = computed(() => {
  if (!hasRange.value || !activeRange.value) return emptyText.value;
  return `[${activeRange.value[0]}, ${activeRange.value[1]}]`;
});
const rangeSize = computed(() =>
  hasRange.value && activeRange.value ? activeRange.value[1] - activeRange.value[0] + 1 : 0,
);
const left = computed(() => pointers.value.left ?? "—");
const right = computed(() => pointers.value.right ?? "—");
const mid = computed(() => pointers.value.mid ?? "—");
const midValue = computed(() => {
  const index = pointers.value.mid;
  const values = array.value?.values ?? [];
  return index !== undefined && index >= 0 && index < values.length ? values[index] : "—";
});
</script>

<template>
  <div class="search-range" data-testid="search-range-view" :data-range-size="rangeSize">
    <div class="range-headline" data-testid="search-range-label">
      <span class="range-kicker">{{ rangeLabel }}</span>
      <strong>{{ rangeText }}</strong>
      <span class="range-size">{{ rangeSize }} 个候选</span>
    </div>
    <div class="range-track">
      <div
        v-if="hasRange"
        class="range-fill"
        :style="{
          left: `${(activeRange![0] / Math.max(1, (array?.values.length ?? 1) - 1)) * 100}%`,
          width: `${(Math.max(1, rangeSize) / Math.max(1, array?.values.length ?? 1)) * 100}%`,
        }"
      ></div>
    </div>
    <div class="range-pointers">
      <div class="range-pointer left"><span>left</span><b>{{ left }}</b></div>
      <div class="range-pointer mid"><span>mid</span><b>{{ mid }}</b><small>nums[mid] = {{ midValue }}</small></div>
      <div class="range-pointer right"><span>right</span><b>{{ right }}</b></div>
    </div>
    <div class="range-note">
      每轮只保留可能包含 target 的闭区间；`left > right` 表示搜索结束。
    </div>
  </div>
</template>
