"""无头浏览器 UI 回归：逐页检查布局溢出、关键组件是否渲染、控制台是否报错。

为什么写这个：Streamlit 的样式改动很容易在某个宽度下溢出或把组件挤变形，
人工看截图既慢又容易漏。这里用 Edge 的 DevTools 协议直接把页面跑起来，
在三个视口宽度下量 scrollWidth，并统计超宽元素。

运行：
    python -m scripts.ui_qa            # 需要应用已在 8501 端口运行
    python -m scripts.ui_qa --port 8501
"""
from __future__ import annotations

import argparse
import json
import subprocess
import time
from pathlib import Path

import requests
import websocket  # websocket-client

EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PROFILE = Path(r"D:\churn_tmp\edge_qa_profile")
PAGES = ["项目介绍", "数据概览", "流失分析", "客户分群", "流失预测", "模型评估", "业务建议"]
VIEWPORTS = [(1440, 900), (1024, 768), (390, 844)]

MEASURE_JS = """
(() => {
  const de = document.documentElement;
  const vw = window.innerWidth;
  const overflow = de.scrollWidth - vw;
  const wide = [];
  document.querySelectorAll('body *').forEach(el => {
    const r = el.getBoundingClientRect();
    if (r.width <= 0 || r.height <= 0) return;
    const st = getComputedStyle(el);
    if (st.position === 'fixed' || st.visibility === 'hidden' || st.display === 'none') return;
    // 侧边栏在窄屏会平移收起，属于预期行为，不算溢出
    if (el.closest('[data-testid="stSidebar"]')) return;
    if (el.closest('[data-testid="stElementToolbar"]')) return;
    if (r.right > vw + 2 || r.left < -2) {
      wide.push(((el.className || el.tagName) + '').slice(0, 48));
    }
  });
  const header = document.querySelector('.app-header h1');
  return {
    overflow: overflow,
    wideCount: wide.length,
    wideSample: wide.slice(0, 6),
    title: header ? header.textContent.trim() : null,
    kpiCards: document.querySelectorAll('.kpi-card').length,
    sections: document.querySelectorAll('.section-head').length,
    charts: document.querySelectorAll('.js-plotly-plot').length,
    tables: document.querySelectorAll('[data-testid="stDataFrame"]').length,
    buttons: document.querySelectorAll('.stButton button, [data-testid="stDownloadButton"] button').length,
    navItems: document.querySelectorAll('[data-testid="stSidebar"] [role="radiogroup"] label').length,
    bodyBg: getComputedStyle(document.body).backgroundColor,
    h1Font: header ? getComputedStyle(header).fontFamily : null,
    h1Size: header ? getComputedStyle(header).fontSize : null,
    footer: !!document.querySelector('.app-footer'),
  };
})()
"""

WAIT_TITLE_JS = "document.querySelector('.app-header h1')?.textContent.trim() || ''"

CLICK_JS = """
(() => {
  const labels = [...document.querySelectorAll('[data-testid="stSidebar"] label')];
  const target = labels.find(l => (l.innerText || '').trim() === %s);
  if (!target) return 'notfound:' + labels.length;
  target.click();
  return 'clicked';
})()
"""


class CDP:
    def __init__(self, ws_url: str):
        self.ws = websocket.create_connection(ws_url, timeout=60)
        self._id = 0
        self.errors: list[str] = []

    def send(self, method: str, params: dict | None = None, timeout: float = 40) -> dict:
        self._id += 1
        mid = self._id
        self.ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
        deadline = time.time() + timeout
        while time.time() < deadline:
            msg = json.loads(self.ws.recv())
            if msg.get("method") in ("Log.entryAdded", "Runtime.exceptionThrown"):
                self._capture(msg)
                continue
            if msg.get("id") == mid:
                return msg.get("result", {})
        raise TimeoutError(method)

    def _capture(self, msg: dict) -> None:
        if msg["method"] == "Log.entryAdded":
            entry = msg["params"]["entry"]
            if entry.get("level") == "error":
                self.errors.append(entry.get("text", "")[:200])
        else:
            detail = msg["params"].get("exceptionDetails", {})
            self.errors.append(str(detail.get("text", ""))[:200])

    def eval(self, expr: str):
        res = self.send("Runtime.evaluate", {
            "expression": expr, "returnByValue": True, "awaitPromise": True,
        })
        return res.get("result", {}).get("value")

    def close(self) -> None:
        self.ws.close()


def wait_ready(cdp: CDP, seconds: float = 40) -> bool:
    deadline = time.time() + seconds
    while time.time() < deadline:
        try:
            if cdp.eval("!!document.querySelector('.app-header')"):
                return True
        except Exception:  # noqa: BLE001
            pass
        time.sleep(0.5)
    return False


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8501)
    ap.add_argument("--cdp-port", type=int, default=9333)
    args = ap.parse_args()

    PROFILE.mkdir(parents=True, exist_ok=True)
    proc = subprocess.Popen([
        EDGE, "--headless=new", f"--remote-debugging-port={args.cdp_port}",
        f"--user-data-dir={PROFILE}", "--no-first-run", "--no-default-browser-check",
        "--disable-extensions", "--disable-gpu", "about:blank",
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    report = {"viewports": [f"{w}x{h}" for w, h in VIEWPORTS], "pages": {}, "console_errors": []}
    try:
        ws_url = None
        for _ in range(40):
            try:
                targets = requests.get(f"http://127.0.0.1:{args.cdp_port}/json/list", timeout=2).json()
                pages = [t for t in targets if t.get("type") == "page"]
                if pages:
                    ws_url = pages[0]["webSocketDebuggerUrl"]
                    break
            except Exception:  # noqa: BLE001
                pass
            time.sleep(0.5)
        if not ws_url:
            print("[FAIL] 无法连接 Edge DevTools 协议")
            return 1

        cdp = CDP(ws_url)
        cdp.send("Page.enable")
        cdp.send("Runtime.enable")
        cdp.send("Log.enable")

        w, h = VIEWPORTS[0]
        cdp.send("Emulation.setDeviceMetricsOverride",
                 {"width": w, "height": h, "deviceScaleFactor": 1, "mobile": False})
        cdp.send("Page.navigate", {"url": f"http://localhost:{args.port}/"})
        if not wait_ready(cdp):
            print("[FAIL] 页面 40 秒内没渲染出页头")
            return 1
        time.sleep(2)

        failures = 0
        for page in PAGES:
            clicked = cdp.eval(CLICK_JS % json.dumps(page, ensure_ascii=False))
            # 等页面真正切换完成（SHAP 等重计算页面可能要几秒）
            deadline = time.time() + 25
            while time.time() < deadline:
                if cdp.eval(WAIT_TITLE_JS) == page:
                    break
                time.sleep(0.5)
            # Streamlit 是逐块渲染的：标题先到、图表和卡片后到，留足绘制时间
            time.sleep(4.0)
            page_result = {"clicked": clicked, "viewports": {}}
            for vw, vh in VIEWPORTS:
                cdp.send("Emulation.setDeviceMetricsOverride",
                         {"width": vw, "height": vh, "deviceScaleFactor": 1, "mobile": vw < 600})
                time.sleep(1.1)
                data = cdp.eval(MEASURE_JS) or {}
                page_result["viewports"][f"{vw}x{vh}"] = data
                if data.get("overflow", 0) > 2:
                    failures += 1
                    print(f"[WARN] {page} @ {vw}x{vh} 横向溢出 {data['overflow']}px "
                          f"{data.get('wideSample')}")
            cdp.send("Emulation.setDeviceMetricsOverride",
                     {"width": w, "height": h, "deviceScaleFactor": 1, "mobile": False})
            time.sleep(0.6)
            report["pages"][page] = page_result
            title = page_result["viewports"]["1440x900"].get("title")
            kpi = page_result["viewports"]["1440x900"].get("kpiCards")
            sec = page_result["viewports"]["1440x900"].get("sections")
            print(f"[{'OK ' if title else 'ERR'}] {page:6} 标题={title!r} KPI卡={kpi} 区块={sec} "
                  f"点击={clicked}")

        report["console_errors"] = cdp.errors[:20]
        cdp.close()

        out = Path(__file__).resolve().parents[1] / "reports" / "docs" / "ui_qa_result.json"
        out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\n控制台错误 {len(cdp.errors)} 条；横向溢出告警 {failures} 处")
        print(f"明细已写入 {out}")
        return 0
    finally:
        proc.terminate()


if __name__ == "__main__":
    raise SystemExit(main())
