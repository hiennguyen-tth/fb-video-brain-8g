"""Tự kiểm tra video kể chuyện vừa dựng: tiếng, hình và phụ đề có khớp nhau không.

Đo trực tiếp từ file mp4 (không tin vào số liệu lúc dựng):
  1. Tiếng trong mp4 so với đường tiếng gốc: lệch bao nhiêu mili-giây.
  2. Mỗi vế câu có thật sự có tiếng đọc trong khoảng thời gian của nó không.
  3. Hình có đổi đúng lúc mỗi cảnh bắt đầu không.
  4. Phụ đề của mỗi vế có bắt đầu cùng lúc với tiếng không."""
import json
import re
import subprocess
from pathlib import Path

import numpy as np

import config as C

SR = 22050


def _audio(path):
    p = subprocess.run([C.FFMPEG, "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                       capture_output=True)
    return np.frombuffer(p.stdout, dtype="<i2").astype(float)


def _rms(a, hop=0.01):
    n = int(SR * hop)
    m = len(a) // n
    return np.sqrt((a[:m * n].reshape(m, n) ** 2).mean(1)) if m else np.zeros(1)


def _frames_diff(video, fps=20):
    """Độ thay đổi của hình giữa các khung liên tiếp (hình thu nhỏ 54x96 xám) để biết hình đổi lúc nào."""
    w, h = 54, 96
    p = subprocess.run([C.FFMPEG, "-v", "error", "-i", str(video), "-vf", f"fps={fps},scale={w}:{h},format=gray", "-f", "rawvideo", "-"],
                       capture_output=True)
    raw = np.frombuffer(p.stdout, dtype=np.uint8)
    n = len(raw) // (w * h)
    if n < 2:
        return np.zeros(1), fps
    fr = raw[:n * w * h].reshape(n, h * w).astype(float)
    return np.abs(np.diff(fr, axis=0)).mean(1), fps


def _ass_starts(path):
    out = []
    for ln in Path(path).read_text(encoding="utf-8", errors="ignore").splitlines():
        m = re.match(r"Dialogue:\s*\d+,(\d+):(\d+):([\d.]+),", ln)
        if m:
            out.append(int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)))
    return out


def check(out_dir, video=None):
    out_dir = Path(out_dir)
    tl = json.loads((out_dir / "timeline.json").read_text(encoding="utf-8"))
    video = Path(video) if video else out_dir / f"{tl['name']}.mp4"
    rep = {"problems": [], "audio_lag_ms": None, "beats": 0, "beats_with_voice": 0, "cuts": 0, "cuts_ok": 0,
           "subs": 0, "subs_ok": 0}
    scenes, beats = tl["scenes"], [b for s in tl["scenes"] for b in s["beats"]]
    rep["beats"] = len(beats)
    # 1 + 2: tiếng
    nar = out_dir / "narration.wav"
    if tl["voice"] and nar.exists():
        ref = _rms(_audio(nar))
        mix = _rms(_audio(video))
        n = min(len(ref), len(mix))
        a, b = ref[:n] - ref[:n].mean(), mix[:n] - mix[:n].mean()
        a, b = a / (a.std() or 1), b / (b.std() or 1)
        best, lag = -1e9, 0
        for k in range(-60, 61):  # ±0,6 giây
            c = float(np.dot(a[max(0, k):n + min(0, k)], b[max(0, -k):n - max(0, k)])) if abs(k) < n else -1e9
            if c > best:
                best, lag = c, k
        rep["audio_lag_ms"] = lag * 10
        if abs(lag * 10) > 60:
            rep["problems"].append(f"tiếng trong video lệch {lag * 10} ms so với đường tiếng gốc")
        thr = 0.15 * (ref.max() or 1)
        for bt in beats:
            seg = ref[int((bt["t0"] + 0.05) * 100):int((bt["t0"] + bt["vdur"] - 0.05) * 100)]
            if len(seg) and (seg > thr).mean() >= 0.35:
                rep["beats_with_voice"] += 1
            else:
                rep["problems"].append(f"vế \"{bt['text'][:30]}...\" không có tiếng đọc đúng lúc")
    # 3: hình đổi đúng lúc mỗi cảnh bắt đầu
    d, fps = _frames_diff(video)
    for si, sc in enumerate(scenes[1:], 1):
        ts = sc["t0"]
        prev = scenes[si - 1]
        same_bg = prev.get("background") == sc.get("background")
        at_start = {c["name"] for c in sc.get("characters", []) if c.get("enter") is None}
        before = {c["name"] for c in prev.get("characters", [])}
        if same_bg and at_start and at_start <= before:
            rep["cuts_cont"] = rep.get("cuts_cont", 0) + 1  # cảnh nối tiếp liền mạch (cùng nơi, cùng người): không cần đổi hình
            continue
        i0, i1 = max(0, int((ts - 0.15) * fps)), min(len(d), int((ts + 0.5) * fps) + 1)
        if i1 - i0 < 3:
            continue
        rep["cuts"] += 1
        tmax = (i0 + int(np.argmax(d[i0:i1]))) / fps
        peak = float(d[i0:i1].max())
        # mức chuyển động thường ngày ngay trước lúc đổi cảnh (trung vị, để mưa/tuyết rơi liên tục không làm sai phép đo)
        win = d[max(0, int((ts - 1.0) * fps)):max(1, int((ts - 0.1) * fps))]
        base = float(np.median(win)) if len(win) else 0.0
        if abs(tmax - (ts + 0.11)) <= 0.3 and peak > 1.3 * base + 1.0:
            rep["cuts_ok"] += 1
        else:
            rep["problems"].append(f"cảnh {si + 1}: hình không đổi đúng lúc (dự kiến {ts:.2f}s, thấy {tmax:.2f}s)")
    # 3b: lời kể nhắc tới đồ vật / nhân vật xuất hiện -> hình phải hiện ra ĐÚNG LÚC đó (tiếng và hình trùng nhau)
    rep["events"], rep["events_ok"] = 0, 0
    for sc in scenes:
        evs = [(p["t0"], f"đồ vật '{p['name']}'") for p in sc.get("props", []) if not p.get("carried")]
        evs += [(c["segs"][0][0], f"{c['name']} xuất hiện") for c in sc.get("characters", []) if c.get("enter") is not None and c.get("segs")]
        for te, label in evs:
            i0, i1 = int((te - 0.05) * fps), min(len(d), int((te + 0.4) * fps) + 1)
            win = d[max(0, int((te - 1.0) * fps)):max(1, int((te - 0.1) * fps))]
            if i1 - i0 < 3 or te < 0.8:  # ngay đầu video không có khoảng trước để so, không đo được
                continue
            rep["events"] += 1
            base = float(np.median(win)) if len(win) else 0.0
            if float(d[max(0, i0):i1].max()) > 1.3 * base + 1.0:
                rep["events_ok"] += 1
            else:
                rep["problems"].append(f"lời kể nhắc {label} lúc {te:.1f}s nhưng hình không thấy thay đổi")
    # 4: phụ đề bắt đầu cùng lúc với tiếng
    ass = out_dir / "story.ass"
    if ass.exists():
        starts = _ass_starts(ass)
        for bt in beats:
            rep["subs"] += 1
            if any(abs(s - bt["t0"]) <= 0.12 for s in starts):
                rep["subs_ok"] += 1
            else:
                rep["problems"].append(f"phụ đề của vế \"{bt['text'][:30]}...\" không bắt đầu cùng lúc với tiếng")
    rep["ok"] = not rep["problems"]
    return rep


def summary(rep):
    if rep.get("cuts_cont"):
        rep = dict(rep)
        rep["_cont_note"] = f" ({rep['cuts_cont']} cảnh nối tiếp liền mạch)"
    parts = []
    if rep["audio_lag_ms"] is not None:
        parts.append(f"tiếng lệch {rep['audio_lag_ms']} ms, {rep['beats_with_voice']}/{rep['beats']} vế có tiếng đúng lúc")
    parts.append(f"{rep['cuts_ok']}/{rep['cuts']} lần đổi cảnh đúng lúc" + rep.get("_cont_note", ""))
    if rep.get("events"):
        parts.append(f"{rep['events_ok']}/{rep['events']} đồ vật và nhân vật hiện ra đúng lúc lời kể nhắc tới")
    parts.append(f"phụ đề khớp {rep['subs_ok']}/{rep['subs']} vế")
    head = "✅ Tự kiểm tra đồng bộ: " if rep["ok"] else "⚠️  Tự kiểm tra đồng bộ có vấn đề: "
    txt = head + "; ".join(parts)
    if not rep["ok"]:
        txt += "\n      - " + "\n      - ".join(rep["problems"][:6])
    return txt
