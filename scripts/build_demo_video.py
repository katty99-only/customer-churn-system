# -*- coding: utf-8 -*-
"""重建演示视频：按 reports/demo/scenes.json 把画面帧 + 旁白合成 1920x1080 MP4。

前置：
  - `reports/demo/scenes.json`（每幕的画帧、旁白文件、时长、字幕）
  - `reports/demo/vo/*.mp3`（旁白，已随仓库提交）
  - `reports/ui_preview/*.png`、`reports/powerbi/page*.png`（截图，先跑 scripts/ui_shot.py）
  - `pip install imageio-ffmpeg pillow openpyxl`（ffmpeg 由 imageio-ffmpeg 自带，不入 PATH）

用法：
  python -m scripts.build_demo_video            # 生成帧 + 合成视频
  python -m scripts.build_demo_video --frames   # 只出帧，不合成
"""
from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

import pandas as pd
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "reports" / "demo"
CACHE = DEMO / ".build"
OUT_MP4 = DEMO / "客户流失分析系统_演示视频.mp4"

W, H = 1920, 1080
BG = (11, 18, 32)
ACCENT = (37, 99, 235)
MUTED = (148, 163, 184)
WHITE = (241, 245, 249)
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"
FONT_REG = r"C:\Windows\Fonts\msyh.ttc"

# 每幕取自哪张图；cover / card_list / powerbi_two_up 为特殊画帧
SOURCE = {
    "f01": ("cover", None),
    "f02": ("reports/ui_preview/02_数据概览.png", None),
    "f03": ("reports/ui_preview/03_流失分析.png", None),
    "f04": ("reports/ui_preview/04_客户分群.png", None),
    "f05": ("reports/ui_preview/05_流失预测.png", None),
    "f06": ("card_list", None),
    "f07": ("reports/ui_preview/07_业务建议.png", None),
    "f08": ("reports/ui_preview/06_模型评估.png", None),
    "f09": ("powerbi_two_up", None),
    "f10": ("reports/figures/00_architecture.png", None),
}
BOX = {
    "f01": (0, 0), "f02": (1650, 720), "f03": (1650, 720), "f04": (1650, 720),
    "f05": (1650, 720), "f06": (1560, 660), "f07": (1650, 720), "f08": (1650, 720),
    "f09": (1700, 640), "f10": (1650, 560),
}


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)


def rounded(img: Image.Image, radius: int = 14, shadow: int = 26) -> Image.Image:
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        [0, 0, img.size[0] - 1, img.size[1] - 1], radius=radius, fill=255)
    out = Image.new("RGBA", (img.size[0] + shadow * 2, img.size[1] + shadow * 2), (0, 0, 0, 0))
    sh = Image.new("RGBA", out.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle(
        [shadow, shadow, shadow + img.size[0], shadow + img.size[1]],
        radius=radius, fill=(0, 0, 0, 120))
    out = Image.alpha_composite(out, sh.filter(ImageFilter.GaussianBlur(shadow / 2)))
    body = img.convert("RGBA")
    body.putalpha(mask)
    out.paste(body, (shadow, shadow), body)
    return out


def _wrap_segments(text: str, max_w: int, ft) -> list[str]:
    """按「；」分段装行，段内不断字。"""
    lines, cur = [], ""
    for seg in str(text).split("；"):
        cand = seg if not cur else cur + "；" + seg
        if ft.getlength(cand) > max_w and cur:
            lines.append(cur + "；")
            cur = seg
        else:
            cur = cand
    if cur:
        lines.append(cur)
    return lines


def list_card() -> Image.Image:
    """把风险名单前 6 行渲染成干净的表格卡片（用于「每行带主因」那一幕）。"""
    src = sorted((ROOT / "reports" / "risk_list").glob("客户流失风险名单_*.xlsx"))[-1]
    df = pd.read_excel(src, sheet_name="风险名单").head(6)
    cols = ["优先级", "customerID", "ChurnProbability", "RiskBand", "主因"]
    df = df[cols]
    pad, head_h, row_h = 28, 62, 96
    col_w = {"优先级": 92, "customerID": 168, "ChurnProbability": 148, "RiskBand": 116}
    width = 1560
    reason_w = width - pad * 2 - sum(col_w.values()) - 24
    img = Image.new("RGB", (width, head_h + row_h * len(df) + pad * 2), (255, 255, 255))
    d = ImageDraw.Draw(img)
    f_head, f_cell, f_reason = font(24, True), font(24), font(22)
    x, y = pad, pad
    for c in cols:
        label = {"ChurnProbability": "流失概率", "RiskBand": "风险等级"}.get(c, c)
        d.text((x, y + 16), label, font=f_head, fill=(71, 85, 105))
        x += col_w.get(c, reason_w + 24)
    d.line([(pad, y + head_h - 10), (width - pad, y + head_h - 10)], fill=(226, 232, 240), width=2)
    y += head_h
    for i, (_, r) in enumerate(df.iterrows()):
        if i % 2 == 1:
            d.rectangle([pad - 8, y - 6, width - pad + 8, y + row_h - 10], fill=(248, 250, 252))
        x = pad
        for c in cols:
            if c == "主因":
                for k, ln in enumerate(_wrap_segments(r["主因"], reason_w + 24, f_reason)[:3]):
                    d.text((x, y + 8 + k * 30), ln, font=f_reason, fill=(30, 41, 59))
                x += reason_w + 24
            else:
                val = f"{float(r[c]):.1%}" if c == "ChurnProbability" else r[c]
                color, ft = (30, 41, 59), f_cell
                if c == "RiskBand":
                    color = {"高风险": (185, 28, 28), "中风险": (180, 83, 9)}.get(
                        str(r["RiskBand"]), (22, 101, 52))
                    ft = font(24, True)
                d.text((x, y + 30), str(val), font=ft, fill=color)
                x += col_w[c]
        d.line([(pad, y + row_h - 6), (width - pad, y + row_h - 6)], fill=(241, 245, 249), width=1)
        y += row_h
    return img


def powerbi_two_up() -> Image.Image:
    a = Image.open(ROOT / "reports/powerbi/page1_01_总览.png").convert("RGB")
    b = Image.open(ROOT / "reports/powerbi/page3_03_价值分层.png").convert("RGB")
    gap, h = 24, 620
    a = a.resize((int(a.width * h / a.height), h), Image.LANCZOS)
    b = b.resize((int(b.width * h / b.height), h), Image.LANCZOS)
    canvas = Image.new("RGB", (a.width + b.width + gap, h), (255, 255, 255))
    canvas.paste(a, (0, 0))
    canvas.paste(b, (a.width + gap, 0))
    return canvas


def draw_cover(d: ImageDraw.ImageDraw) -> None:
    d.text((80, 300), "客户流失分析及预测系统", font=font(78, True), fill=(248, 250, 252))
    d.text((84, 404), "从 7,043 条电信客户记录，到一份能直接打电话的名单",
           font=font(34), fill=MUTED)
    stats = [("7,043", "客户样本"), ("26.54%", "整体流失率"),
             ("0.843", "ROC-AUC（测试集）"), ("60", "条自动化测试")]
    x = 84
    for num, lab in stats:
        d.rounded_rectangle([x, 500, x + 400, 656], radius=16, fill=(17, 26, 44),
                            outline=(37, 51, 78), width=2)
        d.text((x + 28, 522), num, font=font(52, True), fill=(96, 165, 250))
        d.text((x + 28, 600), lab, font=font(24), fill=MUTED)
        x += 428
    d.text((84, 726), "Python 3.11 · MySQL 8.0 · scikit-learn · Streamlit · Power BI",
           font=font(26), fill=(100, 116, 139))


def build_frames(scenes: list[dict]) -> list[Path]:
    CACHE.mkdir(parents=True, exist_ok=True)
    out = []
    for i, sc in enumerate(scenes, 1):
        src, crop = SOURCE[sc["frame"]]
        canvas = Image.new("RGB", (W, H), BG)
        d = ImageDraw.Draw(canvas)
        d.text((80, 46), "客户流失分析及预测系统", font=font(26, True), fill=WHITE)
        d.text((80, 86), "演示 · 从数据到决策", font=font(20), fill=MUTED)
        tag = f"{i:02d} / {len(scenes):02d}"
        d.text((W - 80 - d.textlength(tag, font=font(20)), 60), tag, font=font(20), fill=MUTED)
        d.line([(80, 130), (W - 80, 130)], fill=(30, 41, 59), width=2)

        if src == "cover":
            draw_cover(d)
        else:
            d.text((80, 152), sc["title"], font=font(38, True), fill=WHITE)
            if src == "powerbi_two_up":
                im = powerbi_two_up()
            elif src == "card_list":
                im = list_card()
            else:
                im = Image.open(ROOT / src).convert("RGB")
                if crop:
                    im = im.crop(crop)
            max_w, max_h = BOX[sc["frame"]]
            scale = min(max_w / im.width, max_h / im.height, 1.0)
            im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))),
                           Image.LANCZOS)
            card = rounded(im)
            canvas.paste(card, ((W - card.width) // 2, 214 + (max_h + 40 - card.height) // 2), card)

        bar_y = H - 96
        d.rectangle([0, bar_y, W, H], fill=(15, 23, 42))
        d.rectangle([0, bar_y, W, bar_y + 3], fill=ACCENT)
        f = font(30, True)
        d.text(((W - d.textlength(sc["caption"], font=f)) / 2, bar_y + 30),
               sc["caption"], font=f, fill=(226, 232, 240))

        p = CACHE / f"{sc['frame']}.png"
        canvas.save(p, optimize=True)
        out.append(p)
        print("frame", p.name, "ok")
    return out


def compose(frames: list[Path], scenes: list[dict]) -> Path:
    import imageio_ffmpeg

    ff = imageio_ffmpeg.get_ffmpeg_exe()
    seg_dir = CACHE / "seg"
    seg_dir.mkdir(parents=True, exist_ok=True)
    segs = []
    for frame, sc in zip(frames, scenes):
        dur = float(sc["duration"])
        seg = seg_dir / f"{sc['frame']}.mp4"
        cmd = [
            ff, "-y", "-loop", "1", "-framerate", "25", "-i", str(frame),
            "-i", str(DEMO / sc["audio"]),
            "-af", f"adelay={int(0.45*1000)}|{int(0.45*1000)},apad=pad_dur=1.45",
            "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-tune", "stillimage",
            "-pix_fmt", "yuv420p", "-r", "25", "-t", f"{dur}",
            "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2",
            "-movflags", "+faststart", str(seg),
        ]
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if not (seg.exists() and seg.stat().st_size > 20000):
            raise SystemExit(f"合成失败 {seg.name}: {r.stderr[-500:]}")
        segs.append(seg)
        print("seg", seg.name, f"{dur:.2f}s ok")

    lst = seg_dir / "list.txt"
    lst.write_text("".join(f"file '{p.as_posix()}'\n" for p in segs), encoding="utf-8")
    r = subprocess.run([ff, "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
                        "-c", "copy", "-movflags", "+faststart", str(OUT_MP4)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise SystemExit(f"拼接失败: {r.stderr[-500:]}")
    return OUT_MP4


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", action="store_true", help="只出帧，不合成视频")
    args = ap.parse_args()
    meta = json.loads((DEMO / "scenes.json").read_text(encoding="utf-8"))
    scenes = meta["scenes"]
    frames = build_frames(scenes)
    if args.frames:
        print("frames ->", CACHE)
        return 0
    out = compose(frames, scenes)
    print(f"video -> {out}  {out.stat().st_size:,} B  {meta['total_sec']}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
