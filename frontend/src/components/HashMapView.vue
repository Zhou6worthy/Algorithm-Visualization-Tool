<script setup lang="ts">
import { computed } from "vue";
import type { AnimationStep, DictState, DictEntryView, VisualState } from "../types";
import { fmt, optionNumber, optionString } from "./state";

const props = defineProps<{
  step: AnimationStep | null;
  state?: VisualState | null;
  options?: Record<string, unknown>;
}>();

const dict = computed<DictState | null>(() => props.state?.dict_state ?? props.step?.state_after.dict_state ?? null);
const entries = computed(() => dict.value?.entries ?? []);
const lookupKey = computed(() => dict.value?.lookup_key ?? null);
const lookupStatus = computed(() => dict.value?.lookup_status ?? null);
const beforeEntries = computed<DictEntryView[]>(() => props.step?.state_before.dict_state?.entries ?? []);
const options = computed(() => props.options ?? {});
const keyHeader = computed(() => optionString(options.value, "key_header", "key"));
const valueHeader = computed(() => optionString(options.value, "value_header", "value"));
const emptyText = computed(() => optionString(options.value, "empty_text", "{ } 空哈希表"));
const hitText = computed(() => optionString(options.value, "hit_text", "HIT"));
const missText = computed(() => optionString(options.value, "miss_text", "MISS"));
const waitingText = computed(() => optionString(options.value, "waiting_text", "等待下一次查找"));
const maxRows = computed(() => optionNumber(options.value, "max_rows", 0));
const visibleEntries = computed(() =>
  maxRows.value > 0 ? entries.value.slice(0, maxRows.value) : entries.value,
);

function isHit(entry: DictEntryView): boolean {
  if (entry.highlighted) return true;
  if (lookupStatus.value === "hit" && String(lookupKey.value) === String(entry.key)) return true;
  return (dict.value?.highlighted_keys ?? []).some((key) => String(key) === String(entry.key));
}

function isFresh(entry: DictEntryView): boolean {
  const type = props.step?.type ?? "";
  if (!["insert", "update", "create"].includes(type)) return false;
  const previous = beforeEntries.value.find((item) => String(item.key) === String(entry.key));
  if (!previous) return true;
  return JSON.stringify(previous.value) !== JSON.stringify(entry.value);
}
</script>

<template>
  <div class="hash-body" data-testid="hash-map-view" :data-entry-count="entries.length">
    <div v-if="!entries.length" class="empty-state">{{ emptyText }}</div>
    <div v-else class="table-scroll">
      <table class="data-table">
        <thead>
          <tr><th>{{ keyHeader }}</th><th>{{ valueHeader }}</th></tr>
        </thead>
        <tbody>
          <tr
            v-for="entry in visibleEntries"
            :key="entry.key"
            :class="{ hit: isHit(entry), fresh: isFresh(entry) }"
          >
            <td>{{ entry.key }}</td>
            <td>{{ fmt(entry.value) }}</td>
          </tr>
        </tbody>
      </table>
      <div v-if="maxRows > 0 && entries.length > maxRows" class="table-more">
        还有 {{ entries.length - maxRows }} 条未显示
      </div>
    </div>
    <div class="lookup-row">
      <template v-if="lookupKey !== null">
        <span>查找 <b>{{ lookupKey }}</b> →</span>
        <span class="pill" :class="lookupStatus === 'hit' ? 'hit' : lookupStatus === 'miss' ? 'miss' : 'none'">
          {{ lookupStatus === "hit" ? hitText : lookupStatus === "miss" ? missText : "—" }}
        </span>
      </template>
      <span v-else class="pill none">{{ waitingText }}</span>
    </div>
  </div>
</template>
