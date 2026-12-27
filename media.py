"""Xử lý video bằng ffmpeg: đọc thông tin, tách audio, cắt frame theo chuyển cảnh."""
import json
import re
import subprocess
from pathlib import Path

import config as C


def _run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"Lệnh lỗi: {' '.join(cmd[:4])}...\n{p.stderr[-1500:]}")
    return p


def probe(path):
    out = _run([C.FFPROBE, "-v", "error", "-print_format", "json",
                "-show_format", "-show_streams", str(path)]).stdout
    info = json.loads(out)
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    w, h = int(v["width"]), int(v["height"])
    rot = 0
    for sd in v.get("side_data_list", []):
        if "rotation" in sd:
            rot = int(float(sd["rotation"]))
    rot = rot or int(v.get("tags", {}).get("rotate", 0) or 0)
    if abs(rot) % 180 == 90:  # video quay dọc bằng điện thoại
        w, h = h, w
    duration = float(info["format"].get("duration") or v.get("duration") or 0)
    has_audio = any(s["codec_type"] == "audio" for s in info["streams"])
    bitrate = int(float(info["format"].get("bit_rate") or 0))
    return {"width": w, "height": h, "duration": duration,
            "vertical": h > w, "has_audio": has_audio, "bitrate": bitrate}


def extract_audio(path, out_wav):
    _run([C.FFMPEG, "-y", "-hide_banner", "-i", str(path), "-vn",
          "-ac", "1", "-ar", "16000", str(out_wav)])
    return out_wav


def scene_times(path, threshold):
    """Một lượt decode ở độ phân giải thấp để tìm mốc chuyển cảnh."""
    p = subprocess.run(
        [C.FFMPEG, "-hide_banner", "-i", str(path), "-an", "-vf",
         f"scale=320:-2,select='gt(scene,{threshold})',showinfo", "-f", "null", "-"],
        capture_output=True, text=True)
    return [float(t) for t in re.findall(r"pts_time:([\d.]+)", p.stderr)]


def pick_timestamps(duration, scenes, min_n, max_n):
    ts = {round(min(0.5, duration / 2), 2), *scenes}
    if len(ts) < min_n:  # ít chuyển cảnh -> bổ sung mốc đều
        step = duration / (min_n + 1)
        ts.update(step * (i + 1) for i in range(min_n))
    ts = sorted(t for t in ts if t < duration - 0.05)
    picked = []
    for t in ts:  # bỏ các frame cách nhau < 1s
        if not picked or t - picked[-1] >= 1.0:
            picked.append(t)
    if len(picked) > max_n:
        idx = sorted({round(i * (len(picked) - 1) / (max_n - 1)) for i in range(max_n)})
        picked = [picked[i] for i in idx]
    return picked


def uniform_timestamps(duration, n):
    step = duration / (n + 1)
    return [step * (i + 1) for i in range(n)]


def extract_frames(path, out_dir, threshold, min_n, max_n, duration, long_mode=False):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    if long_mode:
        # Video dài: lấy mẫu đều, bỏ qua dò chuyển cảnh (đỡ phải decode cả mấy tiếng video)
        stamps = uniform_timestamps(duration, max_n)
    else:
        stamps = pick_timestamps(duration, scene_times(path, threshold), min_n, max_n)
    # Cạnh dài tối đa 768px: đủ chi tiết cho vision model, tiết kiệm RAM và token
    scale = "scale='if(gt(iw,ih),min(768,iw),-2)':'if(gt(iw,ih),-2,min(768,ih))'"
    frames = []
    for i, t in enumerate(stamps):
        f = out_dir / f"f{i:02d}_{t:06.1f}s.jpg"
        _run([C.FFMPEG, "-y", "-hide_banner", "-ss", f"{t:.2f}", "-i", str(path),
              "-frames:v", "1", "-vf", scale, "-q:v", "3", str(f)])
        frames.append((t, str(f)))
        if long_mode and (i + 1) % 20 == 0:
            print(f"   🖼  {i + 1}/{len(stamps)} frame")
    return frames
