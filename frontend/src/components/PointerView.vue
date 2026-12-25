<script setup lang="ts">
import { computed } from "vue";
import type { AnimationStep, PointerView, VisualState } from "../types";
import { optionString } from "./state";

const props = defineProps<{
  step: AnimationStep | null;
  state?: VisualState | null;
  options?: Record<string, unknown>;
}>();

const state = computed(() => props.state ?? props.step?.state_after ?? null);
const options = computed(() => props.options ?? {});
const emptyText = computed(() => optionString(options.value, "empty_text", "暂无指针"));

const pointers = computed<PointerView[]>(() => {
  const explicit = state.value?.pointers ?? [];
  if (explicit.length) return explicit;
  const derived: PointerView[] = [];
  for (const [name, index] of Object.entries(state.value?.array?.pointers ?? {})) {
    derived.push({ name, index, kind: "array" });
  }
  for (const [name, index] of Object.entries(state.value?.string?.pointers ?? {})) {
    derived.push({ name, index, kind: "array" });
  }
  for (const [name, target] of Object.entries(state.value?.linked_list?.pointers ?? {})) {
    derived.push({ name, target: target ?? "null", kind: "linked_list" });
  }
  return derived;
});
</script>

<template>
  <div class="pointer-view" data-testid="pointer-view" :data-pointer-count="pointers.length">
    <div v-if="pointers.length" class="pointer-chips">
      <span v-for="pointer in pointers" :key="pointer.name" class="pointer-chip">
        <span class="pointer-name">{{ pointer.name }}</span>
        <span class="pointer-target">{{ pointer.index ?? pointer.target ?? "—" }}</span>
        <span v-if="pointer.label" class="pointer-label">{{ pointer.label }}</span>
      </span>
    </div>
    <div v-else class="empty-state">{{ emptyText }}</div>
    <div v-if="state?.annotations?.length" class="annotation-list">
      <span
        v-for="(annotation, index) in state.annotations"
        :key="index"
        class="annotation"
        :class="annotation.kind ?? 'info'"
      >{{ annotation.text }}</span>
    </div>
  </div>
</template>
