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
const stack = computed(() => props.state?.stack ?? props.step?.state_after.stack ?? null);
const items = computed(() => stack.value?.items ?? []);
const top = computed(() => stack.value?.top ?? (items.value.length ? items.value.length - 1 : null));
const emptyText = computed(() => optionString(options.value, "empty_text", "空栈"));
const name = computed(() => stack.value?.name ?? optionString(options.value, "name", "stack"));
const justPushed = computed(() => props.step?.type === "push" ? stack.value?.pushed_index ?? null : null);
const justPopped = computed(() => props.step?.type === "pop" ? stack.value?.popped_value : null);
</script>

<template>
  <div class="stack-view" data-testid="stack-view" :data-size="items.length">
    <div class="structure-name">{{ name }} · top = {{ top ?? "—" }}</div>
    <div v-if="items.length" class="stack-items">
      <div
        v-for="(item, index) in [...items].reverse()"
        :key="index"
        class="stack-item"
        :class="{
          top: items.length - 1 - index === top,
          pushed: justPushed !== null && items.length - 1 - index === justPushed,
          popped: justPopped !== null && String(justPopped) === String(item),
        }"
      >
        <span class="stack-index">{{ items.length - 1 - index }}</span>
        <span class="stack-value">{{ fmt(item) }}</span>
        <span v-if="items.length - 1 - index === top" class="stack-top">TOP</span>
      </div>
    </div>
    <div v-else class="empty-state">{{ emptyText }}</div>
    <div v-if="justPopped !== null && justPopped !== undefined" class="stack-event">
      pop → {{ fmt(justPopped) }}
    </div>
  </div>
</template>
