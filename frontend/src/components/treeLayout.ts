export interface TreeNodeLike {
  id: string;
  value: unknown;
  left?: string | null;
  right?: string | null;
  parent?: string | null;
  depth?: number;
  x?: number;
}

export interface TreeStateLike {
  nodes: TreeNodeLike[];
  root?: string | null;
  visited?: string[];
  current?: string | null;
  frontier?: string[];
}

export interface PositionedTreeNode {
  id: string;
  value: unknown;
  depth: number;
  x: number;
  y: number;
  left?: string | null;
  right?: string | null;
}

export interface TreeLayout {
  nodes: PositionedTreeNode[];
  edges: Array<{ source: string; target: string; x1: number; y1: number; x2: number; y2: number }>;
  maxDepth: number;
}

/**
 * 根据 left/right 真实字段计算层级布局。
 * 不读取算法名称，也不假设节点值的大小关系。
 */
export function layoutTree(state: TreeStateLike): TreeLayout {
  const byId = new Map(state.nodes.map((node) => [node.id, node]));
  const children = new Set<string>();
  for (const node of state.nodes) {
    if (node.left && byId.has(node.left)) children.add(node.left);
    if (node.right && byId.has(node.right)) children.add(node.right);
  }
  const rootId =
    (state.root && byId.has(state.root) ? state.root : null) ??
    state.nodes.find((node) => !children.has(node.id))?.id ??
    state.nodes[0]?.id ??
    null;

  const positions = new Map<string, { x: number; depth: number }>();
  let cursor = 0;
  let maxDepth = 0;
  const seen = new Set<string>();

  function visit(id: string | null | undefined, depth: number): void {
    if (!id || !byId.has(id) || seen.has(id)) return;
    seen.add(id);
    const node = byId.get(id)!;
    visit(node.left, depth + 1);
    positions.set(id, { x: cursor, depth });
    cursor += 1;
    maxDepth = Math.max(maxDepth, depth);
    visit(node.right, depth + 1);
  }

  visit(rootId, 0);
  for (const node of state.nodes) {
    if (!seen.has(node.id)) {
      visit(node.id, 0);
    }
  }

  const width = Math.max(1, cursor - 1);
  const height = Math.max(1, maxDepth);
  const nodes: PositionedTreeNode[] = state.nodes.map((node) => {
    const pos = positions.get(node.id) ?? { x: 0, depth: 0 };
    return {
      id: node.id,
      value: node.value,
      depth: pos.depth,
      x: width === 0 ? 50 : 10 + (pos.x / width) * 80,
      y: maxDepth === 0 ? 12 : 3 + (pos.depth / height) * 18,
      left: node.left,
      right: node.right,
    };
  });
  const positionById = new Map(nodes.map((node) => [node.id, node]));
  const edges: TreeLayout["edges"] = [];
  for (const node of state.nodes) {
    const source = positionById.get(node.id);
    if (!source) continue;
    for (const childId of [node.left, node.right]) {
      if (!childId) continue;
      const target = positionById.get(childId);
      if (!target) continue;
      edges.push({ source: node.id, target: childId, x1: source.x, y1: source.y, x2: target.x, y2: target.y });
    }
  }
  return { nodes, edges, maxDepth };
}

export function fmtNodeValue(value: unknown): string {
  if (value === null || value === undefined) return "—";
  if (typeof value === "string") return value;
  if (typeof value === "number" || typeof value === "boolean") return String(value);
  try {
    return JSON.stringify(value);
  } catch {
    return String(value);
  }
}
