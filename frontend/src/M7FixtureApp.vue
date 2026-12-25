<script setup lang="ts">
import { computed, ref } from "vue";
import VisualHost from "./components/VisualHost.vue";
import type { AnimationStep, AnimationTrace, ComponentSpec, VisualState } from "./types";

const props = defineProps<{ trace: AnimationTrace }>();
const index = ref(0);
const missingStack = ref(false);
const specs: ComponentSpec[] = [
  { component_id: "string", kind: "string", slot: "main", title: "输入字符串", options: {} },
  { component_id: "stack", kind: "stack", slot: "aux", title: "真实执行栈", options: {} },
  { component_id: "variables", kind: "variables", slot: "variables", title: "变量快照", options: {} },
  { component_id: "code", kind: "code", slot: "code", title: "源代码", options: {} },
  { component_id: "operation", kind: "operation", slot: "operation", title: "语义步骤", options: {} },
];
const step = computed<AnimationStep | null>(() => props.trace.steps[index.value] ?? null);
const projectedState = computed<VisualState | null>(() => {
  if (!step.value) return null;
  if (!missingStack.value) return step.value.state_after;
  return { ...step.value.state_after, stack: null };
});

function setIndex(value: number) {
  index.value = Math.max(0, Math.min(props.trace.steps.length - 1, value));
}
</script>

<template>
  <main class="m7-fixture">
    <header class="m7-fixture-header">
      <div>
        <div class="panel-eyebrow">M7-4A REAL TRACE PLAYBACK</div>
        <h1>有效括号 · 真实执行回放</h1>
        <p data-testid="trace-source">execution_trace_id: {{ trace.metadata.execution_trace_id }}</p>
      </div>
      <div class="m7-fixture-controls">
        <button data-testid="previous" :disabled="index === 0" @click="setIndex(index - 1)">上一步</button>
        <span data-testid="step-index">{{ index + 1 }} / {{ trace.steps.length }}</span>
        <button data-testid="next" :disabled="index >= trace.steps.length - 1" @click="setIndex(index + 1)">下一步</button>
        <label><input data-testid="missing-stack-toggle" type="checkbox" v-model="missingStack" />模拟缺少 stack 数据</label>
      </div>
    </header>
    <div class="m7-fixture-grid">
      <VisualHost
        v-for="spec in specs"
        :key="spec.component_id"
        :spec="spec"
        :step="step"
        :view="null"
        :code="trace.metadata.code ?? ''"
        :state-before="step?.state_before"
        :state-after="projectedState"
      />
    </div>
    <footer data-testid="evidence-ids">证据事件：{{ (step?.meta?.evidence_event_ids as number[] | undefined)?.join(", ") }}</footer>
  </main>
</template>

<style scoped>
.m7-fixture { max-width: 1440px; margin: 0 auto; padding: 28px; color: #e6edf7; }
.m7-fixture-header { display: flex; justify-content: space-between; align-items: end; gap: 24px; margin-bottom: 20px; }
.m7-fixture-header h1 { margin: 5px 0; }
.m7-fixture-header p { opacity: .7; font-family: monospace; }
.m7-fixture-controls { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
.m7-fixture-controls button { padding: 8px 14px; }
.m7-fixture-controls label { display: flex; gap: 6px; align-items: center; }
.m7-fixture-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.m7-fixture-grid > :nth-child(3), .m7-fixture-grid > :nth-child(4), .m7-fixture-grid > :nth-child(5) { grid-column: span 1; }
.m7-fixture footer { margin-top: 16px; font-family: monospace; }
@media (max-width: 850px) { .m7-fixture-header { align-items: start; flex-direction: column; } .m7-fixture-grid { grid-template-columns: 1fr; } }
</style>
