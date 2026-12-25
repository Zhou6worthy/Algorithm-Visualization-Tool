<script setup lang="ts">
import { computed } from "vue";
import type { AnimationStep, VisualState } from "../types";
import { fmt, optionBool, optionString } from "./state";

const props = defineProps<{
  step: AnimationStep | null;
  state?: VisualState | null;
  options?: Record<string, unknown>;
  deque?: boolean;
}>();

const options = computed(() => props.options ?? {});
const queue = computed(() => props.state?.queue ?? props.step?.state_after.queue ?? null);
const items = computed(() => queue.value?.items ?? []);
const front = computed(() => queue.value?.front ?? 0);
const rear = computed(() => queue.value?.rear ?? (items.value.length ? items.value.length - 1 : null));
const deque = computed(() => props.deque ?? optionBool(options.value, "deque", queue.value?.deque ?? false));
const emptyText = computed(() =>
  optionString(options.value, "empty_text", deque.value ? "空双端队列" : "空队列"),
);
const name = computed(() => queue.value?.name ?? optionString(options.value, "name", deque.value ? "deque" : "queue"));
const justEnqueued = computed(() =>
  props.step?.type === "enqueue" || props.step?.type === "push" ? queue.value?.enqueued_index ?? null : null,
);
const justDequeued = computed(() =>
  props.step?.type === "dequeue" || props.step?.type === "pop" ? queue.value?.dequeued_value : null,
);
</script>

<template>
  <div class="queue-view" data-testid="queue-view" :data-size="items.length" :data-deque="deque">
    <div class="structure-name">
      {{ name }}
      <span class="queue-meta">front = {{ front }} · rear = {{ rear ?? "—" }}</span>
    </div>
    <div v-if="items.length" class="queue-track">
      <span v-if="deque" class="queue-end">左端</span>
      <div
        v-for="(item, index) in items"
        :key="index"
        class="queue-item"
        :class="{
          front: index === front,
          rear: index === rear,
          enqueued: justEnqueued !== null && index === justEnqueued,
          dequeued: justDequeued !== null && String(justDequeued) === String(item),
        }"
      >
        <span class="queue-value">{{ fmt(item) }}</span>
        <span class="queue-index">{{ index }}</span>
        <span v-if="index === front" class="queue-label front-label">FRONT</span>
        <span v-if="index === rear && rear !== front" class="queue-label rear-label">REAR</span>
      </div>
      <span v-if="deque" class="queue-end">右端</span>
    </div>
    <div v-else class="empty-state">{{ emptyText }}</div>
    <div v-if="justDequeued !== null && justDequeued !== undefined" class="queue-event">
      dequeue → {{ fmt(justDequeued) }}
    </div>
  </div>
</template>
