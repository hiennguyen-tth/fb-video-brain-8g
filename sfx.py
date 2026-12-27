"""Hiệu ứng âm thanh phim hoạt hình, tự tổng hợp bằng code (không tải file nào, không vướng bản quyền).

Mỗi sự việc trên hình có một âm thanh đi kèm đúng lúc: đồ vật hiện ra kêu "bốp", ngã kêu "bịch", nhảy kêu "boing",
nảy ra ý tưởng kêu "ting", ngạc nhiên kêu "hức"... và tiếng mưa/gió nền. Nhờ vậy tiếng và hình ăn khớp như phim thật."""
import wave

import numpy as np

SR = 22050
_rng = np.random.default_rng(7)


def _t(dur):
    return np.arange(int(SR * dur)) / SR


def _sweep(f0, f1, dur, decay=6.0, shape="sine", vol=0.6):
    t = _t(dur)
    f = f0 * (f1 / f0) ** (t / max(dur, 1e-6))
    ph = 2 * np.pi * np.cumsum(f) / SR
    y = np.sin(ph) if shape == "sine" else (2 / np.pi) * np.arcsin(np.sin(ph))  # tri
    env = np.exp(-decay * t / dur) * np.minimum(1.0, t / 0.004)
    return vol * y * env


def _noise(dur, vol=0.5, smooth=1):
    n = _rng.standard_normal(int(SR * dur))
    if smooth > 1:
        n = np.convolve(n, np.ones(smooth) / smooth, mode="same")
    return vol * n / max(1e-6, np.abs(n).max())


def _cat(*parts):
    return np.concatenate(parts) if parts else np.zeros(1)


def pop():
    return _sweep(480, 1150, 0.10, 7)


def thud():
    t = _t(0.28)
    return _sweep(160, 48, 0.28, 9, vol=0.9) + _noise(0.28, 0.5, 40) * np.exp(-30 * t)


def boing():
    return _cat(_sweep(180, 640, 0.17, 1.5, vol=0.55), _sweep(640, 240, 0.25, 4.0, vol=0.55))


def gasp():
    return _sweep(650, 1500, 0.13, 3.5, "tri", 0.5)


def ding():
    t = _t(0.7)
    return 0.45 * np.exp(-5 * t) * (np.sin(2 * np.pi * 1320 * t) + 0.5 * np.sin(2 * np.pi * 1980 * t))


def whoosh():
    n = _noise(0.38, 0.8, 6)
    w = np.hanning(len(n))
    return n * w * 0.8


def womp():
    return _cat(_sweep(330, 260, 0.22, 1.2, "tri", 0.45), _sweep(260, 170, 0.45, 2.5, "tri", 0.45))


def coin():
    t = _t(0.35)
    a = 0.5 * np.exp(-9 * t) * np.sin(2 * np.pi * 1760 * t)
    b = np.zeros_like(t)
    k = int(0.09 * SR)
    b[k:] = 0.5 * np.exp(-9 * t[:-k]) * np.sin(2 * np.pi * 2349 * t[:-k])
    return a + b


def chime():
    parts = []
    for f in (523, 659, 784):
        t = _t(0.16)
        parts.append(0.4 * np.exp(-6 * t) * np.sin(2 * np.pi * f * t))
    return _cat(*parts)


def tada():
    parts = []
    for f in (523, 659, 784, 1047):
        t = _t(0.12 if f < 1047 else 0.45)
        parts.append(0.45 * np.exp(-4 * t) * np.sin(2 * np.pi * f * t))
    return _cat(*parts)


EVENTS = {"pop": pop, "thud": thud, "boing": boing, "gasp": gasp, "ding": ding, "whoosh": whoosh, "womp": womp,
          "coin": coin, "chime": chime, "tada": tada}


def ambience(kind, dur):
    """Âm thanh nền kéo dài suốt một cảnh: mưa rơi hoặc gió tuyết."""
    if kind == "rain":
        n = _noise(dur, 0.5, 1)
        n = n - np.convolve(n, np.ones(6) / 6, mode="same")  # bỏ tiếng trầm, giữ tiếng rào rào
        n = 0.55 * n / max(1e-6, np.abs(n).max())
    else:  # wind
        t = _t(dur)
        n = _noise(dur, 0.5, 120) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.35 * t))
    f = min(len(n) // 2, int(0.3 * SR))
    if f > 0:
        n[:f] *= np.linspace(0, 1, f)
        n[-f:] *= np.linspace(1, 0, f)
    return n


def render(events, total, ambient=()):
    """events = [(giây, tên âm thanh, độ lớn)], ambient = [(từ giây, đến giây, 'rain'|'wind')] -> mảng int16 dài `total` giây."""
    out = np.zeros(int(total * SR) + SR)
    for t0, kind, gain in events:
        fn = EVENTS.get(kind)
        if not fn:
            continue
        y = fn() * gain
        i = int(t0 * SR)
        if i < len(out):
            seg = y[:len(out) - i]
            out[i:i + len(seg)] += seg
    for a, b, kind in ambient:
        y = ambience(kind, max(0.1, b - a)) * 0.22
        i = int(a * SR)
        seg = y[:max(0, len(out) - i)]
        out[i:i + len(seg)] += seg
    out = out[:int(total * SR)]
    peak = np.abs(out).max()
    if peak > 0.95:
        out = out * 0.95 / peak
    return (out * 32767).astype("<i2")


def write(path, events, total, ambient=()):
    data = render(events, total, ambient)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())
    return path
