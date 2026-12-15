#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""qa.py —— 成片自检：规格、黑帧、冻帧、构图（空底、雷同、变化）、静音、响度、硬切点卡拍，外加联系表和手机尺寸预览图。
部分思路来自 howseen-ai/claude-motion-design（MIT）

用法：python3 qa.py <成片.mp4> [--expect-size 1920x1080] [--expect-dur 60]
                  [--music | --no-music] [--voice | --no-voice] [--sfx] [--out 目录]
                  [--allow-solid-bg] [--fixed-layout]
  --allow-solid-bg       只给「纯色大底的动态排版」用：不查画面空不空
  --fixed-layout         只给「固定界面的交互网页录屏、说明书」用：不查构图变化和每秒变化
  --music / --no-music   声明成片有没有背景音乐（用来判断静音比例是否合理、要不要查卡拍）
  --voice / --no-voice   声明有没有人声/配音
  --sfx                  声明成片有音效/环境声；与 --no-music --no-voice 同用时按纯拟音检查（不套 -14 LUFS 门槛；单独传 --sfx 仍会跑卡拍）
  --out                  报告和预览图放哪（默认：成片旁边的 <成片名>_qa/）
输出：qa_report.json、联系表.jpg（每 2 秒一帧）、手机尺寸.jpg（每秒一帧，360 宽），终端打印中文摘要。
依赖：numpy；PATH 里有 ffmpeg 和 ffprobe。卡拍检查会调用同目录的 beats.py。
"""
import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True
try:
    import numpy  # noqa: F401  构图、卡拍检查要用
except ImportError:
    sys.exit("[错误] 缺 numpy。先运行：python3 -m pip install numpy\n"
             "如果被拦（Homebrew 等 Python 会提示 externally-managed-environment），就建一个虚拟环境：\n"
             "  python3 -m venv .venv && .venv/bin/pip install numpy\n"
             "然后用 .venv/bin/python 运行本 skill 的脚本。")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

PASS, WARN, FAIL = "通过", "警告", "不通过"
MISSING, REVIEW, SKIP = "缺测", "待人工复核", "跳过"


def summarize(items):
    statuses = (FAIL, WARN, MISSING, REVIEW, SKIP, PASS)
    counts = {st: sum(i["status"] == st for i in items) for st in statuses}
    summary = "，".join(f"{n} 项{st}" for st, n in counts.items() if n)
    return counts, summary or "没有检查结果"


def tool(name):
    p = os.environ.get(name.upper()) or shutil.which(name)
    if not p:
        sys.exit(f"[错误] 找不到 {name}：请先安装 ffmpeg 并加入 PATH")
    return p


def run(args):
    return subprocess.run(args, capture_output=True, text=True, errors="ignore")


def probe(path):
    r = run([tool("ffprobe"), "-v", "error", "-print_format", "json", "-show_streams", "-show_format", path])
    if r.returncode != 0:
        sys.exit(f"[错误] ffprobe 读不了这个文件：{r.stderr.strip()[-300:]}")
    j = json.loads(r.stdout)
    v = next((s for s in j["streams"] if s.get("codec_type") == "video"), None)
    a = next((s for s in j["streams"] if s.get("codec_type") == "audio"), None)
    if not v:
        sys.exit("[错误] 文件里没有视频流")
    num, den = (v.get("avg_frame_rate") or v.get("r_frame_rate") or "0/1").split("/")
    fps = float(num) / float(den) if float(den) else 0.0
    dur = float(j["format"].get("duration") or v.get("duration") or 0)
    return {"width": int(v["width"]), "height": int(v["height"]), "fps": round(fps, 3), "duration": round(dur, 3),
            "video_codec": v.get("codec_name"), "pix_fmt": v.get("pix_fmt"), "has_audio": a is not None,
            "audio_codec": a.get("codec_name") if a else None}


def video_scan(path, dur):
    """一次解码同时跑：黑帧（blackdetect）、冻帧（freezedetect）、硬切点（scene > 0.3）。"""
    vf = "scale=640:-2,blackdetect=d=0.3:pix_th=0.10,freezedetect=n=0.003:d=1.5,select='gt(scene\\,0.3)',showinfo"
    r = run([tool("ffmpeg"), "-hide_banner", "-nostats", "-i", path, "-map", "0:v:0", "-vf", vf, "-an", "-f", "null", "-"])
    err = r.stderr
    if r.returncode:
        raise RuntimeError(err.strip()[-240:] or "视频扫描失败")
    blacks = [(float(a), float(b)) for a, b in re.findall(r"black_start:\s*([\d.]+)\s+black_end:\s*([\d.]+)", err)]
    fs = [float(x) for x in re.findall(r"freeze_start:\s*([\d.]+)", err)]
    fe = [float(x) for x in re.findall(r"freeze_end:\s*([\d.]+)", err)]
    freezes = [(s, fe[i] if i < len(fe) else dur) for i, s in enumerate(fs)]
    cuts = [float(x) for x in re.findall(r"Parsed_showinfo.*?pts_time:\s*([\d.]+)", err)]
    return blacks, freezes, cuts


def audio_scan(path, dur):
    """一次解码同时跑：静音（silencedetect -50 dB，0.3 秒以上）和响度（ebur128 积分响度 I、真峰值）。"""
    af = "silencedetect=n=-50dB:d=0.3,ebur128=peak=true:framelog=quiet"
    r = run([tool("ffmpeg"), "-hide_banner", "-nostats", "-i", path, "-map", "0:a:0", "-af", af, "-f", "null", "-"])
    err = r.stderr or ""
    if r.returncode != 0:
        return {"ok": False, "error": err.strip()[-240:], "silence_ratio": None, "silences": [],
                "lufs": None, "lufs_inf": False, "lufs_parsed": False,
                "true_peak": None, "true_peak_inf": False, "true_peak_parsed": False}
    ss = [float(x) for x in re.findall(r"silence_start:\s*(-?[\d.]+)", err)]
    se = [float(x) for x in re.findall(r"silence_end:\s*([\d.]+)", err)]
    spans = [(max(0.0, s), se[i] if i < len(se) else dur) for i, s in enumerate(ss)]
    silent = sum(b - a for a, b in spans)
    m = re.search(r"Integrated loudness:\s*I:\s*(-?[\d.]+|-inf)\s*LUFS", err)
    p = re.search(r"True peak:\s*Peak:\s*(-?[\d.]+|-inf)\s*dBFS", err)
    lufs_inf = bool(m and m.group(1) == "-inf")
    pk_inf = bool(p and p.group(1) == "-inf")
    lufs = float(m.group(1)) if m and not lufs_inf else None
    peak = float(p.group(1)) if p and not pk_inf else None
    return {"ok": True, "silence_ratio": round(silent / dur, 3) if dur > 0 else None, "silences": spans,
            "lufs": lufs, "lufs_inf": lufs_inf, "lufs_parsed": m is not None,
            "true_peak": peak, "true_peak_inf": pk_inf, "true_peak_parsed": p is not None}


def sheet(path, out, every, cols, width, dur):
    """每 every 秒取一帧，缩到 width 宽，cols 列拼成一张图。"""
    n = max(1, int(math.ceil(dur / every)))
    rows = int(math.ceil(n / cols))
    vf = f"fps=1/{every},scale={width}:-2,tile={min(cols, n)}x{rows}:padding=4:margin=4:color=0x202020"
    r = run([tool("ffmpeg"), "-hide_banner", "-v", "error", "-y", "-i", path, "-vf", vf, "-frames:v", "1", "-q:v", "3", out])
    return out if r.returncode == 0 and os.path.isfile(out) and os.path.getsize(out) else None


def beat_check(path, cuts):
    """用 beats.py 分析成片音轨，算切点落在拍点 ±80 毫秒内的比例，和「随便切」的期望比例对比。"""
    from beats import analyze
    a = analyze(path)
    beats, period = a["beats"], a["beat_period"]
    if not beats or not period or period <= 0:
        raise ValueError("未找到有效拍点或节拍周期")
    on = [c for c in cuts if min(abs(c - b) for b in beats) <= 0.08]
    expect = min(1.0, 2 * 0.08 / period)
    drop = a["drops"][0]["time"] if a["drops"] else None
    return {"bpm": a["bpm"], "beat_period": period, "drops": a["drops"], "on_beat": len(on), "cuts": len(cuts),
            "ratio": round(len(on) / len(cuts), 3) if cuts else None, "random_expect": round(expect, 3),
            "cut_at_drop": bool(drop is not None and any(abs(c - drop) <= 0.1 for c in cuts))}


def spike_cuts(path, fps):
    """补漏的切点检测：逐帧缩成 64×36 灰度，算相邻帧差；某一帧的差值明显高于前后几帧
    （超过邻近 8 帧中位数的 3 倍，且平均差 > 8），就算一个硬切。
    专门补 scene 阈值漏掉的「同一场景里的切换」：暗色调、同一个房间、叠着同一层界面的镜头之间。"""
    import numpy as np
    raw = run_bytes([tool("ffmpeg"), "-v", "error", "-i", path, "-an", "-vf", "scale=64:36,format=gray", "-f", "rawvideo", "-"])
    n = len(raw) // (64 * 36)
    if n < 3 or not fps:
        raise ValueError("帧差补测需要至少三帧及有效帧率")
    fr = np.frombuffer(raw[: n * 64 * 36], np.uint8).reshape(n, 36, 64).astype(np.float32)
    d = np.abs(np.diff(fr, axis=0)).mean(axis=(1, 2))
    out = []
    for i in range(len(d)):
        nb = np.concatenate([d[max(0, i - 4):i], d[i + 1:i + 5]])
        base = float(np.median(nb)) if len(nb) else 0.0
        if d[i] > max(3.0 * base, 8.0):
            t = round((i + 1) / fps, 3)
            if not out or t - out[-1] > 0.15:
                out.append(t)
    return out


def compose_scan(path, dur):
    """每秒取一帧（160×90），记录大面积同色的帧占比、远隔与相邻画面的边缘相似度。"""
    import numpy as np
    w, h = 160, 90
    raw = run_bytes([tool("ffmpeg"), "-v", "error", "-i", path, "-vf", f"fps=1,scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"])
    n = len(raw) // (w * h * 3)
    if n < 6:
        return None
    F = np.frombuffer(raw[: n * w * h * 3], np.uint8).reshape(n, h, w, 3).astype(np.float32)

    def bgfrac(f):
        q = (f // 32).astype(int)
        k = q[..., 0] * 64 + q[..., 1] * 8 + q[..., 2]
        return np.bincount(k.ravel(), minlength=512).max() / k.size

    def layout(f):
        g = f.mean(2)
        e = np.abs(np.diff(g, axis=1))[:-1, :] + np.abs(np.diff(g, axis=0))[:, :-1]
        H, W = e.shape
        e = e[: H // 10 * 10, : W // 10 * 10].reshape(H // 10, 10, W // 10, 10).mean((1, 3)).ravel()
        e = e - e.mean()
        nn = np.linalg.norm(e)
        return e / nn if nn else e

    bf = np.array([bgfrac(f) for f in F])
    L = np.array([layout(f) for f in F])
    far = [float(L[i] @ L[j]) for i in range(n) for j in range(i + 3, n)]
    adj = [float(L[i] @ L[i + 1]) for i in range(n - 1)]
    return {"empty_share": round(float((bf > 0.5).mean()), 3), "layout_sim": round(float(np.mean(far)), 3) if far else None,
            "adjacent_sim": round(float(np.mean(adj)), 3), "samples": n}


# 光流指标的对照范围沿用原作者样片，仅供比较。项目意图决定是否调整。
MOTION_RULES = {
    "动作最快速度_中位px每秒": (">=", 350),
    "动作速度_快的那10%": (">=", 170),
    "快起慢停_占比%": (">=", 15),
    "慢起慢停_占比%": ("<=", 60),
    "动作用时_中位秒": ("<=", 0.8),
    "原地晃动_面积%": ("<=", 15),
    "镜头在动_占比%": ("<=", 90),
    "动作长短变化": (">=", 0.6),
    "一帧冲到全速_占比%": ("<=", 35),
    "画面重播_占比%": ("<=", 2),
}

STYLE_RULES = {
    "mv": {
        "动作最快速度_中位px每秒": (">=", 650),
        "动作用时_中位秒": ("<=", 0.5),
        "镜头在动_占比%": (">=", 35),
        "没有明显动作_占比%": ("<=", 15),
        "明显动作_面积%": (">=", 16),
        "辅层偏薄的镜头_占比%": ("<=", 20),
        "成段全空的镜头_占比%": ("<=", 10),
        "原地晃动_面积%": ("<=", 20),
        "动作长短变化": (">=", 0.4),
        "最长没动作秒": ("<=", 0.5),
    },

    "calm": {
        "动作最快速度_中位px每秒": (">=", 250),
        "动作用时_中位秒": ("<=", 1.0),
        "慢起慢停_占比%": ("<=", 70),
        "快起慢停_占比%": (">=", 10),
        "动作长短变化": (">=", 0.4),
        "一帧冲到全速_占比%": ("<=", 45),
        "动作速度_快的那10%": ("between", (120, 400)),
        "没有明显动作_占比%": ("between", (15, 65)),
    },

    "promo": {
        "动作最快速度_中位px每秒": (">=", 650),
        "动作用时_中位秒": ("<=", 0.45),
        "动作长短变化": (">=", 0.4),
        "一帧冲到全速_占比%": ("<=", 45),
        "动作速度_快的那10%": ("between", (170, 650)),
        "没有明显动作_占比%": ("between", (15, 35)),
    },
}

TIER_NAME = {"mv": "MV 打斗", "calm": "讲述铺陈", "promo": "快剪"}


def meets(val, op, thr):
    """门槛判定：>=、<=，或 between（thr = (下限, 上限)）。"""
    return thr[0] <= val <= thr[1] if op == "between" else (val >= thr if op == ">=" else val <= thr)


def need(op, thr, unit=""):
    return f"{thr[0]}–{thr[1]}{unit}" if op == "between" else f"{op} {thr}{unit}"


def motion_check(v, out_dir, add, style=None, sections=None):
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, here)
    import motion
    summ, ser, segs = motion.analyze(v)
    rep = motion.repeats(v)                       # 画面在重播：扣掉镜头之后，隔固定时间画面又回到原样
    summ = {**summ, "画面重播_占比%": rep["画面重播_占比%"]}
    secs = []                                     # 节奏档按段定：每段单独汇总、按自己的档查
    ranges = motion.parse_sections(sections)
    for a, b, tier in ranges:
        if tier not in STYLE_RULES:
            add(f"分段动态 [{a:g}–{b:g} 秒]", MISSING, f"未知节奏档 {tier}")
            continue
        s = motion.section(ser, segs, summ.get("帧率") or 30, a, b)
        if s is not None:
            secs.append({"起秒": a, "止秒": s["止秒"], "档": tier, "summary": s})
        else:
            end = f"{b:g}" if math.isfinite(b) else "片尾"
            add(f"分段动态 [{a:g}–{end} 秒·{tier}]", MISSING, "该段太短或超出片长，无可用样本")
    with open(os.path.join(out_dir, "motion.json"), "w", encoding="utf-8") as f:
        json.dump({"summary": summ, "series": ser, "segments": segs, "repeats": rep, "sections": secs}, f, ensure_ascii=False)
    groups = [("", summ, style)] if not ranges else [(f"[{x['起秒']:g}–{x['止秒']:g} 秒·{TIER_NAME.get(x['档'], x['档'])}] ", x["summary"], x["档"]) for x in secs]
    checks = []
    for tag, sm, st in groups:
        rules = {**MOTION_RULES, **STYLE_RULES.get(st or "", {})}
        # motion.summarize 在没有可分析帧对时会返回多个占位零。
        if "分析帧数" in sm and sm["分析帧数"] - 1 <= sm.get("硬切", 0):
            add(tag + "动态检查", MISSING, "没有可比较的连续帧")
            continue
        if tag:
            rules.pop("画面重播_占比%", None)          # 画面在重播按全片查一次
        checks += [(tag, sm, key, r) for key, r in rules.items()]
    if ranges:
        checks.append(("", summ, "画面重播_占比%", MOTION_RULES["画面重播_占比%"]))
    for tag, sm, key, (op, thr) in checks:
        val = sm.get(key)
        unit = " 像素/秒" if (key.endswith("px每秒") or key == "动作速度_快的那10%") else ("%" if key.endswith("%") else ("秒" if key.endswith("秒") else ""))
        name = {"动作最快速度": "动作快不快", "动作速度": "快动作够不够", "动作长短变化": "动作有长有短", "一帧冲到全速": "起步有加速",
                "没有明显动作": "空档", "明显动作": "在动的面积", "最长没动作秒": "最长停顿", "画面重播": "画面在重播", "辅层偏薄的镜头": "辅层偏薄", "成段全空的镜头": "成段全空"}.get(key.split("_")[0] if "_" in key else key, key.split("_")[0])
        if val is None or not math.isfinite(val):
            add(tag + name, MISSING, f"{key} 无有效值，请检查完整动作或镜头样本")
            continue
        if key == "画面重播_占比%" and summ.get("时长秒", 2) < 2:
            add(tag + name, MISSING, "片长不足 2 秒，未达到重播检测窗口")
            continue
        if key == "动作速度_快的那10%" and val == 0:
            add(tag + name, MISSING, "没有足够的移动点估算速度")
            continue
        good = meets(val, op, thr)
        label = TIER_NAME.get(style, "通用样片") if not tag else "本段"
        add(tag + name, PASS if good else WARN,
            f"{key} = {val}{unit}（{label}参考 {need(op, thr, unit)}）")
    # 逐帧条供人工对照项目意图，光流无法识别独立主体。
    t = ser["t"]; a = ser["act_area"]
    best, bt = -1, 0.0
    for i in range(len(t)):
        win = [x for x, tt in zip(a[i:], t[i:]) if tt < t[i] + 2.4 and x is not None]
        if win and sum(win) > best:
            best, bt = sum(win), t[i]
    strips = {}
    for name, st in (("逐帧条_开头", 0.0), ("逐帧条_最热闹", bt)):
        p = os.path.join(out_dir, name + ".jpg")
        r = run([tool("ffmpeg"), "-v", "error", "-y", "-ss", f"{st:.2f}", "-t", "2.4", "-i", v, "-vf",
             "fps=5,scale=480:-2,tile=4x3:padding=4:color=white", "-frames:v", "1", p])
        strips[name] = p if r.returncode == 0 and os.path.isfile(p) and os.path.getsize(p) else None
    add("同屏几样在动", REVIEW, "请看逐帧条或原片，核对主体动作和视线引导是否符合本项目意图")
    return summ, strips


def run_bytes(args):
    r = subprocess.run(args, capture_output=True)
    if r.returncode:
        raise RuntimeError(r.stderr.decode(errors="replace").strip()[-240:] or "抽帧失败")
    return r.stdout


def main():
    ap = argparse.ArgumentParser(description="成片自检：规格、黑帧、冻帧、构图、动态（动作快慢、起停、原地晃、镜头）、静音、响度、卡拍、联系表")
    ap.add_argument("video")
    ap.add_argument("--expect-size", help="期望尺寸，如 1920x1080")
    ap.add_argument("--expect-dur", type=float, help="期望时长（秒）")
    g1, g2 = ap.add_mutually_exclusive_group(), ap.add_mutually_exclusive_group()
    g1.add_argument("--music", action="store_true", help="成片有背景音乐")
    g1.add_argument("--no-music", action="store_true", help="成片没有背景音乐")
    g2.add_argument("--voice", action="store_true", help="成片有人声/配音")
    g2.add_argument("--no-voice", action="store_true", help="成片没有人声")
    ap.add_argument("--sfx", action="store_true", help="成片有音效/环境声（与 --no-music --no-voice 同用时按纯拟音检查；单独使用仍可能跑卡拍）")
    ap.add_argument("--out", help="报告和预览图目录（默认：成片旁边的 <成片名>_qa/）")
    ap.add_argument("--allow-solid-bg", action="store_true", help="风格本身就是纯色大底（动态排版快切），不查「画面空不空」")
    ap.add_argument("--fixed-layout", action="store_true", help="风格本身就是固定界面（交互网页录屏、说明书），不查「构图变化」「每秒变化」")
    ap.add_argument("--sections", help="节奏档按段定，如 \"0-6:calm,6-:mv\"（开头 6 秒铺陈按讲述档查、后面按 MV 档查）；给了就不看 --style")
    ap.add_argument("--style", choices=["mv", "calm", "promo"], help="节奏参考档：calm 讲述、promo 快剪、mv 音乐短片。差异仅供复核")
    ap.add_argument("--skip-motion", action="store_true", help="跳过动态检查（逐帧光流，60 秒成片要两三分钟），报告中标为跳过")
    args = ap.parse_args()
    v = os.path.abspath(args.video)
    if not os.path.exists(v):
        sys.exit(f"[错误] 找不到成片：{v}")
    out_dir = os.path.abspath(args.out or os.path.splitext(v)[0] + "_qa")
    os.makedirs(out_dir, exist_ok=True)
    items = []
    add = lambda name, st, detail: items.append({"item": name, "status": st, "detail": detail})

    info = probe(v)
    w, h, fps, dur = info["width"], info["height"], info["fps"], info["duration"]
    add("规格", PASS if fps > 0 and dur > 0 else MISSING, f"{w}×{h}，{fps:g} fps，{dur:.2f} 秒，{'有' if info['has_audio'] else '没有'}音轨"
                      f"（{info['video_codec']} / {info['pix_fmt']}{' / ' + info['audio_codec'] if info['audio_codec'] else ''}）")
    if args.expect_size:
        m = re.match(r"^\s*(\d+)\s*[x×X*]\s*(\d+)\s*$", args.expect_size)
        if not m:
            sys.exit("[错误] --expect-size 要写成 1920x1080")
        ew, eh = int(m.group(1)), int(m.group(2))
        add("尺寸", PASS if (w, h) == (ew, eh) else FAIL, f"实际 {w}×{h}，期望 {ew}×{eh}")
    if args.expect_dur is not None and dur <= 0:
        add("时长", MISSING, "未读到有效片长")
    elif args.expect_dur is not None:
        diff, tol = dur - args.expect_dur, max(0.1, 1.5 / fps if fps else 0.1)
        add("时长", PASS if abs(diff) <= tol else (WARN if abs(diff) <= 1.0 else FAIL),
            f"实际 {dur:.2f} 秒，期望 {args.expect_dur:.2f} 秒（差 {diff:+.2f} 秒）")
    if info["pix_fmt"] not in ("yuv420p", "yuvj420p"):
        add("像素格式", WARN, f"{info['pix_fmt']}：很多播放器和平台只认 yuv420p")
    expects_audio = args.music or args.voice or args.sfx
    sfx_only = args.sfx and args.no_music and args.no_voice
    if expects_audio and not info["has_audio"]:
        add("音轨", FAIL, "声明了有音乐/人声/音效，但成片里没有音轨")
    if args.no_music and args.no_voice and not args.sfx and info["has_audio"]:
        add("音轨", WARN, "声明了既没音乐也没人声（未传 --sfx），但成片里有音轨")

    try:
        blacks, freezes, cuts = video_scan(v, dur)
    except RuntimeError as e:
        blacks, freezes, cuts = [], [], []
        for item in ("黑帧", "冻帧", "硬切点"):
            add(item, MISSING, f"视频扫描失败：{e}")
        cuts_ok = False
    else:
        cuts_ok = True
        try:
            extra = [c for c in spike_cuts(v, fps) if all(abs(c - k) > 0.15 for k in cuts)]
        except (RuntimeError, ValueError) as e:
            add("帧差补测", MISSING, str(e))
            extra = []
        cuts = sorted(cuts + extra)
        add("黑帧", WARN if blacks else PASS, ("超过 0.3 秒的黑场：" + "，".join(f"{a:.2f}–{b:.2f} 秒" for a, b in blacks))
            if blacks else "没有超过 0.3 秒的黑场")
        tail = [f for f in freezes if f[1] >= dur - 0.15]
        mid = [f for f in freezes if f not in tail]
        note = f"；提示：片尾定格 {dur - tail[0][0]:.1f} 秒（有意的结尾停留可以忽略）" if tail else ""
        add("冻帧", WARN if mid else PASS, ("画面停住超过 1.5 秒：" + "，".join(f"{a:.2f}–{b:.2f} 秒" for a, b in mid) + note)
            if mid else "没有中途停住超过 1.5 秒的画面" + note)

    try:
        cs = compose_scan(v, dur)
        reason = "每秒抽一帧，构图检查需要至少六个样本"
    except RuntimeError as e:
        cs, reason = None, f"构图抽帧失败：{e}"
    for item, key, skip, limit, description in (
        ("画面空不空", "empty_share", args.allow_solid_bg, 0.5, "同一底色占过半面积的帧占比"),
        ("构图变化", "layout_sim", args.fixed_layout, 0.45, "相隔至少 3 秒的画面平均相似度"),
        ("每秒变化", "adjacent_sim", args.fixed_layout, 0.82, "相邻两秒画面平均相似度"),
    ):
        val = cs.get(key) if cs else None
        if skip:
            if cs:
                cs[key + "_raw"] = val  # 保留旧版字段，原测量值也不再清零
            add(item, SKIP, "已指定纯色大底" if key == "empty_share" else "已指定固定版式")
        elif val is None or not math.isfinite(val):
            add(item, MISSING, reason if not cs else f"{description}无有效值")
        else:
            warn = val >= limit if key == "empty_share" else val > limit
            add(item, WARN if warn else PASS, f"{description} {val:.2f}（样片参考分界 {limit}）")

    au, bc = None, None
    if info["has_audio"]:
        au = audio_scan(v, dur)
        if not au.get("ok", True):
            add("音频测量", MISSING, f"ffmpeg 音频测量失败：{au.get('error', '')}")
        else:
            sr = au["silence_ratio"]
            st, d = (MISSING, "无法计算静音占比") if sr is None else (PASS, f"静音（低于 -50 dB 且持续 0.3 秒以上）占 {sr:.0%}")
            if args.music and sr is not None and sr > 0.8:
                st, d = WARN, d + "：声明有音乐，却几乎全是静音——音乐没混进去，或音量太小"
            elif args.no_music and sr is not None and sr < 0.03:
                if args.sfx:
                    st, d = REVIEW, d + "（复听确认是否有意保留持续环境底声）"
                else:
                    st, d = WARN, d + "：声明没有音乐，但句间几乎没有静音——可能垫了音乐或有持续底噪"
            elif sr is not None and sr > 0.95:
                if sfx_only:
                    st, d = REVIEW, d + "（零星拟音可能占比很低，请在关键音画落点复听确认）"
                elif not (args.no_music and args.no_voice):
                    st, d = WARN, d + "：音轨几乎全是静音"
            add("静音", st, d)
            L, pk = au["lufs"], au["true_peak"]
            lufs_parsed, pk_parsed = au.get("lufs_parsed", L is not None), au.get("true_peak_parsed", pk is not None)
            lufs_inf, pk_inf = au.get("lufs_inf", False), au.get("true_peak_inf", False)
            pk_missing = not pk_parsed
            dead_silent = (sr is not None and sr >= 0.995) and (lufs_inf or (L is not None and L <= -69.5)) and (pk_inf or (pk is not None and pk <= -60.0))
            pk_over = pk is not None and pk > -1.0
            if pk is not None:
                pk_s = f"，真峰值 {pk:.1f} dBTP" + ("（超过 -1，转码后可能破音）" if pk_over else "")
            elif pk_inf:
                pk_s = "，真峰值 -inf dBTP"
            else:
                pk_s = "，真峰值无法判定（未解析到 True peak）"
            if pk_missing:
                add("真峰值", MISSING, "未解析到 True peak")
            if not lufs_parsed or (L is None and not lufs_inf):
                add("响度", MISSING, f"未解析到整体响度{pk_s}")
                if pk_over:
                    add("真峰值", WARN, pk_s.lstrip("，"))
            elif dead_silent or lufs_inf:
                l_s = f"{L:.1f}" if L is not None else "-inf"
                add("响度", WARN, f"整体 {l_s} LUFS{pk_s}，检查静音或极低电平")
            elif sfx_only:
                add("响度", WARN if pk_over else REVIEW,
                    f"整体 {L:.1f} LUFS{pk_s}，纯拟音或环境声按项目目标复听")
            else:
                ok = -16 <= L <= -12 and not pk_over
                add("响度", PASS if ok else WARN, f"整体 {L:.1f} LUFS（参考 -16 到 -12）{'' if pk_missing else pk_s}")
    elif not expects_audio:
        add("音频", SKIP, "没有音轨，静音、响度和卡拍检查不适用")

    if cuts_ok:
        cut_s = f"检测到硬切 {len(cuts)} 处" + ("：" + " ".join(f"{c:.2f}" for c in cuts[:30]) if cuts else "")
        add("硬切点", PASS, cut_s + (" …" if len(cuts) > 30 else ""))
    if info["has_audio"] and args.no_music:
        add("卡拍", SKIP, "已声明无音乐")
    elif info["has_audio"] and not cuts_ok:
        add("卡拍", MISSING, "缺少硬切点扫描结果")
    elif info["has_audio"]:
        try:
            bc = beat_check(v, cuts)
        except Exception as e:  # 音乐分析失败不影响其它检查
            add("卡拍", MISSING, f"音乐分析失败：{e}")
        else:
            drop = f"；高潮砸下来在 {bc['drops'][0]['time']:.2f} 秒" + ("，那里有切点" if bc["cut_at_drop"] else "，那里没有切点") if bc["drops"] else ""
            detail = f"BPM≈{bc['bpm']:.1f}"
            if not cuts:
                add("卡拍", SKIP, f"{detail}，没有检测到硬切点{drop}")
            else:
                good = bc["ratio"] >= min(0.9, 1.5 * bc["random_expect"])
                status = MISSING if len(cuts) < 4 else (PASS if good else WARN)
                note = "，硬切不足 4 处，不判断踩点倾向" if len(cuts) < 4 else ""
                add("卡拍", status, f"{detail}，{bc['on_beat']}/{len(cuts)} 个切点落在拍点 ±80 毫秒内"
                    f"（{bc['ratio']:.0%}），随机切点期望约 {bc['random_expect']:.0%}{drop}{note}")

    ms, strips = None, {}
    if not args.skip_motion:
        try:
            ms, strips = motion_check(v, out_dir, add, args.style, args.sections)
        except Exception as e:  # 动态分析失败不影响其它检查
            add("动态检查", MISSING, f"没跑成：{e}")
    else:
        add("动态检查", SKIP, "已指定 --skip-motion")
    imgs = {"联系表": sheet(v, os.path.join(out_dir, "联系表.jpg"), 2, 6, 320, dur),
            "手机尺寸": sheet(v, os.path.join(out_dir, "手机尺寸.jpg"), 1, 5, 360, dur), **strips}
    for name, path in imgs.items():
        if not path:
            add(name, MISSING, "预览图未生成")
    counts, verdict = summarize(items)
    report = {"file": v, "spec": info, "verdict": verdict, "counts": counts, "items": items, "blacks": blacks, "freezes": freezes,
              "cuts": cuts, "compose": cs, "audio": au, "beats": bc, "motion": ms, "images": imgs}
    rp = os.path.join(out_dir, "qa_report.json")
    with open(rp, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    print(f"== 成片自检：{os.path.basename(v)}")
    for i in items:
        print(f"[{i['status']}] {i['item']}：{i['detail']}")
    print(f"总体：{verdict}")
    for k, p in imgs.items():
        print(f"{k}：{p or '生成失败'}")
    print(f"报告：{rp}")
    sys.exit(2 if counts[FAIL] else 0)


if __name__ == "__main__":
    main()
