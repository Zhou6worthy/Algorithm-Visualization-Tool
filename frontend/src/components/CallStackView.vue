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
const stack = computed(() => props.state?.call_stack ?? props.step?.state_after.call_stack ?? null);
const frames = computed(() => [...(stack.value?.frames ?? [])].reverse());
const emptyText = computed(() => optionString(options.value, "empty_text", "调用栈为空"));
</script>

<template>
  <div class="call-stack-view" data-testid="call-stack-view" :data-depth="frames.length">
    <div v-if="frames.length" class="call-frames">
      <div
        v-for="(frame, index) in frames"
        :key="frame.id"
        class="call-frame"
        :class="{ top: index === 0 }"
      >
        <div class="call-frame-head">
          <span class="call-frame-name">{{ frame.function }}()</span>
          <span class="call-frame-line">line {{ frame.line ?? "—" }}</span>
          <span v-if="index === 0" class="pill hit">TOP</span>
        </div>
        <div v-if="frame.locals && Object.keys(frame.locals).length" class="call-frame-locals">
          <span v-for="(value, name) in frame.locals" :key="name" class="call-local">
            {{ name }} = {{ fmt(value) }}
          </span>
        </div>
      </div>
    </div>
    <div v-else class="empty-state">{{ emptyText }}</div>
  </div>
</template>
