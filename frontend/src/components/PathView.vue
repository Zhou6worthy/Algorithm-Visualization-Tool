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
const emptyText = computed(() => optionString(options.value, "empty_text", "暂无路径"));
const graph = computed(() => state.value?.graph ?? null);
const labels = computed(() => new Map((graph.value?.nodes ?? []).map((node) => [node.id, node.label || node.id])));
const path = computed(() => {
  if (graph.value?.path?.length) return graph.value.path.map((id) => labels.value.get(id) ?? id);
  const found = state.value?.array?.found_indices ?? [];
  const values = state.value?.array?.values ?? [];
  return found.map((index) => `[${index}] ${fmt(values[index])}`);
});
const totalWeight = computed(() => {
  const sequence = graph.value?.path ?? [];
  let total = 0;
  for (let index = 0; index < sequence.length - 1; index += 1) {
    const edge = (graph.value?.edges ?? []).find(
      (item) => item.source === sequence[index] && item.target === sequence[index + 1],
    );
    total += Number(edge?.weight ?? 1);
  }
  return total;
});
</script>

<template>
  <div class="path-view" data-testid="path-view" :data-length="path.length">
    <div v-if="path.length" class="path-chips">
      <template v-for="(item, index) in path" :key="index">
        <span class="path-chip">{{ item }}</span>
        <span v-if="index < path.length - 1" class="path-arrow">→</span>
      </template>
    </div>
    <div v-else class="empty-state">{{ emptyText }}</div>
    <div v-if="graph?.path?.length && totalWeight" class="path-meta">路径权重合计 {{ totalWeight }}</div>
  </div>
</template>
