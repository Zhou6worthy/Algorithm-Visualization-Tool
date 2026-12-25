<script setup lang="ts">
import { computed } from "vue";
import type { AnimationStep } from "../types";
import { fmt, optionString } from "./state";

const props = defineProps<{
  step: AnimationStep | null;
  options?: Record<string, unknown>;
}>();

const labels: Record<string, string> = {
  init: "初始化",
  compare: "比较",
  swap: "交换",
  update: "更新",
  visit: "访问",
  create: "创建",
  move: "移动",
  mark: "标记",
  push: "入栈",
  pop: "出栈",
  enqueue: "入队",
  dequeue: "出队",
  relax: "松弛",
  found: "命中",
  backtrack: "回溯",
  note: "说明",
  complete: "完成",
  insert: "插入",
  delete: "删除",
  pointer_move: "指针移动",
  range_update: "区间更新",
  dp_update: "DP 更新",
  node_visit: "访问节点",
  edge_visit: "访问边",
  call: "调用",
  return: "返回",
};

const type = computed(() => props.step?.type ?? "note");
const label = computed(() => labels[type.value] ?? type.value);
const targets = computed(() => (props.step?.targets ?? []).map((item) => fmt(item)).join(" · "));
const description = computed(() => props.step?.description ?? "");
const emptyText = computed(() => optionString(props.options ?? {}, "empty_text", "等待执行步骤"));
const codeLine = computed(() => props.step?.code_line ?? null);
</script>

<template>
  <div class="operation-banner" data-testid="operation-banner" :data-operation="type">
    <span class="operation-badge">{{ type }}</span>
    <span class="operation-label">{{ label }}</span>
    <span v-if="targets" class="operation-targets">目标：{{ targets }}</span>
    <span class="operation-description">{{ description || emptyText }}</span>
    <span v-if="codeLine !== null" class="operation-line">code_line {{ codeLine }}</span>
  </div>
</template>
