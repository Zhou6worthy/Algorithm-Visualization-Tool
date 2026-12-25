import { describe, expect, it } from "vitest";
import { createSSRApp, h, type Component as VueComponent } from "vue";
import { renderToString } from "vue/server-renderer";
import type {
  AnimationStep,
  ClassroomStepView,
  ComponentSpec,
  VisualState,
} from "../types";
import { COMPONENT_CAPABILITIES } from "../generated/component-capabilities";
import ArrayView from "./ArrayView.vue";
import BinaryTreeView from "./BinaryTreeView.vue";
import CallStackView from "./CallStackView.vue";
import CodeView from "./CodeView.vue";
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
import SetView from "./SetView.vue";
import SlidingWindowView from "./SlidingWindowView.vue";
import StackView from "./StackView.vue";
import StringView from "./StringView.vue";
import TwoPointersView from "./TwoPointersView.vue";
import VariableView from "./VariableView.vue";
import VisualHost from "./VisualHost.vue";
import WeightedGraphView from "./WeightedGraphView.vue";
import {
  resolveVisualComponent,
  visualComponentKinds,
  visualComponentRegistry,
} from "./registry";

function state(overrides: Partial<VisualState> = {}): VisualState {
  return { kind: "array", array: { values: [1, 2, 3] }, ...overrides };
}

function makeStep(overrides: Partial<AnimationStep> = {}): AnimationStep {
  return {
    step_id: 0,
    type: "visit",
    targets: [],
    description: "visit",
    state_before: state(),
    state_after: state(),
    ...overrides,
  };
}

function spec(overrides: Partial<ComponentSpec> = {}): ComponentSpec {
  return {
    component_id: "demo",
    kind: "array",
    slot: "array",
    title: "Demo",
    options: {},
    ...overrides,
  };
}

async function render(component: VueComponent, props: Record<string, unknown>): Promise<string> {
  return renderToString(createSSRApp({ render: () => h(component, props) }));
}

describe("M6 component registry and capability catalog", () => {
  it("registers every component kind used by the capability catalog", () => {
    const catalogKinds = COMPONENT_CAPABILITIES.filter((item) => item.implemented).map(
      (item) => item.component_kind,
    );
    expect(catalogKinds.length).toBeGreaterThan(20);
    for (const kind of catalogKinds) {
      expect(visualComponentKinds(), `missing ${kind}`).toContain(kind);
    }
  });

  it("returns null for an unknown kind and exposes no duplicate ids", () => {
    expect(resolveVisualComponent("not_a_real_component")).toBeNull();
    const kinds = visualComponentKinds();
    expect(new Set(kinds).size).toBe(kinds.length);
    expect(Object.keys(visualComponentRegistry)).toEqual(kinds);
  });

  it("describes every component with machine-readable capability fields", () => {
    for (const item of COMPONENT_CAPABILITIES) {
      expect(item.component_name.length).toBeGreaterThan(0);
      expect(item.protocol_version).toBe("2.0");
      expect(Array.isArray(item.supported_structures)).toBe(true);
      expect(Array.isArray(item.supported_operations)).toBe(true);
      expect(Array.isArray(item.required_data)).toBe(true);
      expect(item.layout_requirements.preferred_slot.length).toBeGreaterThan(0);
      expect(item.example_usage.length).toBeGreaterThan(0);
    }
  });
});

describe("P0 components", () => {
  it("renders array values, indices, pointers, ranges and found highlights", async () => {
    const html = await render(ArrayView, {
      step: makeStep({
        state_after: state({
          array: {
            values: [3, 8, 1],
            pointers: { mid: 1 },
            active_range: [0, 1],
            found_indices: [2],
            target: 8,
          },
        }),
      }),
      options: { active_pointer: "mid", found_text: "已命中" },
    });
    expect(html).toContain(">3<");
    expect(html).toContain(">8<");
    expect(html).toContain("mid = 1");
    expect(html).toContain("in-range");
    expect(html).toContain("found");
    expect(html).toContain("target = 8");
    expect(html).toContain("已命中");
  });

  it("renders an empty array state", async () => {
    const html = await render(ArrayView, {
      step: makeStep({ state_after: state({ array: { values: [] } }) }),
      options: { empty_text: "没有元素" },
    });
    expect(html).toContain("没有元素");
  });

  it("renders hash entries, hit/miss and a fresh insert", async () => {
    const html = await render(HashMapView, {
      step: makeStep({
        type: "update",
        state_before: state({ dict_state: { entries: [] } }),
        state_after: state({
          dict_state: {
            entries: [
              { key: "2", value: 0 },
              { key: "7", value: 1 },
            ],
            lookup_key: "2",
            lookup_status: "hit",
          },
        }),
      }),
    });
    expect(html).toContain(">2<");
    expect(html).toContain(">7<");
    expect(html).toContain("HIT");
    expect(html).toContain("fresh");
  });

  it("renders search range", async () => {
    const html = await render(SearchRangeView, {
      step: makeStep({
        state_after: state({
          array: { values: [1, 3, 5, 7], pointers: { left: 0, mid: 1, right: 2 }, active_range: [0, 2] },
        }),
      }),
    });
    expect(html).toContain("[0, 2]");
    expect(html).toContain("3 个候选");
    expect(html).toContain("mid");
  });

  it("renders projected variable rows without algorithm-specific names", async () => {
    const html = await render(VariableView, {
      view: { step_id: 0, variables: [] } as ClassroomStepView,
      rows: [
        { label: "alpha", value: "1", changed: true },
        { label: "beta", value: "2" },
      ],
    });
    expect(html).toContain("alpha");
    expect(html).toContain("changed");
    expect(html).not.toContain("need");
  });

  it("renders code with active line, line numbers and window scrolling", async () => {
    const code = Array.from({ length: 30 }, (_, index) => `line ${index + 1}`).join("\n");
    const html = await render(CodeView, {
      code,
      activeLine: 20,
      options: { window: 6, language: "python" },
    });
    expect(html).toContain("python");
    expect(html).toContain("18");
    expect(html).toContain("line 20");
    expect(html).toContain("active");
    expect(html).not.toContain("line 2\n");
  });
});

describe("P1 linear structure components", () => {
  it("renders string cells, pointers and matched indices", async () => {
    const html = await render(StringView, {
      step: makeStep({
        state_after: state({
          kind: "string",
          string: {
            value: "abcabcbb",
            pointers: { left: 0, right: 2 },
            active_range: [0, 2],
            matched_indices: [2],
            pattern: "abc",
          },
        }),
      }),
    });
    expect(html).toContain("a");
    expect(html).toContain("left=0");
    expect(html).toContain("matched");
    expect(html).toContain("pattern = abc");
  });

  it("renders linked list order, pointers and empty state", async () => {
    const html = await render(LinkedListView, {
      step: makeStep({
        state_after: state({
          kind: "linked_list",
          linked_list: {
            head: "n1",
            nodes: [
              { id: "n1", value: 1, next: "n2" },
              { id: "n2", value: 2, next: null },
            ],
            pointers: { cur: "n1" },
          },
        }),
      }),
    });
    expect(html).toContain(">1<");
    expect(html).toContain(">2<");
    expect(html).toContain("cur");
    expect(html).toContain("→");
    const empty = await render(LinkedListView, {
      step: makeStep({ state_after: state({ kind: "linked_list", linked_list: { nodes: [] } }) }),
    });
    expect(empty).toContain("空链表");
  });

  it("renders stack top and push/pop markers", async () => {
    const html = await render(StackView, {
      step: makeStep({
        type: "push",
        state_after: state({
          kind: "stack",
          stack: { items: [1, 2, 3], top: 2, pushed_index: 2 },
        }),
      }),
    });
    expect(html).toContain("TOP");
    expect(html).toContain("pushed");
    expect(html).toContain("top = 2");
  });

  it("renders queue, deque and empty state", async () => {
    const html = await render(QueueView, {
      step: makeStep({
        type: "enqueue",
        state_after: state({
          kind: "queue",
          queue: { items: [4, 5, 6], front: 0, rear: 2, enqueued_index: 2 },
        }),
      }),
    });
    expect(html).toContain("FRONT");
    expect(html).toContain("enqueued");
    const deque = await render(DequeView, {
      step: makeStep({
        state_after: state({ kind: "queue", queue: { items: [1, 2], front: 0, rear: 1, deque: true } }),
      }),
    });
    expect(deque).toContain("左端");
    expect(deque).toContain("右端");
  });

  it("renders sets and lookup state", async () => {
    const html = await render(SetView, {
      step: makeStep({
        state_after: state({
          kind: "set",
          set_state: { items: ["a", "b"], lookup_key: "a", lookup_status: "hit", highlighted: ["a"] },
        }),
      }),
    });
    expect(html).toContain("a");
    expect(html).toContain("HIT");
    expect(html).toContain("highlighted");
  });

  it("renders generic pointers and annotations", async () => {
    const html = await render(PointerView, {
      step: makeStep({
        state_after: state({
          pointers: [
            { name: "i", index: 1, kind: "array" },
            { name: "node", target: "n2", kind: "linked_list" },
          ],
          annotations: [{ text: "look here", kind: "step" }],
        }),
      }),
    });
    expect(html).toContain("i");
    expect(html).toContain("node");
    expect(html).toContain("look here");
  });

  it("renders a generic operation banner", async () => {
    const html = await render(OperationBanner, {
      step: makeStep({ type: "pointer_move", targets: ["left"], description: "left 右移" }),
    });
    expect(html).toContain("pointer_move");
    expect(html).toContain("指针移动");
    expect(html).toContain("left 右移");
  });
});

describe("P2 tree and graph components", () => {
  it("renders a binary tree and highlights current/visited/frontier", async () => {
    const html = await render(BinaryTreeView, {
      step: makeStep({
        state_after: state({
          kind: "tree",
          tree: {
            root: "a",
            nodes: [
              { id: "a", value: 4, left: "b", right: "c" },
              { id: "b", value: 2 },
              { id: "c", value: 6 },
            ],
            current: "b",
            visited: ["a"],
            frontier: ["c"],
          },
        }),
      }),
    });
    expect(html).toContain("binary-tree-view");
    expect(html).toContain("tree-node");
    expect(html).toContain("current");
    expect(html).toContain("frontier");
  });

  it("renders a heap from array data", async () => {
    const html = await render(HeapView, {
      step: makeStep({ state_after: state({ array: { values: [9, 7, 8, 3, 5], selected_indices: [0] } }) }),
    });
    expect(html).toContain("heap-view");
    expect(html).toContain("tree-node");
    expect(html).toContain("current");
  });

  it("expresses the same swap operation through array and heap components", async () => {
    const swapStep = makeStep({
      type: "swap",
      targets: [0, 1],
      state_after: state({
        array: { values: [7, 9, 8], selected_indices: [0, 1] },
      }),
    });
    const arrayHtml = await render(ArrayView, { step: swapStep });
    const heapHtml = await render(HeapView, { step: swapStep });
    expect(arrayHtml).toContain("array-view");
    expect(arrayHtml).toContain("selected");
    expect(heapHtml).toContain("heap-view");
    expect(heapHtml).toContain("tree-node");
  });

  it("renders graph, directed and weighted presets", async () => {
    const graphState = state({
      kind: "graph",
      graph: {
        nodes: [
          { id: "A", label: "A", x: 0, y: 0 },
          { id: "B", label: "B", x: 10, y: 10 },
        ],
        edges: [{ source: "A", target: "B", weight: 4, directed: true, active: true }],
        visited: ["A"],
        path: ["A", "B"],
      },
    });
    const html = await render(GraphView, { step: makeStep({ state_after: graphState }) });
    expect(html).toContain("graph-view");
    expect(html).toContain("4");
    expect(html).toContain("path");
    const directed = await render(DirectedGraphView, { step: makeStep({ state_after: graphState }) });
    expect(directed).toContain('data-directed="true"');
    const weighted = await render(WeightedGraphView, { step: makeStep({ state_after: graphState }) });
    expect(weighted).toContain("weighted-graph-view");
  });
});

describe("P3 algorithm expression components", () => {
  it("renders matrix and DP table", async () => {
    const matrixState = state({
      kind: "matrix",
      matrix: {
        rows: 2,
        cols: 2,
        table: [[0, 1], [2, 3]],
        row_headers: ["r0", "r1"],
        col_headers: ["c0", "c1"],
        current: [1, 1],
        path: [[1, 1]],
        highlight: [[0, 1]],
        legend: ["dp"],
      },
    });
    const html = await render(MatrixView, { step: makeStep({ state_after: matrixState }) });
    expect(html).toContain("matrix-view");
    expect(html).toContain("c0");
    expect(html).toContain("current");
    const dp = await render(DPTableView, { step: makeStep({ state_after: matrixState }) });
    expect(dp).toContain("dp-table-view");
    expect(dp).toContain("回溯路径");
  });

  it("renders call stack frames", async () => {
    const html = await render(CallStackView, {
      step: makeStep({
        state_after: state({
          kind: "call_stack",
          call_stack: {
            frames: [
              { id: "f1", function: "solve", line: 3, locals: { n: "2" } },
              { id: "f2", function: "solve", line: 5 },
            ],
          },
        }),
      }),
    });
    expect(html).toContain("solve()");
    expect(html).toContain("line 5");
    expect(html).toContain("TOP");
    expect(html).toContain("n = 2");
  });

  it("renders recursion tree preset", async () => {
    const html = await render(RecursionTreeView, {
      step: makeStep({
        state_after: state({
          kind: "tree",
          tree: { root: "a", nodes: [{ id: "a", value: "solve(2)" }] },
        }),
      }),
    });
    expect(html).toContain("recursion-tree-view");
    expect(html).toContain("tree-node");
  });

  it("renders path from graph and array found indices", async () => {
    const graphPath = await render(PathView, {
      step: makeStep({
        state_after: state({
          kind: "graph",
          graph: {
            nodes: [{ id: "A", label: "A" }, { id: "B", label: "B" }],
            edges: [{ source: "A", target: "B", weight: 2 }],
            path: ["A", "B"],
          },
        }),
      }),
    });
    expect(graphPath).toContain("A");
    expect(graphPath).toContain("B");
    expect(graphPath).toContain("路径权重合计 2");
    const arrayPath = await render(PathView, {
      step: makeStep({ state_after: state({ array: { values: [1, 2], found_indices: [1] } }) }),
    });
    expect(arrayPath).toContain("[1] 2");
  });

  it("renders sliding window and two pointers", async () => {
    const window = await render(SlidingWindowView, {
      step: makeStep({
        state_after: state({
          array: { values: [1, 2, 3, 4], active_range: [1, 2], pointers: { left: 1, right: 2 } },
        }),
      }),
    });
    expect(window).toContain("sliding-window-view");
    expect(window).toContain("窗口长度");
    expect(window).toContain("2, 3");
    const two = await render(TwoPointersView, {
      step: makeStep({
        state_after: state({ array: { values: [1, 2, 3], pointers: { left: 0, right: 2 } } }),
      }),
    });
    expect(two).toContain("two-pointers-view");
    expect(two).toContain("距离");
    expect(two).toContain("2");
  });
});

describe("VisualHost dynamic assembly and explicit failures", () => {
  it("renders two different components from one VisualPlan-like context", async () => {
    const html = await render(
      {
        render: () =>
          h("div", [
            h(VisualHost, {
              spec: spec({ component_id: "a", kind: "array", slot: "array" }),
              step: makeStep(),
              view: null,
              code: "",
            }),
            h(VisualHost, {
              spec: spec({ component_id: "b", kind: "code", slot: "code" }),
              step: makeStep({ code_line: 2 }),
              view: null,
              code: "a\nb",
            }),
          ]),
      },
      {},
    );
    expect(html).toContain('data-kind="array"');
    expect(html).toContain('data-kind="code"');
    expect(html).toContain("active");
  });

  it("shows an explicit unknown component error", async () => {
    const html = await render(VisualHost, {
      spec: spec({ component_id: "x", kind: "not_a_real_component", slot: "array" }),
      step: makeStep(),
      view: null,
      code: "",
    });
    expect(html).toContain("未知视觉组件");
  });

  it("shows an explicit missing-data state instead of fabricating values", async () => {
    const html = await render(VisualHost, {
      spec: spec({ component_id: "s", kind: "string", slot: "array" }),
      step: makeStep(),
      view: null,
      code: "",
    });
    expect(html).toContain("缺少必要数据");
    expect(html).toContain("VisualState.string");
  });
});
