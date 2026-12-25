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
const matrix = computed(() => props.state?.matrix ?? props.step?.state_after.matrix ?? null);
const table = computed(() => matrix.value?.table ?? []);
const current = computed(() => matrix.value?.current ?? null);
const highlight = computed(() => new Set((matrix.value?.highlight ?? []).map(([r, c]) => `${r},${c}`)));
const path = computed(() => new Set((matrix.value?.path ?? []).map(([r, c]) => `${r},${c}`)));
const dependencies = computed(() => new Set((matrix.value?.dependencies ?? []).map(([r, c]) => `${r},${c}`)));
const emptyText = computed(() => optionString(options.value, "empty_text", "空矩阵"));
const showHeaders = computed(() => options.value.show_headers !== false);
const rowHeaders = computed(() => matrix.value?.row_headers ?? []);
const colHeaders = computed(() => matrix.value?.col_headers ?? []);
const cellNotes = computed(() => matrix.value?.cell_notes ?? {});

function isCurrent(row: number, col: number): boolean {
  return current.value?.[0] === row && current.value?.[1] === col;
}

function note(row: number, col: number): string {
  return cellNotes.value[`${row},${col}`] ?? "";
}
</script>

<template>
  <div class="matrix-view" data-testid="matrix-view" :data-rows="table.length">
    <div v-if="table.length" class="matrix-scroll">
      <table class="matrix-table">
        <thead v-if="showHeaders && colHeaders.length">
          <tr>
            <th class="matrix-corner"></th>
            <th v-for="(header, index) in colHeaders" :key="index">{{ header }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(row, rowIndex) in table" :key="rowIndex">
            <th v-if="showHeaders && rowHeaders.length" class="matrix-row-head">{{ rowHeaders[rowIndex] ?? rowIndex }}</th>
            <td
              v-for="(cell, colIndex) in row"
              :key="colIndex"
              class="matrix-cell"
              :class="{
                current: isCurrent(rowIndex, colIndex),
                highlighted: highlight.has(`${rowIndex},${colIndex}`),
                path: path.has(`${rowIndex},${colIndex}`),
                dependency: dependencies.has(`${rowIndex},${colIndex}`),
              }"
              :title="note(rowIndex, colIndex)"
            >
              {{ fmt(cell) }}
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    <div v-else class="empty-state">{{ emptyText }}</div>
    <div v-if="matrix?.legend?.length" class="matrix-legend">
      <span v-for="item in matrix.legend" :key="item" class="annotation info">{{ item }}</span>
    </div>
  </div>
</template>
