<script setup lang="ts">
import { computed } from "vue";
import type { AnimationStep, ClassroomStepView, ComponentSpec, VisualState } from "../types";
import MissingDataView from "./MissingDataView.vue";
import UnknownView from "./UnknownView.vue";
import { resolveVisualComponent } from "./registry";
import { missingRequiredData, resolveState } from "./state";

const props = defineProps<{
  spec: ComponentSpec;
  step: AnimationStep | null;
  view: ClassroomStepView | null;
  code: string;
  stateBefore?: VisualState | null;
  stateAfter?: VisualState | null;
  options?: Record<string, unknown>;
}>();

const resolved = computed(() => resolveVisualComponent(props.spec.kind));
const title = computed(() => String(props.spec.options?.title ?? props.spec.title ?? props.spec.kind));
const state = computed(() => resolveState(props.step, props.stateAfter));
const mergedOptions = computed(() => ({ ...(props.spec.options ?? {}), ...(props.options ?? {}) }));
const missing = computed(() =>
  missingRequiredData(props.spec.kind, state.value, props.view, props.code),
);
const dynamicProps = computed(() => {
  if (!resolved.value) return {};
  return resolved.value.props({
    spec: props.spec,
    step: props.step,
    view: props.view,
    code: props.code,
    stateBefore: props.stateBefore ?? props.step?.state_before ?? null,
    stateAfter: state.value,
    options: mergedOptions.value,
  });
});
</script>

<template>
  <section
    class="panel visual-panel visual-component"
    :data-kind="spec.kind"
    :data-slot="spec.slot"
    :data-component-id="spec.component_id"
  >
    <div class="panel-heading compact">
      <div>
        <div class="panel-eyebrow">{{ spec.kind.toUpperCase() }}</div>
        <h2>{{ title }}</h2>
      </div>
    </div>
    <MissingDataView v-if="missing" :kind="spec.kind" :reason="missing" />
    <component v-else-if="resolved" :is="resolved.component" v-bind="dynamicProps" />
    <UnknownView v-else :kind="spec.kind" />
  </section>
</template>
