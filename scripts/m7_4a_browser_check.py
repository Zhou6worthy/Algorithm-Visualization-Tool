"""M7-4A-2 Edge playback check using a real M1 execution trace."""
from __future__ import annotations

import asyncio
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

import httpx
import websockets

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
FRONTEND = ROOT / "frontend"
NODE = Path(r"D:\Program_Files_\nvm\v24.19.0")
EDGE = next((path for path in (
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
) if path.exists()), None)


def port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


class Cdp:
    def __init__(self, ws: Any) -> None:
        self.ws = ws
        self.next_id = 0

    async def call(self, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        self.next_id += 1
        request_id = self.next_id
        await self.ws.send(json.dumps({"id": request_id, "method": method, "params": params or {}}))
        while True:
            message = json.loads(await asyncio.wait_for(self.ws.recv(), timeout=20))
            if message.get("id") == request_id:
                if "error" in message:
                    raise RuntimeError(f"CDP {method}: {message['error']}")
                return message.get("result", {})

    async def js(self, expression: str) -> Any:
        result = await self.call("Runtime.evaluate", {"expression": expression, "returnByValue": True, "awaitPromise": True})
        if result.get("exceptionDetails"):
            raise RuntimeError(f"页面异常：{result['exceptionDetails'].get('text')}")
        return result.get("result", {}).get("value")


async def main() -> int:
    print("Preparing real M1 trace...", flush=True)
    if EDGE is None:
        raise FileNotFoundError("找不到 Microsoft Edge")
    from algoviz.analysis import PlanInterpreter, PlanTraceAdapter
    from algoviz.execution.orchestrator import M1Executor
    from algoviz.protocol.analysis import SemanticPlan
    plan_path = ROOT / "tests/fixtures/m7/valid_parentheses_semantic_plan.json"
    plan = SemanticPlan.model_validate_json(plan_path.read_text(encoding="utf-8"))
    source = (ROOT / "tests/fixtures/m7/valid_parentheses_solution.py").read_text(encoding="utf-8")
    case_text = "([])"
    with tempfile.TemporaryDirectory(prefix="m7_4a_run_", dir=ROOT) as run_dir:
        real_run = M1Executor(run_dir).run_function(
            name="edge_fixture", source=source, style="function", entry_point="is_valid",
            args=[case_text], input_data={"s": case_text}, expected_output=True, check_output=True,
            semantic=PlanInterpreter(plan), trace_adapter=PlanTraceAdapter(plan), algorithm_hint="valid_parentheses",
        )
    if not real_run.execution.validation.trace_verified:
        raise RuntimeError("M1 real execution trace failed validation")
    trace_json = json.dumps(real_run.trace.model_dump(mode="json"), ensure_ascii=False, separators=(",", ":"))
    print("Starting Vite and Edge...", flush=True)

    external_vite_port = os.environ.get("ALGOVIZ_M7_4A_VITE_PORT")
    vite_port, cdp_port = int(external_vite_port) if external_vite_port else port(), port()
    env = os.environ.copy()
    env["PATH"] = str(NODE) + os.pathsep + env.get("PATH", "")
    env["PYTHONIOENCODING"] = "utf-8"
    vite: subprocess.Popen | None = None
    if not external_vite_port:
        vite_entry = FRONTEND / "node_modules/vite/bin/vite.js"
        vite = subprocess.Popen([str(NODE / "node.exe"), str(vite_entry), "--host", "127.0.0.1", "--port", str(vite_port), "--strictPort"], cwd=FRONTEND, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    edge: subprocess.Popen | None = None
    try:
        with tempfile.TemporaryDirectory(prefix="algoviz_m7_4a_edge_", ignore_cleanup_errors=True) as profile:
            edge = subprocess.Popen([
                str(EDGE), "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
                "--disable-extensions", "--disable-sync", "--no-sandbox", "--disable-gpu-sandbox",
                "--remote-allow-origins=*", f"--remote-debugging-port={cdp_port}", f"--user-data-dir={profile}",
                "--window-size=1600,1100", "about:blank",
            ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            vite_ready = False
            for _ in range(120):
                if vite is not None and vite.poll() is not None:
                    raise RuntimeError(f"Vite exited early with code {vite.returncode}")
                try:
                    response = httpx.get(f"http://127.0.0.1:{vite_port}/static/workbench/m7-4a.html", timeout=.5)
                    if response.status_code == 200:
                        vite_ready = True
                        break
                except httpx.HTTPError:
                    await asyncio.sleep(.25)
            if not vite_ready:
                raise TimeoutError("Vite dev server did not respond")
            print("Vite is ready; waiting for Edge CDP...", flush=True)
            page = None
            for _ in range(120):
                try:
                    pages = httpx.get(f"http://127.0.0.1:{cdp_port}/json/list", timeout=.5).json()
                    page = next((item for item in pages if item.get("type") == "page"), None)
                    if page and page.get("webSocketDebuggerUrl"):
                        break
                except Exception:
                    await asyncio.sleep(.2)
            if not page or not page.get("webSocketDebuggerUrl"):
                raise TimeoutError("Edge CDP did not start")
            ws = await websockets.connect(page["webSocketDebuggerUrl"], max_size=20_000_000)
            cdp = Cdp(ws)
            print("Edge connected; loading fixture player...", flush=True)
            await cdp.call("Page.enable")
            await cdp.call("Runtime.enable")
            await cdp.call("Page.addScriptToEvaluateOnNewDocument", {"source": f"window.__M7_4A_TRACE__={trace_json};"})
            await cdp.call("Page.navigate", {"url": f"http://127.0.0.1:{vite_port}/static/workbench/m7-4a.html"})
            for _ in range(200):
                ready = await cdp.js("!!document.querySelector('[data-testid=step-index]')")
                if ready:
                    break
                await asyncio.sleep(.15)
            else:
                raise TimeoutError("M7 fixture player did not render")
            print("Fixture player rendered; checking components...", flush=True)
            checks = []
            checks.append(("五个现有 Vue 组件已挂载", await cdp.js("document.querySelectorAll('.visual-component').length") == 5))
            checks.append(("字符串真实输入渲染", await cdp.js("document.querySelectorAll('[data-kind=string] .string-cell').length") == 4))
            checks.append(("栈状态与首步一致", await cdp.js("document.querySelectorAll('[data-kind=stack] .stack-item').length") == 1))
            checks.append(("变量面板可见", await cdp.js("!!document.querySelector('[data-kind=variables] [data-testid=variable-view] .variable-row')")))
            checks.append(("代码行高亮来自真实步骤", await cdp.js("!!document.querySelector('[data-kind=code] .code-view-line.active')")))
            checks.append(("操作横幅显示 PUSH", await cdp.js("document.querySelector('[data-testid=operation-banner]')?.dataset.operation === 'push'")))
            await cdp.js("document.querySelector('[data-testid=next]').click()")
            checks.append(("下一步栈状态同步更新", await cdp.js("document.querySelectorAll('[data-kind=stack] .stack-item').length") == 2))
            checks.append(("证据事件 ID 可见", bool(await cdp.js("document.querySelector('[data-testid=evidence-ids]')?.textContent.includes('证据事件：')"))))
            await cdp.js("document.querySelector('[data-testid=missing-stack-toggle]').click()")
            checks.append(("缺少 stack 时显示 MissingDataView", await cdp.js("!!document.querySelector('[data-kind=stack] [data-testid=missing-data]')")))
            for name, passed in checks:
                print(f"[{'PASS' if passed else 'FAIL'}] {name}")
            await cdp.call("Page.captureScreenshot", {"format": "png"})
            await ws.close()
            failures = [name for name, passed in checks if not passed]
            if failures:
                raise AssertionError("浏览器检查失败：" + ", ".join(failures))
            return 0
    finally:
        if edge and edge.poll() is None:
            edge.terminate()
            edge.wait(timeout=10)
        if vite is not None and vite.poll() is None:
            vite.terminate()
            vite.wait(timeout=10)


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
