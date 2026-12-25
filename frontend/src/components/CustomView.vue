<script setup lang="ts">
import { computed } from "vue";
import type { AnimationStep, VisualState } from "../types";

const props = defineProps<{
  step: AnimationStep | null;
  state?: VisualState | null;
  options?: Record<string, unknown>;
}>();

const note = computed(() => {
  const explicit = props.options?.note;
  if (typeof explicit === "string" && explicit) return explicit;
  const customNote = props.state?.custom?.note ?? props.step?.state_after.custom?.note;
  if (typeof customNote === "string" && customNote) return customNote;
  return props.state?.note ?? props.step?.state_after.note ?? "自定义组件没有提供可渲染的状态。";
});
</script>

<template>
  <div class="custom-view" data-testid="custom-view">
    <div class="annotation info">{{ note }}</div>
    <div class="muted small">CUSTOM 是显式 fallback；真实组件应注册到 Component Registry。</div>
  </div>
</template>
