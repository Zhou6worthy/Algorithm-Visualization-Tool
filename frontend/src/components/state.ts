import type {
  AnimationStep,
  ClassroomStepView,
  ComponentSpec,
  VisualState,
} from "../types";

export interface VisualContext {
  spec: ComponentSpec;
  step: AnimationStep | null;
  view: ClassroomStepView | null;
  code: string;
  stateBefore: VisualState | null;
  stateAfter: VisualState | null;
  options: Record<string, unknown>;
}

/** 统一解析组件输入：优先显式 state，其次 step.state_after。 */
export function resolveState(
  step: AnimationStep | null,
  explicit: VisualState | null | undefined,
): VisualState | null {
  return explicit ?? step?.state_after ?? null;
}

export function fmt(value: unknown): string {
  if (value === null || value === undefined) return "—";
  if (typeof value === "string") return value;
  if (typeof value === "number" || typeof value === "boolean") return String(value);
  try {
    return JSON.stringify(value);
  } catch {
    return String(value);
  }
}

export function asNumber(value: unknown): number | null {
  const parsed = typeof value === "number" ? value : Number(value);
  return Number.isFinite(parsed) ? parsed : null;
}

export function optionString(options: Record<string, unknown>, key: string, fallback = ""): string {
  const value = options[key];
  return typeof value === "string" ? value : value === undefined || value === null ? fallback : String(value);
}

export function optionNumber(options: Record<string, unknown>, key: string, fallback: number): number {
  const value = options[key];
  const parsed = typeof value === "number" ? value : Number(value);
  return Number.isFinite(parsed) ? parsed : fallback;
}

export function optionBool(options: Record<string, unknown>, key: string, fallback = false): boolean {
  const value = options[key];
  return typeof value === "boolean" ? value : fallback;
}

/**
 * 组件所需的状态块。返回 null 表示该组件不依赖某个结构块。
 * 这是“缺少必要数据”显式降级的唯一判定点，组件内部不再各自猜测。
 */
export function requiredBlock(kind: string): keyof VisualState | null {
  switch (kind) {
    case "array":
    case "search_range":
    case "heap":
    case "sliding_window":
    case "two_pointers":
      return "array";
    case "hash_map":
      return "dict_state";
    case "string":
      return "string";
    case "linked_list":
      return "linked_list";
    case "stack":
      return "stack";
    case "queue":
    case "deque":
      return "queue";
    case "set":
      return "set_state";
    case "matrix":
    case "dp_table":
      return "matrix";
    case "tree":
    case "binary_tree":
    case "recursion_tree":
      return "tree";
    case "graph":
    case "directed_graph":
    case "weighted_graph":
      return "graph";
    case "call_stack":
      return "call_stack";
    case "custom":
      return "custom";
    case "path":
      return null;
    default:
      return null;
  }
}

export function missingRequiredData(
  kind: string,
  state: VisualState | null,
  view: ClassroomStepView | null,
  code: string,
): string | null {
  const block = requiredBlock(kind);
  if (block) {
    const value = state?.[block];
    if (value === null || value === undefined) {
      return `组件 ${kind} 需要 VisualState.${String(block)}，当前步骤没有该状态块。`;
    }
    return null;
  }
  if (kind === "variables") {
    const hasView = Boolean(view?.variables?.length);
    const hasState = Boolean(state?.variables?.length);
    if (!hasView && !hasState) {
      return "组件 variables 需要 Profile 投影后的 step view 或 state.variables，当前没有变量数据。";
    }
    return null;
  }
  if (kind === "path" && !state?.graph && !state?.array) {
    return "组件 path 需要 graph.path 或 array.found_indices，当前没有可展示的路径。";
  }
  if (kind === "code" && !code) {
    return "组件 code 需要源码，当前项目没有可用源码。";
  }
  return null;
}
