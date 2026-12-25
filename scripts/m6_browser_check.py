"""M6 real-browser E2E: component lab + workbench regression.

Starts the real FastAPI app with isolated output, drives the built Vue
component lab in headless Edge through CDP, and verifies:
- real execution demos (tree/graph/DP/array) render unified states;
- protocol samples are labelled as non-execution;
- new components render and update on next/prev/timeline/autoplay;
- capability catalog is machine-readable and exposed by API;
- Two Sum / Binary Search workbench still loads with the gallery entry.
"""
from __future__ import annotations

import asyncio
import base64
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import traceback
from pathlib import Path
from typing import Any

import httpx
import websockets

ROOT = Path(__file__).resolve().parent.parent
OUT_ROOT = ROOT / "output" / "m6"
SERVER_OUT = OUT_ROOT / "e2e_data"
SHOT_DIR = OUT_ROOT / "screenshots"
BROWSER_JSON = OUT_ROOT / "browser_check.json"
PORT = 8768
CDP_PORT = 9342
EDGE_CANDIDATES = [
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
]


def free_port(preferred: int, fallback_end: int) -> int:
    for port in [preferred, *range(preferred + 1, fallback_end + 1)]:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    raise RuntimeError(f"找不到可用端口：{preferred}~{fallback_end}")


def edge_path() -> Path:
    for candidate in EDGE_CANDIDATES:
        if candidate.exists():
            return candidate
    raise FileNotFoundError("找不到 Microsoft Edge")


class Cdp:
    def __init__(self, websocket: Any) -> None:
        self.ws = websocket
        self._next_id = 0
        self.events: list[dict[str, Any]] = []

    async def call(self, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        self._next_id += 1
        request_id = self._next_id
        await self.ws.send(json.dumps({"id": request_id, "method": method, "params": params or {}}))
        while True:
            raw = await asyncio.wait_for(self.ws.recv(), timeout=20)
            message = json.loads(raw)
            if message.get("id") == request_id:
                if "error" in message:
                    raise RuntimeError(f"CDP {method} 失败：{message['error']}")
                return message.get("result", {})
            self.events.append(message)

    async def js(self, expression: str) -> Any:
        result = await self.call(
            "Runtime.evaluate",
            {
                "expression": expression,
                "returnByValue": True,
                "awaitPromise": True,
                "userGesture": True,
            },
        )
        if result.get("exceptionDetails"):
            details = result["exceptionDetails"]
            raise RuntimeError(f"页面 JavaScript 异常：{details.get('text')} {details.get('exception')}")
        return result.get("result", {}).get("value")

    async def screenshot(self, name: str) -> str:
        result = await self.call(
            "Page.captureScreenshot",
            {"format": "png", "fromSurface": True, "captureBeyondViewport": False},
        )
        path = SHOT_DIR / name
        path.write_bytes(base64.b64decode(result["data"]))
        return str(path)

    async def close(self) -> None:
        await self.ws.close()


def check(results: list[dict[str, Any]], name: str, condition: bool, detail: Any = None) -> None:
    results.append({"name": name, "passed": bool(condition), "detail": detail})
    print(f"[{'PASS' if condition else 'FAIL'}] {name}" + (f" :: {detail}" if detail is not None else ""))
    if not condition:
        raise AssertionError(f"浏览器检查失败：{name} :: {detail}")


async def wait_js(cdp: Cdp, expression: str, *, timeout: float = 25.0, description: str = "") -> Any:
    deadline = time.time() + timeout
    last: Any = None
    while time.time() < deadline:
        try:
            last = await cdp.js(expression)
            if last:
                return last
        except Exception as exc:  # noqa: BLE001
            last = str(exc)
        await asyncio.sleep(0.15)
    raise TimeoutError(f"等待页面条件超时：{description or expression}；最后值={last!r}")


async def wait_server(client: httpx.Client, timeout: float = 30.0) -> dict:
    deadline = time.time() + timeout
    last = ""
    while time.time() < deadline:
        try:
            response = client.get("/health")
            if response.status_code == 200:
                return response.json()
            last = f"{response.status_code} {response.text[:200]}"
        except Exception as exc:  # noqa: BLE001
            last = str(exc)
        await asyncio.sleep(0.2)
    raise TimeoutError(f"后端没有启动：{last}")


async def click(cdp: Cdp, selector: str) -> None:
    ok = await cdp.js(
        "(() => { const el=document.querySelector(%s); if(!el) return false; el.click(); return true; })()"
        % json.dumps(selector)
    )
    if not ok:
        raise AssertionError(f"找不到可点击元素：{selector}")


async def text(cdp: Cdp, selector: str) -> str:
    return await cdp.js(
        "(() => { const el=document.querySelector(%s); return el ? (el.textContent || '') : ''; })()"
        % json.dumps(selector)
    )


async def run() -> int:
    results: list[dict[str, Any]] = []
    screenshots: list[str] = []
    payload: dict[str, Any] = {
        "checks": results,
        "screenshots": screenshots,
        "server_output": str(SERVER_OUT),
    }
    started = time.time()
    server: subprocess.Popen | None = None
    edge: subprocess.Popen | None = None
    cdp: Cdp | None = None
    profile_dir: Path | None = None
    try:
        global PORT, CDP_PORT
        PORT = free_port(PORT, 8790)
        CDP_PORT = free_port(CDP_PORT, 9400)
        OUT_ROOT.mkdir(parents=True, exist_ok=True)
        SHOT_DIR.mkdir(parents=True, exist_ok=True)
        stale = SHOT_DIR / "99_error.png"
        if stale.exists():
            stale.unlink()
        if SERVER_OUT.exists():
            shutil.rmtree(SERVER_OUT)
        SERVER_OUT.mkdir(parents=True)
        env = os.environ.copy()
        env["ALGOVIZ_OUTPUT"] = str(SERVER_OUT)
        env["PYTHONIOENCODING"] = "utf-8"
        server = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "algoviz.api.app:create_app",
                "--factory",
                "--host",
                "127.0.0.1",
                "--port",
                str(PORT),
                "--log-level",
                "warning",
            ],
            cwd=ROOT,
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        with httpx.Client(base_url=f"http://127.0.0.1:{PORT}", timeout=10) as api:
            health = await wait_server(api)
            check(results, "后端启动并返回 health", health.get("status") == "ok", health.get("version"))
            components = api.get("/api/v1/components").json()
            check(results, "能力目录 API 返回全部组件", len(components) == 27, len(components))
            check(
                results,
                "能力目录包含结构与操作字段",
                all(
                    item["supported_structures"] is not None
                    and item["supported_operations"] is not None
                    and item["required_data"] is not None
                    for item in components
                ),
            )
            filtered = api.get("/api/v1/components", params={"structure": "graph"}).json()
            check(
                results,
                "能力目录可按结构查询",
                {item["component_kind"] for item in filtered} >= {"graph", "directed_graph", "weighted_graph"},
                [item["component_kind"] for item in filtered],
            )
            component_page = api.get("/components")
            check(
                results,
                "FastAPI 提供组件实验室入口",
                component_page.status_code == 200 and "组件实验室" in component_page.text,
                component_page.status_code,
            )
            workbench_page = api.get("/")
            check(
                results,
                "FastAPI 仍提供主工作台",
                workbench_page.status_code == 200 and "AlgoViz Workbench" in workbench_page.text,
                workbench_page.status_code,
            )

        profile_dir = Path(tempfile.mkdtemp(prefix="algoviz_m6_edge_"))
        edge = subprocess.Popen(
            [
                str(edge_path()),
                "--headless=new",
                "--disable-gpu",
                "--no-first-run",
                "--no-default-browser-check",
                "--disable-extensions",
                "--disable-sync",
                "--no-service-autorun",
                "--disable-background-networking",
                "--no-sandbox",
                "--disable-gpu-sandbox",
                "--remote-allow-origins=*",
                f"--remote-debugging-port={CDP_PORT}",
                f"--user-data-dir={profile_dir}",
                "--window-size=1680,1200",
                "about:blank",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        ws_url = None
        await asyncio.sleep(1.5)
        for _ in range(120):
            try:
                targets = httpx.get(f"http://127.0.0.1:{CDP_PORT}/json/list", timeout=1).json()
                pages = [
                    item
                    for item in targets
                    if item.get("type") == "page"
                    and not str(item.get("url", "")).startswith("chrome-extension://")
                ]
                page = next((item for item in pages if item.get("url") == "about:blank"), pages[0])
                ws_url = page.get("webSocketDebuggerUrl")
                if ws_url:
                    break
            except Exception:  # noqa: BLE001
                pass
            await asyncio.sleep(0.1)
        if not ws_url:
            raise TimeoutError("Edge CDP 没有启动")
        websocket = await websockets.connect(ws_url, max_size=40_000_000)
        cdp = Cdp(websocket)
        for attempt in range(3):
            try:
                await asyncio.wait_for(cdp.call("Page.enable"), timeout=8)
                break
            except Exception:
                if attempt == 2:
                    raise
                await asyncio.sleep(1.0)
        await cdp.call("Runtime.enable")
        await cdp.call("Network.enable")
        await cdp.call(
            "Emulation.setDeviceMetricsOverride",
            {"width": 1680, "height": 1200, "deviceScaleFactor": 1, "mobile": False},
        )
        await cdp.call("Page.navigate", {"url": f"http://127.0.0.1:{PORT}/components"})
        await wait_js(
            cdp,
            "document.readyState === 'complete' && !!document.querySelector('[data-testid=gallery]')",
            description="组件实验室加载",
        )
        check(results, "组件实验室 Vue 页面加载", True)
        check(
            results,
            "组件实验室列出全部演示",
            await cdp.js("document.querySelectorAll('.gallery-demo').length") == 21,
            await cdp.js("document.querySelectorAll('.gallery-demo').length"),
        )
        check(
            results,
            "能力目录在前端可读",
            await cdp.js("document.querySelectorAll('[data-testid=capability-catalog] .capability-row').length") == 27,
            await cdp.js("document.querySelectorAll('[data-testid=capability-catalog] .capability-row').length"),
        )
        screenshots.append(await cdp.screenshot("01_gallery_overview.png"))

        # 1. Real tree execution.
        await click(cdp, '[data-demo-id="real_tree_inorder"]')
        await wait_js(
            cdp,
            "document.querySelector('[data-testid=gallery-source]')?.textContent.includes('真实执行')"
            " && !!document.querySelector('.visual-component[data-kind=\"binary_tree\"] .tree-node')",
            description="真实树组件",
        )
        check(
            results,
            "真实树 trace 由 BinaryTreeView 渲染",
            await cdp.js("document.querySelectorAll('.tree-view .tree-node').length") == 7,
            await cdp.js("document.querySelectorAll('.tree-view .tree-node').length"),
        )
        tree_step = await text(cdp, "[data-testid=gallery-step-index]")
        await click(cdp, "[data-testid=gallery-next]")
        check(
            results,
            "树组件状态随 next 更新",
            (await text(cdp, "[data-testid=gallery-step-index]")) != tree_step
            and await cdp.js("!!document.querySelector('.tree-view g.visited, .tree-view g.current')"),
            await text(cdp, "[data-testid=gallery-step-index]"),
        )
        screenshots.append(await cdp.screenshot("02_real_tree.png"))

        # 2. Real weighted graph + path.
        await click(cdp, '[data-demo-id="real_dijkstra"]')
        await wait_js(
            cdp,
            "!!document.querySelector('.visual-component[data-kind=\"weighted_graph\"] .graph-node')",
            description="真实带权图",
        )
        # Dijkstra 的 path 只在最终回溯步骤出现；先跳到时间轴末尾。
        await cdp.js(
            "(() => { const el=document.querySelector('[data-testid=gallery-timeline]');"
            " el.value=el.max; el.dispatchEvent(new Event('input',{bubbles:true})); return true; })()"
        )
        await wait_js(
            cdp,
            "!!document.querySelector('.visual-component[data-kind=\"path\"] .path-chip')",
            description="真实最短路径",
        )
        check(
            results,
            "真实 Dijkstra trace 由 WeightedGraphView + PathView 渲染",
            await cdp.js("document.querySelectorAll('.graph-view .graph-edge').length") >= 5
            and await cdp.js("document.querySelectorAll('.path-view .path-chip').length") >= 2,
            {
                "edges": await cdp.js("document.querySelectorAll('.graph-view .graph-edge').length"),
                "path": await cdp.js("document.querySelectorAll('.path-view .path-chip').length"),
            },
        )
        check(
            results,
            "带权图显示真实边权",
            await cdp.js("[...document.querySelectorAll('.graph-weight')].map(n=>n.textContent).includes('5')"),
            await cdp.js("[...document.querySelectorAll('.graph-weight')].map(n=>n.textContent)"),
        )
        screenshots.append(await cdp.screenshot("03_real_dijkstra.png"))

        # 3. Real DP table.
        await click(cdp, '[data-demo-id="real_knapsack"]')
        await wait_js(
            cdp,
            "!!document.querySelector('[data-testid=dp-table-view] .matrix-cell')",
            description="真实 DP 表",
        )
        check(
            results,
            "真实 DP trace 由 DPTableView 渲染",
            await cdp.js("document.querySelectorAll('[data-testid=dp-table-view] .matrix-cell').length") >= 12,
            await cdp.js("document.querySelectorAll('[data-testid=dp-table-view] .matrix-cell').length"),
        )
        await cdp.js(
            "(() => { const el=document.querySelector('[data-testid=gallery-timeline]');"
            " el.value='3'; el.dispatchEvent(new Event('input',{bubbles:true})); return true; })()"
        )
        before_cells = await cdp.js(
            "[...document.querySelectorAll('.matrix-cell')].map(n=>n.textContent).join(',')"
        )
        await click(cdp, "[data-testid=gallery-next]")
        after_cells = await cdp.js(
            "[...document.querySelectorAll('.matrix-cell')].map(n=>n.textContent).join(',')"
        )
        check(results, "DP 表状态随 next 更新", before_cells != after_cells, {"before": before_cells[:40], "after": after_cells[:40]})
        screenshots.append(await cdp.screenshot("04_real_dp.png"))

        # 4. Protocol samples must be labelled.
        await click(cdp, '[data-demo-id="sample_stack"]')
        await wait_js(cdp, "!!document.querySelector('[data-testid=sample-warning]')", description="协议示例警告")
        check(
            results,
            "协议示例显示非执行警告",
            (await text(cdp, "[data-testid=gallery-source]")).find("协议示例") >= 0
            and (await text(cdp, "[data-testid=sample-warning]")).find("不是算法执行结果") >= 0,
            await text(cdp, "[data-testid=sample-warning]"),
        )
        active_ids = await cdp.js(
            "[...document.querySelectorAll('.gallery-demo.active')].map(el=>el.dataset.demoId)"
        )
        check(results, "侧边栏选中态与主内容一致", active_ids == ["sample_stack"], active_ids)
        await cdp.js(
            "(() => { const el=document.querySelector('[data-testid=gallery-timeline]');"
            " el.value='3'; el.dispatchEvent(new Event('input',{bubbles:true})); return true; })()"
        )
        await wait_js(cdp, "document.querySelectorAll('.stack-item').length === 3", description="栈 push 到 3 个元素")
        check(
            results,
            "StackView 渲染 3 个元素与 TOP",
            await cdp.js("document.querySelectorAll('.stack-item').length") == 3
            and await cdp.js("!!document.querySelector('.stack-item.top')"),
            await cdp.js("document.querySelectorAll('.stack-item').length"),
        )
        await click(cdp, "[data-testid=gallery-prev]")
        check(
            results,
            "上一步恢复栈状态",
            await cdp.js("document.querySelectorAll('.stack-item').length") == 2,
            await cdp.js("document.querySelectorAll('.stack-item').length"),
        )
        screenshots.append(await cdp.screenshot("05_stack_sample.png"))

        # 5. Other new components render from explicit states.
        cases = [
            ("sample_string_window", ".string-view .string-cell", "StringView"),
            ("sample_linked_list", ".linked-list-view .linked-node", "LinkedListView"),
            ("sample_queue", ".queue-view .queue-item", "QueueView"),
            ("sample_deque", ".deque-view .queue-item", "DequeView"),
            ("sample_set", ".set-view .set-chip", "SetView"),
            ("sample_call_stack", ".call-stack-view .call-frame", "CallStackView"),
            ("sample_sliding_window", ".sliding-window-view .window-cell.inside", "SlidingWindowView"),
            ("sample_two_pointers", ".two-pointers-view .two-pointer-card", "TwoPointersView"),
            ("sample_heap", ".heap-view .tree-node", "HeapView"),
            ("sample_path", ".path-view .path-chip", "PathView"),
            ("sample_hash_map", "[data-testid=hash-map-view] .data-table tbody tr", "HashMapView"),
            ("sample_binary_search", "[data-testid=search-range-view]", "SearchRangeView"),
        ]
        for demo_id, selector, label in cases:
            await click(cdp, f'[data-demo-id="{demo_id}"]')
            await cdp.js(
                "(() => { const el=document.querySelector('[data-testid=gallery-timeline]');"
                " el.value=el.max; el.dispatchEvent(new Event('input',{bubbles:true})); return true; })()"
            )
            await wait_js(cdp, f"!!document.querySelector({json.dumps(selector)})", description=label)
            check(results, f"{label} 渲染", True, demo_id)
        active_ids = await cdp.js(
            "[...document.querySelectorAll('.gallery-demo.active')].map(el=>el.dataset.demoId)"
        )
        check(results, "循环选择后侧边栏选中态正确", active_ids == ["sample_binary_search"], active_ids)
        screenshots.append(await cdp.screenshot("06_multi_components.png"))

        # 6. Timeline / autoplay / speed / refresh.
        await click(cdp, '[data-demo-id="sample_linked_list"]')
        await cdp.js(
            "(() => { const el=document.querySelector('[data-testid=gallery-timeline]');"
            " el.value='2'; el.dispatchEvent(new Event('input',{bubbles:true})); return true; })()"
        )
        check(
            results,
            "时间轴跳转到第 3 步",
            (await text(cdp, "[data-testid=gallery-step-index]")).find("3 / 3") >= 0,
            await text(cdp, "[data-testid=gallery-step-index]"),
        )
        await click(cdp, '[data-demo-id="sample_stack"]')
        await click(cdp, "[data-testid=gallery-play]")
        await asyncio.sleep(1.6)
        playing_index = await text(cdp, "[data-testid=gallery-step-index]")
        await click(cdp, "[data-testid=gallery-play]")
        await asyncio.sleep(0.9)
        paused_index = await text(cdp, "[data-testid=gallery-step-index]")
        check(results, "自动播放推进并在暂停后停止", playing_index != "步骤 1 / 5" and playing_index == paused_index, {"playing": playing_index, "paused": paused_index})
        await cdp.js(
            "(() => { const el=document.querySelector('[data-testid=gallery-speed]');"
            " el.value='2'; el.dispatchEvent(new Event('change',{bubbles:true})); return true; })()"
        )
        check(
            results,
            "播放速度可切换",
            await cdp.js("document.querySelector('[data-testid=gallery-speed]').value") == "2",
        )
        screenshots.append(await cdp.screenshot("07_playback.png"))

        await cdp.call("Page.reload", {"ignoreCache": True})
        await wait_js(
            cdp,
            "document.readyState === 'complete' && !!document.querySelector('[data-testid=gallery]')",
            description="刷新组件实验室",
        )
        check(results, "刷新后组件实验室恢复", await cdp.js("document.querySelectorAll('.gallery-demo').length") == 21)

        # 7. Workbench entry and gallery link.
        await cdp.call("Page.navigate", {"url": f"http://127.0.0.1:{PORT}/"})
        await wait_js(
            cdp,
            "document.readyState === 'complete' && !!document.querySelector('[data-testid=gallery-link]')",
            description="主工作台与组件实验室入口",
        )
        check(
            results,
            "主工作台保留 Two Sum / Binary Search 样例入口",
            await cdp.js("!!document.querySelector('[data-testid=welcome-sample-btn]')")
            and await cdp.js("!!document.querySelector('[data-testid=welcome-binary-btn]')"),
        )
        screenshots.append(await cdp.screenshot("08_workbench_link.png"))

        errors = await cdp.js("window.__errors || []")
        check(results, "浏览器无 JavaScript 错误", errors == [], errors)

        payload["passed"] = True
        payload["elapsed_seconds"] = round(time.time() - started, 2)
        payload["edge"] = str(edge_path())
        BROWSER_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
        print(f"\n{len(results)} checks passed, {len(screenshots)} screenshots, elapsed {payload['elapsed_seconds']}s")
        return 0
    except Exception as exc:  # noqa: BLE001
        payload["passed"] = False
        payload["error"] = f"{type(exc).__name__}: {exc}"
        payload["traceback"] = traceback.format_exc()
        payload["elapsed_seconds"] = round(time.time() - started, 2)
        BROWSER_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
        try:
            if cdp is not None:
                await cdp.screenshot("99_error.png")
        except Exception:  # noqa: BLE001
            pass
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 1
    finally:
        if cdp is not None:
            try:
                await cdp.close()
            except Exception:  # noqa: BLE001
                pass
        if server is not None:
            server.terminate()
            try:
                server.wait(timeout=10)
            except subprocess.TimeoutExpired:
                server.kill()
        if edge is not None:
            edge.terminate()
            try:
                edge.wait(timeout=10)
            except subprocess.TimeoutExpired:
                edge.kill()
        if profile_dir is not None:
            shutil.rmtree(profile_dir, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(asyncio.run(run()))
