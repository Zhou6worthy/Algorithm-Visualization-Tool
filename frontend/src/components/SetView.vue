<script setup lang="ts">
import { computed } from "vue";
import type { AnimationStep, VisualState } from "../types";
import { optionString } from "./state";

const props = defineProps<{
  step: AnimationStep | null;
  state?: VisualState | null;
  options?: Record<string, unknown>;
}>();

const options = computed(() => props.options ?? {});
const setState = computed(() => props.state?.set_state ?? props.step?.state_after.set_state ?? null);
const items = computed(() => setState.value?.items ?? []);
const highlighted = computed(() => new Set(setState.value?.highlighted ?? []));
const lookupKey = computed(() => setState.value?.lookup_key ?? null);
const lookupStatus = computed(() => setState.value?.lookup_status ?? null);
const emptyText = computed(() => optionString(options.value, "empty_text", "{ } 空集合"));
const name = computed(() => setState.value?.name ?? optionString(options.value, "name", "set"));
</script>

<template>
  <div class="set-view" data-testid="set-view" :data-size="items.length">
    <div class="structure-name">{{ name }}</div>
    <div v-if="items.length" class="set-items">
      <span
        v-for="item in items"
        :key="item"
        class="set-chip"
        :class="{ highlighted: highlighted.has(item), hit: lookupStatus === 'hit' && lookupKey === item }"
      >
        {{ item }}
      </span>
    </div>
    <div v-else class="empty-state">{{ emptyText }}</div>
    <div v-if="lookupKey !== null" class="lookup-row">
      <span>查找 <b>{{ lookupKey }}</b> →</span>
      <span class="pill" :class="lookupStatus === 'hit' ? 'hit' : lookupStatus === 'miss' ? 'miss' : 'none'">
        {{ lookupStatus === "hit" ? "HIT" : lookupStatus === "miss" ? "MISS" : "—" }}
      </span>
    </div>
  </div>
</template>
