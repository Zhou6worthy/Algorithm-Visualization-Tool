import { createApp } from "vue";
import M7FixtureApp from "./M7FixtureApp.vue";
import "./style.css";

declare global {
  interface Window {
    __M7_4A_TRACE__?: import("./types").AnimationTrace;
  }
}

const trace = window.__M7_4A_TRACE__;
if (!trace) {
  document.querySelector<HTMLDivElement>("#app")!.textContent = "缺少真实执行 trace fixture";
} else {
  createApp(M7FixtureApp, { trace }).mount("#app");
}
