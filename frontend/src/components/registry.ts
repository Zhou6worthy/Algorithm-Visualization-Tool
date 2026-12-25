import type { Component } from "vue";
import type { AnimationStep, ClassroomStepView, ComponentSpec, VisualState } from "../types";
import ArrayView from "./ArrayView.vue";
import BinaryTreeView from "./BinaryTreeView.vue";
import CallStackView from "./CallStackView.vue";
import CodeView from "./CodeView.vue";
import CustomView from "./CustomView.vue";
import DequeView from "./DequeView.vue";
import DirectedGraphView from "./DirectedGraphView.vue";
import DPTableView from "./DPTableView.vue";
import GraphView from "./GraphView.vue";
import HashMapView from "./HashMapView.vue";
import HeapView from "./HeapView.vue";
import LinkedListView from "./LinkedListView.vue";
import MatrixView from "./MatrixView.vue";
import OperationBanner from "./OperationBanner.vue";
import PathView from "./PathView.vue";
import PointerView from "./PointerView.vue";
import QueueView from "./QueueView.vue";
import RecursionTreeView from "./RecursionTreeView.vue";
import SearchRangeView from "./SearchRangeView.vue";
import SetView from "./SetView.vue";import SlidingWindowView from "./SlidingWindowView.vue";
import StackView from "./StackView.vue";
import StringView from "./StringView.vue";
import TwoPointersView from "./TwoPointersView.vue";
import TreeView from "./TreeView.vue";
import VariableView from "./VariableView.vue";
import WeightedGraphView from "./WeightedGraphView.vue";

export interface VisualContext {
  spec: ComponentSpec;
  step: AnimationStep | null;
  view: ClassroomStepView | null;
  code: string;
  stateBefore: VisualState | null;
  stateAfter: VisualState | null;
  options: Record<string, unknown>;
}

export interface VisualRegistryEntry {
  component: Component;
  props: (context: VisualContext) => Record<string, unknown>;
}

/**
 * ComponentKind -> Vue 组件。
 *
 * 这里只做“声明式映射”，不出现任何算法分支；组件自身只读统一状态。
 * 新增组件时只需在这里增加一项，不需要改 App.vue 的主流程。
 */
export const visualComponentRegistry: Record<string, VisualRegistryEntry> = {
  array: {
    component: ArrayView,
    props: ({ step, stateAfter, options }) => ({ step, state: stateAfter, options }),
  },
  hash_map: {
    component: HashMapView,
    props: ({ step, stateAfter, options }) => ({ step, state: stateAfter, options }),
  },
  variables: {
    component: VariableView,
    props: ({ view, stateAfter, options }) => ({
      view,
      rows:
        view?.variables ??
        (stateAfter?.variables ?? []).map((item) => ({
          label: item.name,
          value: item.value,
          changed: item.changed,
        })),
      options,
    }),
  },
  code: {
    component: CodeView,
    props: ({ step, code, options }) => ({ code, activeLine: step?.code_line ?? null, options }),
  },
  search_range: {
    component: SearchRangeView,
    props: ({ step, stateAfter, options }) => ({ step, state: stateAfter, options }),
  },
  string: {
    component: StringView,
    props: ({ step, stateAfter, options }) => ({ step, state: stateAfter, options }),
  },
  matrix: {
    component: MatrixView,
    props: ({ step, stateAfter, options }) => ({ step, state: stateAfter, options }),
  },
  linked_list: {
    component: LinkedListView,
    props: ({ step, stateAfter, options }) => ({ step, state: stateAfter, options }),
  },
  stack: {
    component: StackView,
    props: ({ step, stateAfter, options }) => ({ step, state: stateAfter, options }),
  },
  queue: {
    component: QueueView,
    props: ({ step, stateAfter, options }) => ({ step, state: stateAfter, options }),
  },
  deque: {
    component: DequeView,
    props: ({ step, stateAfter, options }) => ({ step, state: stateAfter, options }),
  },
  set: {
    component: SetView,
    props: ({ step, stateAfter, options }) => ({ step, state: stateAfter, options }),
  },
  pointers: {
    component: PointerView,
    props: ({ step, stateAfter, options }) => ({ step, state: stateAfter, options }),
  },
  operation: {
    component: OperationBanner,
    props: ({ step, options }) => ({ step, options }),
  },
  tree: {
    component: TreeView,
    props: ({ step, stateAfter, options }) => ({ step, state: stateAfter, options }),
  },
  binary_tree: {
    component: BinaryTreeView,
    props: ({ step, stateAfter, options }) => ({ step, state: stateAfter, options }),
  },
  heap: {
    component: HeapView,
    props: ({ step, stateAfter, options }) => ({ step, state: stateAfter, options }),
  },
  graph: {
    component: GraphView,
    props: ({ step, stateAfter, options }) => ({ step, state: stateAfter, options }),
  },
  directed_graph: {
    component: DirectedGraphView,
    props: ({ step, stateAfter, options }) => ({ step, state: stateAfter, options }),
  },
  weighted_graph: {
    component: WeightedGraphView,
    props: ({ step, stateAfter, options }) => ({ step, state: stateAfter, options }),
  },
  sliding_window: {
    component: SlidingWindowView,
    props: ({ step, stateAfter, options }) => ({ step, state: stateAfter, options }),
  },
  two_pointers: {
    component: TwoPointersView,
    props: ({ step, stateAfter, options }) => ({ step, state: stateAfter, options }),
  },
  dp_table: {
    component: DPTableView,
    props: ({ step, stateAfter, options }) => ({ step, state: stateAfter, options }),
  },
  call_stack: {
    component: CallStackView,
    props: ({ step, stateAfter, options }) => ({ step, state: stateAfter, options }),
  },
  recursion_tree: {
    component: RecursionTreeView,
    props: ({ step, stateAfter, options }) => ({ step, state: stateAfter, options }),
  },
  path: {
    component: PathView,
    props: ({ step, stateAfter, options }) => ({ step, state: stateAfter, options }),
  },
  custom: {
    component: CustomView,
    props: ({ step, stateAfter, options }) => ({ step, state: stateAfter, options }),
  },
};

export function resolveVisualComponent(kind: string): VisualRegistryEntry | null {
  return visualComponentRegistry[kind] ?? null;
}

export function visualComponentKinds(): string[] {
  return Object.keys(visualComponentRegistry);
}
