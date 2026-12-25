<script setup lang="ts">
import { computed } from "vue";
import type { AnimationStep, VisualState } from "../types";
import { layoutTree, fmtNodeValue } from "./treeLayout";
import { optionString } from "./state";

const props = defineProps<{
  step: AnimationStep | null;
  state?: VisualState | null;
  options?: Record<string, unknown>;
}>();

const options = computed(() => props.options ?? {});
const tree = computed(() => props.state?.tree ?? props.step?.state_after.tree ?? null);
const layout = computed(() => layoutTree(tree.value ?? { nodes: [] }));
const visited = computed(() => new Set(tree.value?.visited ?? []));
const frontier = computed(() => new Set(tree.value?.frontier ?? []));
const current = computed(() => tree.value?.current ?? null);
const emptyText = computed(() => optionString(options.value, "empty_text", "空树"));
</script>

<template>
  <div class="tree-view" data-testid="binary-tree-view" :data-node-count="layout.nodes.length">
    <div v-if="layout.nodes.length" class="tree-canvas">
      <svg viewBox="0 0 100 24" role="img" aria-label="binary tree">
        <line
          v-for="edge in layout.edges"
          :key="`${edge.source}-${edge.target}`"
          :x1="edge.x1"
          :y1="edge.y1"
          :x2="edge.x2"
          :y2="edge.y2"
          class="tree-edge"
        />
        <g
          v-for="node in layout.nodes"
          :key="node.id"
          :class="{
            current: node.id === current,
            visited: visited.has(node.id),
            frontier: frontier.has(node.id),
          }"
        >
          <circle :cx="node.x" :cy="node.y" r="1.8" class="tree-node" />
          <text :x="node.x" :y="node.y + 0.7" text-anchor="middle" class="tree-label">
            {{ fmtNodeValue(node.value) }}
          </text>
        </g>
      </svg>
    </div>
    <div v-else class="empty-state">{{ emptyText }}</div>
    <div class="tree-legend">
      <span class="legend-item current">current</span>
      <span class="legend-item visited">visited</span>
      <span class="legend-item frontier">frontier</span>
    </div>
  </div>
</template>
