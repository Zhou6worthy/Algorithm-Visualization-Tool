<script setup lang="ts">
import { computed } from "vue";
import { optionBool, optionNumber, optionString } from "./state";

const props = defineProps<{
  code: string;
  activeLine?: number | null;
  options?: Record<string, unknown>;
}>();

const options = computed(() => props.options ?? {});
const lines = computed(() => (props.code ? props.code.replace(/\r\n/g, "\n").split("\n") : []));
const windowSize = computed(() => optionNumber(options.value, "window", 0));
const showNumbers = computed(() => optionBool(options.value, "line_numbers", true));
const language = computed(() => optionString(options.value, "language", "python"));
const activeIndex = computed(() => {
  const line = props.activeLine;
  return line && line >= 1 ? line - 1 : -1;
});
const windowStart = computed(() => {
  if (windowSize.value <= 0 || lines.value.length <= windowSize.value) return 0;
  if (activeIndex.value < 0) return 0;
  if (activeIndex.value < windowSize.value) return 0;
  if (activeIndex.value >= lines.value.length - windowSize.value) return lines.value.length - windowSize.value;
  return activeIndex.value - Math.floor(windowSize.value / 2);
});
const visibleLines = computed(() => {
  if (windowSize.value <= 0) return lines.value;
  return lines.value.slice(windowStart.value, windowStart.value + windowSize.value);
});
</script>

<template>
  <div class="code-view" data-testid="code-view" :data-active-line="activeLine ?? ''">
    <div v-if="!lines.length" class="empty-state">暂无源码</div>
    <template v-else>
      <div class="code-view-header">
        <span class="code-lang">{{ language }}</span>
        <span v-if="windowSize > 0" class="code-window">
          {{ windowStart + 1 }}–{{ Math.min(lines.length, windowStart + windowSize) }} / {{ lines.length }}
        </span>
      </div>
      <div class="code-view-body">
        <div
          v-for="(line, index) in visibleLines"
          :key="windowStart + index"
          class="code-view-line"
          :class="{ active: activeLine === windowStart + index + 1 }"
        >
          <span v-if="showNumbers" class="code-view-no">{{ windowStart + index + 1 }}</span>
          <span class="code-view-text">{{ line || " " }}</span>
        </div>
      </div>
    </template>
  </div>
</template>
