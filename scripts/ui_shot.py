"""用 CDP 给关键页面截图，产物落 reports/ui_preview/，便于人工复核视觉。

用法： python -m scripts.ui_shot            # 全部 7 页 + 移动端
       python -m scripts.ui_shot 业务建议   # 只截指定页（按页名或序号）
"""
from __future__ import annotations

import base64
import json
import subprocess
import sys
import time
from pathlib import Path

import requests
import websocket

EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PROFILE = Path(r"D:\churn_tmp\edge_shot_profile")
OUT = Path(__file__).resolve().parents[1] / "reports" / "ui_preview"
PAGES = ["项目介绍", "数据概览", "流失分析", "客户分群", "流失预测", "模型评估", "业务建议"]

CLICK = """(() => {const l=[...document.querySelectorAll('[data-testid="stSidebar"] label')]
  .find(x=>(x.innerText||'').trim()===%s); if(!l) return 'nf'; l.click(); return 'ok';})()"""


def _cap(send, left: int = 0, width: int = 1440, max_h: int = 2600) -> dict:
    """显式给 clip，从主区左边界起截，避免侧边栏动画/滚动偏移污染画面。"""
    m = send("Page.getLayoutMetrics").get("cssContentSize") or {}
    h = min(int(m.get("height") or 1000), max_h)
    return send("Page.captureScreenshot", {
        "format": "png", "captureBeyondViewport": True,
        "clip": {"x": left, "y": 0, "width": width, "height": h, "scale": 1},
    })


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    PROFILE.mkdir(parents=True, exist_ok=True)
    wanted = sys.argv[1:]
    pages = [p for i, p in enumerate(PAGES, 1)
             if not wanted or p in wanted or str(i) in wanted or f"{i:02d}" in wanted] or PAGES
    with_mobile = not wanted or "mobile" in wanted
    proc = subprocess.Popen([EDGE, "--headless=new", "--remote-debugging-port=9466",
                             f"--user-data-dir={PROFILE}", "--no-first-run",
                             "--hide-scrollbars", "about:blank"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        ws_url = None
        for _ in range(40):
            try:
                t = requests.get("http://127.0.0.1:9466/json/list", timeout=2).json()
                ps = [x for x in t if x.get("type") == "page"]
                if ps:
                    ws_url = ps[0]["webSocketDebuggerUrl"]
                    break
            except Exception:  # noqa: BLE001
                pass
            time.sleep(0.4)
        ws = websocket.create_connection(ws_url, timeout=90)
        i = 0

        def send(m, p=None):
            nonlocal i
            i += 1
            ws.send(json.dumps({"id": i, "method": m, "params": p or {}}))
            while True:
                msg = json.loads(ws.recv())
                if msg.get("id") == i:
                    return msg.get("result", {})

        def ev(e):
            return send("Runtime.evaluate", {"expression": e, "returnByValue": True}) \
                .get("result", {}).get("value")

        send("Page.enable")
        send("Runtime.enable")
        send("Emulation.setDeviceMetricsOverride",
             {"width": 1440, "height": 1000, "deviceScaleFactor": 1, "mobile": False})
        send("Page.navigate", {"url": "http://localhost:8501/"})
        for _ in range(60):
            if ev("!!document.querySelector('.app-header')"):
                break
            time.sleep(0.5)
        time.sleep(4)

        for page in pages:
            idx = PAGES.index(page) + 1
            ev(CLICK % json.dumps(page, ensure_ascii=False))
            deadline = time.time() + 40
            stable = 0
            while time.time() < deadline:
                ready = (ev("document.querySelector('.app-header h1')?.textContent.trim()") == page
                         and ev("document.querySelectorAll('[data-stale=\"true\"],"
                                " [data-testid=\"stSpinner\"]').length") == 0
                         # 侧边栏宽度到位，否则会拍到不到位时的左移画面
                         and (ev("document.querySelector('[data-testid=\"stSidebar\"]')"
                                 "?.clientWidth") or 0) > 300)
                # 连续两次都稳定才截，避免拍到上一页的淡出残影
                stable = stable + 1 if ready else 0
                if stable >= 3:
                    break
                time.sleep(0.6)
            time.sleep(1.2)
            # 侧边栏/主区在切换时有位移动画，回到原点再拍，避免截到偏移画面
            ev("window.scrollTo(0, 0); document.querySelector('.main')?.scrollTo(0, 0); 1")
            time.sleep(0.5)
            # 只截主区，侧边栏宽度受折叠动画影响，不放进主截图
            left = ev("Math.round((document.querySelector('section.main') ||"
                      " document.querySelector('[data-testid=\"stMain\"]'))"
                      "?.getBoundingClientRect().left || 0)") or 0
            shot = _cap(send, left, 1440 - left)
            data = base64.b64decode(shot["data"])
            path = OUT / f"{idx:02d}_{page}.png"
            path.write_bytes(data)
            print(f"{path.name}  {len(data):,} bytes  left={left}")

        # 侧边栏单独来一张，方便看导航样式
        sb = ev("(() => {const b = document.querySelector('[data-testid=\"stSidebar\"]')"
                "?.getBoundingClientRect(); return b ? Math.round(b.width) : 0;})()") or 0
        if sb > 200:
            shot = _cap(send, 0, sb, 1000)
            (OUT / "09_侧边栏.png").write_bytes(base64.b64decode(shot["data"]))
            print("09_侧边栏.png  ok")

        # 移动端一张（只截全部模式或显式要求时）
        if with_mobile:
            send("Emulation.setDeviceMetricsOverride",
                 {"width": 390, "height": 844, "deviceScaleFactor": 2, "mobile": True})
            time.sleep(3)
            shot = _cap(send, 0, 390, 1800)
            (OUT / "08_移动端_业务建议.png").write_bytes(base64.b64decode(shot["data"]))
            print("08_移动端_业务建议.png  ok")
        ws.close()
        return 0
    finally:
        proc.terminate()


if __name__ == "__main__":
    raise SystemExit(main())
