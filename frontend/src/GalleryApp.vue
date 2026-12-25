<script setup lang="ts">
import { computed, onUnmounted, ref, watch } from "vue";
import galleryData from "./gallery/demos.json";
import type { GalleryDemo, GalleryPayload } from "./gallery/types";
import { COMPONENT_CAPABILITIES, findCapability } from "./generated/component-capabilities";
import VisualHost from "./components/VisualHost.vue";

const payload = galleryData as unknown as GalleryPayload;
const demos = payload.demos;
const selectedId = ref(demos[0]?.demo_id ?? "");
const stepIndex = ref(0);
const playing = ref(false);
const speed = ref(1);
let timer: number | undefined;

const selectedDemo = computed<GalleryDemo | null>(
  () => demos.find((item) => item.demo_id === selectedId.value) ?? demos[0] ?? null,
);
const steps = computed(() => selectedDemo.value?.trace.steps ?? []);
const currentStep = computed(() => steps.value[stepIndex.value] ?? null);
const components = computed(() => selectedDemo.value?.visual_plan.components ?? []);
const currentCode = computed(() => selectedDemo.value?.trace.metadata.code ?? "");
const capabilities = computed(() =>
  components.value
    .map((component) => findCapability(component.kind))
    .filter((item): item is NonNullable<typeof item> => Boolean(item)),
);
const componentCount = computed(() => components.value.length);
const sourceLabel = computed(() =>
  selectedDemo.value?.source === "real_execution" ? "真实执行" : "协议示例",
);
const sourceClass = computed(() =>
  selectedDemo.value?.source === "real_execution" ? "ok" : "warn",
);
const progress = computed(() =>
  steps.value.length <= 1 ? 0 : (stepIndex.value / (steps.value.length - 1)) * 100,
);
const realDemos = computed(() => demos.filter((item) => item.source === "real_execution"));
const sampleDemos = computed(() => demos.filter((item) => item.source === "protocol_sample"));
const capabilityCount = computed(() => COMPONENT_CAPABILITIES.length);

function stopTimer(): void {
  if (timer !== undefined) {
    window.clearInterval(timer);
    timer = undefined;
  }
}

function schedule(): void {
  stopTimer();
  if (!playing.value) return;
  const interval = Math.max(120, 1000 / speed.value);
  timer = window.setInterval(() => {
    if (stepIndex.value >= steps.value.length - 1) {
      playing.value = false;
      stopTimer();
      return;
    }
    stepIndex.value += 1;
  }, interval);
}

function selectDemo(id: string): void {
  selectedId.value = id;
  stepIndex.value = 0;
  playing.value = false;
  stopTimer();
}

function nextStep(): void {
  stepIndex.value = Math.min(steps.value.length - 1, stepIndex.value + 1);
}

function prevStep(): void {
  stepIndex.value = Math.max(0, stepIndex.value - 1);
}

function togglePlay(): void {
  if (stepIndex.value >= steps.value.length - 1) stepIndex.value = 0;
  playing.value = !playing.value;
  schedule();
}

function seek(value: string): void {
  stepIndex.value = Number(value);
}

function setSpeed(value: string): void {
  speed.value = Number(value);
  schedule();
}

watch([playing, speed], schedule);
watch(selectedId, () => {
  stepIndex.value = 0;
  playing.value = false;
  stopTimer();
});
onUnmounted(stopTimer);
</script>

<template>
  <div class="gallery-shell" data-testid="gallery">
    <header class="gallery-topbar panel">
      <div class="gallery-brand">
        <div class="brand-mark">M6</div>
        <div>
          <div class="brand-kicker">COMPONENT LAB</div>
          <h1>算法可视化组件实验室</h1>
          <div class="brand-sub">
            同一套 VisualPlan / AnimationTrace 驱动 {{ capabilityCount }} 个机器可读组件能力
          </div>
        </div>
      </div>
      <div class="gallery-top-actions">
        <span class="badge blue">{{ demos.length }} 个演示</span>
        <span class="badge">{{ realDemos.length }} 真实执行</span>
        <a class="ghost-button" href="index.html" data-testid="back-to-workbench">返回工作台</a>
      </div>
    </header>

    <div class="gallery-layout">
      <aside class="gallery-sidebar panel">
        <div class="panel-heading compact">
          <div>
            <div class="panel-eyebrow">DEMOS</div>
            <h2>选择演示</h2>
          </div>
        </div>
        <div class="gallery-group">
          <div class="gallery-group-title">真实执行 · 复用旧 tracer / M2 trace</div>
          <button
            v-for="demo in realDemos"
            :key="demo.demo_id"
            class="gallery-demo"
            :class="{ active: demo.demo_id === selectedId }"
            type="button"
            :data-demo-id="demo.demo_id"
            @click="selectDemo(demo.demo_id)"
          >
            <span>{{ demo.name }}</span>
            <span class="badge ok">real</span>
          </button>
        </div>
        <div class="gallery-group">
          <div class="gallery-group-title">协议示例 · 不是算法执行</div>
          <button
            v-for="demo in sampleDemos"
            :key="demo.demo_id"
            class="gallery-demo"
            :class="{ active: demo.demo_id === selectedId }"
            type="button"
            :data-demo-id="demo.demo_id"
            @click="selectDemo(demo.demo_id)"
          >
            <span>{{ demo.name }}</span>
            <span class="badge warn">sample</span>
          </button>
        </div>
      </aside>

      <main v-if="selectedDemo" class="gallery-main">
        <section class="panel gallery-summary">
          <div class="gallery-summary-head">
            <div>
              <div class="panel-eyebrow">{{ selectedDemo.algorithm }}</div>
              <h2>{{ selectedDemo.name }}</h2>
              <p>{{ selectedDemo.description }}</p>
            </div>
            <div class="gallery-badges">
              <span class="badge" :class="sourceClass" data-testid="gallery-source">{{ sourceLabel }}</span>
              <span class="badge" :class="selectedDemo.verified ? 'ok' : 'warn'">
                {{ selectedDemo.verified ? "轨迹已验证" : "未验证 / 非执行" }}
              </span>
              <span class="badge blue" data-testid="gallery-component-count">
                {{ componentCount }} 个组件
              </span>
            </div>
          </div>
          <div v-if="selectedDemo.source === 'protocol_sample'" class="gallery-warning" data-testid="sample-warning">
            这是组件协议示例：状态由后端显式构造，用于展示组件能力，<b>不是算法执行结果</b>。
          </div>
          <div class="gallery-cap-chips">
            <span
              v-for="capability in capabilities"
              :key="capability.component_kind"
              class="capability-chip"
              :data-kind="capability.component_kind"
            >
              <b>{{ capability.component_name }}</b>
              <span>{{ capability.supported_structures.join(" / ") || "support" }}</span>
            </span>
          </div>
        </section>

        <div class="gallery-grid" data-testid="gallery-visual-grid">
          <VisualHost
            v-for="spec in components"
            :key="spec.component_id"
            :spec="spec"
            :step="currentStep"
            :view="null"
            :code="currentCode"
          />
        </div>

        <section class="panel gallery-playback">
          <div class="gallery-playback-head">
            <div>
              <div class="panel-eyebrow">PLAYBACK</div>
              <h2 data-testid="gallery-step-index">
                步骤 {{ steps.length ? stepIndex + 1 : 0 }} / {{ steps.length }}
              </h2>
            </div>
            <span class="badge blue" data-testid="gallery-step-type">{{ currentStep?.type ?? "—" }}</span>
          </div>
          <p class="step-description">{{ currentStep?.description || "选择演示后逐步查看状态。" }}</p>
          <div class="gallery-controls">
            <button class="ghost-button" type="button" data-testid="gallery-prev" :disabled="stepIndex === 0" @click="prevStep">
              上一步
            </button>
            <button class="primary-button" type="button" data-testid="gallery-play" @click="togglePlay">
              {{ playing ? "暂停" : "自动播放" }}
            </button>
            <button class="ghost-button" type="button" data-testid="gallery-next" :disabled="stepIndex >= steps.length - 1" @click="nextStep">
              下一步
            </button>
            <input
              class="gallery-timeline"
              type="range"
              min="0"
              :max="Math.max(0, steps.length - 1)"
              :value="stepIndex"
              data-testid="gallery-timeline"
              @input="seek(($event.target as HTMLInputElement).value)"
            />
            <span class="timeline-label">{{ progress.toFixed(0) }}%</span>
            <label class="speed-control">
              速度
              <select :value="speed" data-testid="gallery-speed" @change="setSpeed(($event.target as HTMLSelectElement).value)">
                <option :value="0.5">0.5×</option>
                <option :value="1">1×</option>
                <option :value="2">2×</option>
              </select>
            </label>
          </div>
          <div class="step-meta">
            <span>code_line <b>{{ currentStep?.code_line ?? "—" }}</b></span>
            <span>step_id <b>{{ currentStep?.step_id ?? "—" }}</b></span>
            <span>source <b>{{ selectedDemo.source }}</b></span>
          </div>
        </section>

        <section class="panel gallery-catalog" data-testid="capability-catalog">
          <div class="panel-heading compact">
            <div>
              <div class="panel-eyebrow">COMPONENT CAPABILITY REGISTRY</div>
              <h2>机器可读组件能力（{{ capabilityCount }} 项）</h2>
            </div>
          </div>
          <div class="capability-list">
            <div
              v-for="capability in COMPONENT_CAPABILITIES"
              :key="capability.component_kind"
              class="capability-row"
              :data-kind="capability.component_kind"
            >
              <div class="capability-row-head">
                <b>{{ capability.component_name }}</b>
                <code>{{ capability.component_kind }}</code>
                <span class="badge">{{ capability.category }}</span>
              </div>
              <div class="capability-row-body">
                <span>结构：{{ capability.supported_structures.join(", ") || "—" }}</span>
                <span>操作：{{ capability.supported_operations.slice(0, 6).join(", ") }}</span>
                <span>必要数据：{{ capability.required_data.join(", ") || "—" }}</span>
              </div>
            </div>
          </div>
        </section>
      </main>
    </div>
  </div>
</template>
