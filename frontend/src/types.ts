export type CaseSource = "user" | "ai_generated";
export type RunStatus = "queued" | "running" | "completed" | "failed";

export interface Problem {
  title: string;
  description: string;
  idea: string;
  source: string;
  language: "python";
  algorithm: string;
  source_style: "function" | "leetcode_class";
}

export interface TestCase {
  case_id: string;
  name: string;
  input_data: Record<string, unknown>;
  expected_output: unknown;
  source: CaseSource;
  description: string;
}

export interface ProjectPayload {
  name: string;
  problem: Problem;
  cases: TestCase[];
}

export interface LastRun {
  run_id: string;
  status: RunStatus;
  created_at: string;
  finished_at?: string | null;
}

export interface Project extends ProjectPayload {
  project_id: string;
  created_at: string;
  updated_at: string;
  last_run: LastRun | null;
}

export interface ProjectSummary {
  project_id: string;
  name: string;
  title: string;
  algorithm: string;
  updated_at: string;
  case_count: number;
  last_run_status: RunStatus | null;
}

export interface RunSummary {
  case_count?: number;
  success?: number;
  failed?: number;
  error?: number;
  trace_count?: number;
  steps_total?: number;
}

export interface RunRecord {
  run_id: string;
  project_id: string;
  status: RunStatus;
  created_at: string;
  started_at?: string | null;
  finished_at?: string | null;
  error?: string | null;
  summary: RunSummary;
  project_name: string;
  problem_title: string;
}

export type CaseRunStatus = "pending" | "running" | "success" | "failed" | "error";

export interface CaseRunRecord {
  case_id: string;
  name: string;
  source: CaseSource;
  status: CaseRunStatus;
  expected_output: unknown;
  actual_output: unknown;
  error?: string | null;
  step_count: number;
  execution_trace_id?: string | null;
  animation_trace_id?: string | null;
}

// AnimationTrace / VisualState, intentionally mirrors algoviz.protocol.events.
export interface ArrayState {
  values: Array<string | number>;
  sorted_indices?: number[];
  active_range?: number[] | null;
  pointers?: Record<string, number>;
  target?: unknown;
  found_index?: number | null;
  aux?: unknown[] | null;
  found_indices?: number[];
  selected_indices?: number[];
  visited_indices?: number[];
  inactive_indices?: number[];
}

export interface DictEntryView {
  key: string;
  value: unknown;
  highlighted?: boolean;
}

export interface DictState {
  title?: string;
  entries: DictEntryView[];
  lookup_key?: string | null;
  lookup_status?: "hit" | "miss" | null;
  highlighted_keys?: string[];
}

export interface VariableView {
  name: string;
  type?: string;
  value: string;
  changed?: boolean;
  truncated?: boolean;
}

export interface StringState {
  value: string;
  name?: string;
  pointers?: Record<string, number>;
  active_range?: number[] | null;
  matched_indices?: number[];
  active_indices?: number[];
  pattern?: string | null;
  note?: string | null;
}

export interface LinkedListNodeState {
  id: string;
  value: unknown;
  next?: string | null;
  prev?: string | null;
  x?: number;
  highlighted?: boolean;
}

export interface LinkedListState {
  nodes: LinkedListNodeState[];
  head?: string | null;
  pointers?: Record<string, string | null>;
  current?: string | null;
  visited?: string[];
  title?: string;
}

export interface StackState {
  name?: string;
  items: unknown[];
  top?: number | null;
  pushed_index?: number | null;
  popped_value?: unknown;
}

export interface QueueState {
  name?: string;
  items: unknown[];
  front?: number;
  rear?: number | null;
  enqueued_index?: number | null;
  dequeued_value?: unknown;
  deque?: boolean;
}

export interface SetState {
  name?: string;
  items: string[];
  lookup_key?: string | null;
  lookup_status?: "hit" | "miss" | null;
  highlighted?: string[];
}

export interface CustomState {
  heading?: string;
  note?: string;
  reason?: string;
}

export interface CallStackFrameState {
  id: string;
  function: string;
  line?: number | null;
  locals?: Record<string, string>;
  parent_id?: string | null;
}

export interface CallStackState {
  frames: CallStackFrameState[];
}

export interface PointerView {
  name: string;
  index?: number | string | null;
  target?: string | null;
  label?: string;
  kind?: "array" | "linked_list" | "tree" | "graph" | "generic";
}

export interface Annotation {
  id?: string;
  target?: string;
  text: string;
  kind?: "info" | "warning" | "step" | "complexity";
}

export interface VisualState {
  kind: string;
  array?: ArrayState | null;
  dict_state?: DictState | null;
  string?: StringState | null;
  linked_list?: LinkedListState | null;
  stack?: StackState | null;
  queue?: QueueState | null;
  set_state?: SetState | null;
  custom?: CustomState | null;
  call_stack?: CallStackState | null;
  tree?: {
    nodes: Array<{
      id: string;
      value: unknown;
      left?: string | null;
      right?: string | null;
      parent?: string | null;
      depth?: number;
      x?: number;
    }>;
    root?: string | null;
    visited?: string[];
    current?: string | null;
    frontier?: string[];
  } | null;
  graph?: {
    nodes: Array<{ id: string; label?: string; x?: number; y?: number }>;
    edges: Array<{ source: string; target: string; weight?: number; directed?: boolean; active?: boolean }>;
    visited?: string[];
    frontier?: string[];
    distances?: Record<string, number>;
    current?: string | null;
    path?: string[];
  } | null;
  matrix?: {
    rows: number;
    cols: number;
    table: unknown[][];
    row_headers?: string[];
    col_headers?: string[];
    current?: number[] | null;
    dependencies?: number[][];
    path?: number[][];
    highlight?: number[][];
    legend?: string[];
    cell_notes?: Record<string, string>;
  } | null;
  pointers?: PointerView[];
  annotations?: Annotation[];
  variables?: VariableView[];
  note?: string | null;
}

export interface AnimationStep {
  step_id: number;
  type: string;
  targets: Array<string | number>;
  description: string;
  narration?: string;
  code_line?: number | null;
  duration?: number | null;
  visual_action?: string;
  state_before: VisualState;
  state_after: VisualState;
  meta?: Record<string, unknown>;
}

export interface TraceMetadata {
  algorithm: string;
  title: string;
  category: string;
  visual_kind: string;
  execution_trace_id?: string | null;
  code?: string;
}

export interface AnimationTrace {
  schema_version: string;
  metadata: TraceMetadata;
  steps: AnimationStep[];
  result: Record<string, unknown>;
  verified: boolean;
  verification_notes: string[];
}

export interface StepHint {
  hint_id: string;
  related_step_id: number;
  kind: string;
  title: string;
  explanation: string;
  common_mistake: string;
  question: string;
  answer: string;
  concepts: string[];
}

export interface ClassroomVariable {
  label: string;
  value: string;
  changed: boolean;
}

export interface ClassroomStepView {
  step_id: number;
  variables: ClassroomVariable[];
}

export interface ClassroomCase {
  case_id: string;
  run_id: string;
  name: string;
  source: CaseSource;
  status: CaseRunStatus;
  input_data: Record<string, unknown>;
  expected_output: unknown;
  actual_output: unknown;
  error?: string | null;
  trace: AnimationTrace | null;
  hints: StepHint[];
  step_views: ClassroomStepView[];
}

export interface ComponentSpec {
  component_id: string;
  kind: string;
  slot: string;
  title: string;
  options: Record<string, unknown>;
}

export interface LayoutBox {
  x: number;
  y: number;
  width: number;
  height: number;
}

export interface VisualPlan {
  schema_version: string;
  components: ComponentSpec[];
  slots: Record<string, LayoutBox>;
  theme: string;
}

export interface ClassroomDeck {
  schema_version: string;
  title: string;
  algorithm: string;
  code: string;
  code_language: string;
  visual_plan: VisualPlan;
  cases: ClassroomCase[];
  active_case_id: string;
  default_step_duration: number;
}

export interface ClassroomEnvelope {
  run: RunRecord;
  cases: CaseRunRecord[];
  classroom: ClassroomDeck;
}

export interface ApiError {
  detail?: string;
  message?: string;
}

export interface ComponentCapability {
  component_kind: string;
  component_name: string;
  category: "structure" | "operation" | "execution" | "teaching" | "support";
  supported_structures: string[];
  supported_operations: string[];
  required_data: string[];
  optional_data: string[];
  supported_highlights: string[];
  layout_requirements: {
    preferred_slot: string;
    aspect: "wide" | "square" | "tall" | "free";
    can_share_row: boolean;
    min_width_ratio: number;
  };
  example_usage: string;
  protocol_version: string;
  description: string;
  implemented: boolean;
  exclusive_group?: string | null;
  required_inputs?: string[];
  compatible_components?: string[];
  projection_sources?: string[];
  composition_constraints?: Record<string, unknown>;
}
