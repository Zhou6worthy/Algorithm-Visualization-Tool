<script setup lang="ts">
import { computed, useId } from "vue";
import type { AnimationStep, VisualState } from "../types";
import { optionBool, optionString } from "./state";

const props = defineProps<{
  step: AnimationStep | null;
  state?: VisualState | null;
  options?: Record<string, unknown>;
}>();

const options = computed(() => props.options ?? {});
const graph = computed(() => props.state?.graph ?? props.step?.state_after.graph ?? null);
const emptyText = computed(() => optionString(options.value, "empty_text", "空图"));
const showWeights = computed(
  () => optionBool(options.value, "show_weights", (graph.value?.edges ?? []).some((edge) => Number(edge.weight ?? 1) !== 1)),
);
const forceDirected = computed(
  () => optionBool(options.value, "directed", (graph.value?.edges ?? []).some((edge) => edge.directed)),
);
const markerId = `graph-arrow-${useId().replace(/[^A-Za-z0-9_-]/g, "")}`;

const nodes = computed(() => graph.value?.nodes ?? []);
const rawEdges = computed(() => graph.value?.edges ?? []);

const positions = computed(() => {
  const list = nodes.value;
  if (!list.length) return new Map<string, { x: number; y: number }>();
  const hasCoords = list.some((node) => Number(node.x) !== 0 || Number(node.y) !== 0);
  const map = new Map<string, { x: number; y: number }>();
  if (!hasCoords) {
    list.forEach((node, index) => {
      const angle = (2 * Math.PI * index) / list.length - Math.PI / 2;
      map.set(node.id, { x: 50 + 38 * Math.cos(angle), y: 12 + 8.5 * Math.sin(angle) });
    });
    return map;
  }
  const xs = list.map((node) => Number(node.x ?? 0));
  const ys = list.map((node) => Number(node.y ?? 0));
  const minX = Math.min(...xs);
  const maxX = Math.max(...xs);
  const minY = Math.min(...ys);
  const maxY = Math.max(...ys);
  const spanX = maxX - minX || 1;
  const spanY = maxY - minY || 1;
  for (const node of list) {
    map.set(node.id, {
      x: 10 + ((Number(node.x ?? 0) - minX) / spanX) * 80,
      y: 3 + ((Number(node.y ?? 0) - minY) / spanY) * 18,
    });
  }
  return map;
});

const edges = computed(() =>
  rawEdges.value
    .map((edge) => {
      const source = positions.value.get(edge.source);
      const target = positions.value.get(edge.target);
      if (!source || !target) return null;
      return { ...edge, x1: source.x, y1: source.y, x2: target.x, y2: target.y };
    })
    .filter(Boolean) as Array<{
      source: string;
      target: string;
      weight?: number;
      directed?: boolean;
      active?: boolean;
      x1: number;
      y1: number;
      x2: number;
      y2: number;
    }>,
);

const visited = computed(() => new Set(graph.value?.visited ?? []));
const frontier = computed(() => new Set(graph.value?.frontier ?? []));
const path = computed(() => new Set(graph.value?.path ?? []));
const current = computed(() => graph.value?.current ?? null);
const pathEdges = computed(() => {
  const sequence = graph.value?.path ?? [];
  const pairs = new Set<string>();
  for (let index = 0; index < sequence.length - 1; index += 1) {
    pairs.add(`${sequence[index]}->${sequence[index + 1]}`);
    pairs.add(`${sequence[index + 1]}->${sequence[index]}`);
  }
  return pairs;
});
const labelOf = computed(() => new Map(nodes.value.map((node) => [node.id, node.label || node.id])));

function edgeOnPath(edge: { source: string; target: string }): boolean {
  return pathEdges.value.has(`${edge.source}->${edge.target}`);
}
</script>

<template>
  <div class="graph-view" data-testid="graph-view" :data-node-count="nodes.length" :data-directed="forceDirected">
    <div v-if="nodes.length" class="graph-canvas">
      <svg viewBox="0 0 100 24" role="img" aria-label="graph">
        <defs>
          <marker :id="markerId" markerWidth="3" markerHeight="3" refX="2.5" refY="1.5" orient="auto">
            <path d="M0,0 L3,1.5 L0,3 Z" class="graph-arrow" />
          </marker>
        </defs>
        <line
          v-for="(edge, index) in edges"
          :key="`${edge.source}-${edge.target}-${index}`"
          :x1="edge.x1"
          :y1="edge.y1"
          :x2="edge.x2"
          :y2="edge.y2"
          class="graph-edge"
          :class="{ active: edge.active, path: edgeOnPath(edge) }"
          :marker-end="forceDirected || edge.directed ? `url(#${markerId})` : undefined"
        />
        <text
          v-for="(edge, index) in edges"
          v-show="showWeights"
          :key="`w-${edge.source}-${edge.target}-${index}`"
          :x="(edge.x1 + edge.x2) / 2"
          :y="(edge.y1 + edge.y2) / 2 - 0.7"
          text-anchor="middle"
          class="graph-weight"
        >{{ edge.weight ?? 1 }}</text>
        <g
          v-for="node in nodes"
          :key="node.id"
          :class="{
            current: node.id === current,
            visited: visited.has(node.id),
            frontier: frontier.has(node.id),
            path: path.has(node.id),
          }"
        >
          <circle
            :cx="positions.get(node.id)?.x ?? 50"
            :cy="positions.get(node.id)?.y ?? 12"
            r="1.8"
            class="graph-node"
          />
          <text
            :x="positions.get(node.id)?.x ?? 50"
            :y="(positions.get(node.id)?.y ?? 12) + 0.7"
            text-anchor="middle"
            class="graph-label"
          >{{ labelOf.get(node.id) }}</text>
        </g>
      </svg>
    </div>
    <div v-else class="empty-state">{{ emptyText }}</div>
    <div class="graph-legend">
      <span class="legend-item current">current</span>
      <span class="legend-item visited">visited</span>
      <span class="legend-item frontier">frontier</span>
      <span class="legend-item path">path</span>
      <span v-if="forceDirected" class="legend-item">directed</span>
      <span v-if="showWeights" class="legend-item">weighted</span>
    </div>
  </div>
</template>
