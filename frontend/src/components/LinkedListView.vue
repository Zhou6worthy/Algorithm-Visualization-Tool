<script setup lang="ts">
import { computed } from "vue";
import type { AnimationStep, LinkedListNodeState, VisualState } from "../types";
import { fmt, optionString } from "./state";

const props = defineProps<{
  step: AnimationStep | null;
  state?: VisualState | null;
  options?: Record<string, unknown>;
}>();

const options = computed(() => props.options ?? {});
const list = computed(() => props.state?.linked_list ?? props.step?.state_after.linked_list ?? null);
const byId = computed<Map<string, LinkedListNodeState>>(
  () => new Map((list.value?.nodes ?? []).map((node): [string, LinkedListNodeState] => [node.id, node])),
);
const ordered = computed<LinkedListNodeState[]>(() => {
  const nodes = list.value?.nodes ?? [];
  const head = list.value?.head;
  if (!head || !byId.value.has(head)) return nodes;
  const result: LinkedListNodeState[] = [];
  const seen = new Set<string>();
  let cursor: string | null | undefined = head;
  while (cursor && byId.value.has(cursor) && !seen.has(cursor)) {
    seen.add(cursor);
    const node: LinkedListNodeState = byId.value.get(cursor)!;
    result.push(node);
    cursor = node.next ?? null;
  }
  for (const node of nodes) {
    if (!seen.has(node.id)) result.push(node);
  }
  return result;
});
const visited = computed(() => new Set(list.value?.visited ?? []));
const current = computed(() => list.value?.current ?? null);
const emptyText = computed(() => optionString(options.value, "empty_text", "空链表"));
const title = computed(() => list.value?.title ?? optionString(options.value, "title", "链表"));

function pointerLabels(nodeId: string): string[] {
  return Object.entries(list.value?.pointers ?? {})
    .filter(([, value]) => value === nodeId)
    .map(([name]) => name);
}
</script>

<template>
  <div class="linked-list-view" data-testid="linked-list-view" :data-node-count="ordered.length">
    <div class="structure-name">{{ title }}</div>
    <div v-if="ordered.length" class="linked-list-chain">
      <template v-for="(node, index) in ordered" :key="node.id">
        <div
          class="linked-node"
          :class="{
            current: node.id === current,
            visited: visited.has(node.id),
            highlighted: node.highlighted,
            active: pointerLabels(node.id).length,
          }"
        >
          <span v-if="pointerLabels(node.id).length" class="linked-pointer">{{ pointerLabels(node.id).join(" · ") }}</span>
          <span class="linked-value">{{ fmt(node.value) }}</span>
          <span class="linked-id">{{ node.id }}</span>
        </div>
        <div v-if="index < ordered.length - 1" class="linked-arrow">
          {{ node.next ? "→" : "∅" }}
        </div>
      </template>
    </div>
    <div v-else class="empty-state">{{ emptyText }}</div>
    <div v-if="list?.pointers && Object.keys(list.pointers).length" class="pointer-legend">
      <span v-for="(target, name) in list.pointers" :key="name" class="pill none">
        {{ name }} → {{ target ?? "null" }}
      </span>
    </div>
  </div>
</template>
