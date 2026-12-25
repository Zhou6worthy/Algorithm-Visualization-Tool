import type { AnimationTrace, VisualPlan } from "../types";

export interface GalleryDemo {
  demo_id: string;
  name: string;
  source: "real_execution" | "protocol_sample";
  verified: boolean;
  algorithm: string;
  description: string;
  visual_plan: VisualPlan;
  trace: AnimationTrace;
}

export interface GalleryPayload {
  schema_version: string;
  generated_by: string;
  component_kinds: string[];
  demos: GalleryDemo[];
}
