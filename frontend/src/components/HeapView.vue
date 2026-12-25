<script setup lang="ts">
import { computed } from "vue";
import type { AnimationStep, VisualState } from "../types";
import { fmt, optionNumber, optionString } from "./state";

const props = defineProps<{
  step: AnimationStep | null;
  state?: VisualState | null;
  options?: Record<string, unknown>;
}>();

const options = computed(() => props.options ?? {});
const array = computed(() => props.state?.array ?? props.step?.state_after.array ?? null);
const values = computed(() => array.value?.values ?? []);
const emptyText = computed(() => optionString(options.value, "empty_text", "空堆"));
const maxNodes = computed(() => optionNumber(options.value, "max_nodes", 31));
const found = computed(() => new Set(array.value?.found_indices ?? []));
const selected = computed(() => new Set(array.value?.selected_indices ?? []));

interface HeapNode {
  index: number;
  value: unknown;
  x: number;
  y: number;
  depth: number;
}

const nodes = computed<HeapNode[]>(() => {
  const count = Math.min(values.value.length, maxNodes.value);
  if (!count) return [];
  const maxDepth = Math.floor(Math.log2(count));
  return Array.from({ length: count }, (_, index) => {
    const depth = Math.floor(Math.log2(index + 1));
    const levelStart = 2 ** depth - 1;
    const position = index - levelStart;
    const levelCount = 2 ** depth;
    return {
      index,
      value: values.value[index],
      depth,
      x: ((position + 0.5) / levelCount) * 100,
      y: maxDepth === 0 ? 12 : 3 + (depth / maxDepth) * 18,
    };
  });
});

const edges = computed(() => {
  const list: Array<{ source: HeapNode; target: HeapNode }> = [];
  for (const node of nodes.value) {
    if (node.index === 0) continue;
    const parent = nodes.value[Math.floor((node.index - 1) / 2)];
    if (parent) list.push({ source: parent, target: node });
  }
  return list;
});
</script>

<template>
  <div class="heap-view" data-testid="heap-view" :data-size="values.length">
    <div v-if="nodes.length" class="tree-canvas heap-canvas">
      <svg viewBox="0 0 100 24" role="img" aria-label="heap">
        <line
          v-for="edge in edges"
          :key="`${edge.source.index}-${edge.target.index}`"
          :x1="edge.source.x"
          :y1="edge.source.y"
          :x2="edge.target.x"
          :y2="edge.target.y"
          class="tree-edge"
        />
        <g
          v-for="node in nodes"
          :key="node.index"
          :class="{
            current: selected.has(node.index),
            visited: found.has(node.index),
          }"
        >
          <circle :cx="node.x" :cy="node.y" r="1.8" class="tree-node" />
          <text :x="node.x" :y="node.y + 0.7" text-anchor="middle" class="tree-label">
            {{ fmt(node.value) }}
          </text>
          <text :x="node.x" :y="node.y - 2.8" text-anchor="middle" class="heap-index">{{ node.index }}</text>
        </g>
      </svg>
    </div>
    <div v-else class="empty-state">{{ emptyText }}</div>
    <div class="tree-legend">
      <span class="legend-item current">selected</span>
      <span class="legend-item visited">found</span>
    </div>
  </div>
</template>
