"""Tạo nhạc dance GỐC bằng code: trống, bass, arpeggio, pad được tổng hợp từ sóng âm, hoà âm và nhịp do chương trình
tự soạn theo hạt giống ngẫu nhiên. Vì không lấy mẫu từ bài nào nên không dính bản quyền của bài nào.
(Đây là nhạc điện tử đơn giản, không phải bản remix chuyên nghiệp.)"""
import random
import re
import subprocess
import wave
from pathlib import Path

import numpy as np

import config as C

SR = 44100
_AUDIO_EXT = {".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg"}


def _t(n):
    return np.arange(n) / SR


def _saw(freq, n, detune=0.0):
    return 2 * ((_t(n) * freq * (1 + detune)) % 1) - 1


def _smooth(w, k):
    return np.convolve(w, np.ones(max(1, k)) / max(1, k), mode="same")


def _kick():
    n = int(0.3 * SR)
    t = _t(n)
    phase = 2 * np.pi * np.cumsum(48 + 120 * np.exp(-t * 30)) / SR
    return np.sin(phase) * np.exp(-t * 9) * 1.0


def _clap(rng):
    n = int(0.22 * SR)
    noise = rng.standard_normal(n)
    return (noise - _smooth(noise, 10)) * np.exp(-_t(n) * 22) * 0.45


def _hat(rng):
    n = int(0.05 * SR)
    return np.diff(rng.standard_normal(n), prepend=0) * np.exp(-_t(n) * 90) * 0.22


def _bass(freq, dur):
    n = int(dur * SR)
    t = _t(n)
    w = _smooth(_saw(freq, n) * 0.6, int(SR / (freq * 5))) + np.sin(2 * np.pi * freq * t) * 0.55
    return w * np.minimum(1, t / 0.005) * np.exp(-t * 3.2)


def _pluck(freq, dur):
    n = int(dur * SR)
    t = _t(n)
    w = (_saw(freq, n, 0.003) + _saw(freq, n, -0.003)) * 0.35 + np.sign(np.sin(2 * np.pi * freq * t)) * 0.15
    return _smooth(w, 5) * np.minimum(1, t / 0.003) * np.exp(-t * 7)


def _pad(freqs, dur):
    n = int(dur * SR)
    t = _t(n)
    w = sum(_saw(f, n, 0.004) + _saw(f, n, -0.004) for f in freqs) / (2 * len(freqs))
    return _smooth(w, 40) * np.minimum(1, t / 0.2) * np.minimum(1, np.maximum(0, (dur - t)) / 0.12) * 0.28


def _hz(midi):
    return 440.0 * 2 ** ((midi - 69) / 12)


# Các vòng hợp âm (độ lệch nửa cung so với nốt chủ, kiểu hợp âm), phong cách pop/EDM
_PROGS = [[(0, "m"), (8, "M"), (3, "M"), (10, "M")],
          [(0, "m"), (10, "M"), (8, "M"), (10, "M")],
          [(0, "m"), (5, "m"), (8, "M"), (7, "M")],
          [(0, "m"), (8, "M"), (10, "M"), (7, "M")]]
_ARP = [[0, 1, 2, 1] * 4, [0, 2, 1, 2] * 4, [0, 1, 2, 3, 2, 1, 0, 1] * 2]


def _add(buf, sample, start, gain=1.0, pan=0.0):
    i = int(start * SR)
    if i >= buf.shape[1]:
        return
    n = min(len(sample), buf.shape[1] - i)
    buf[0, i:i + n] += sample[:n] * gain * (1 - max(0, pan))
    buf[1, i:i + n] += sample[:n] * gain * (1 + min(0, pan))


def synth(seconds, bpm=124, seed=None):
    """Trả về (mảng stereo float, danh sách giờ từng nhịp, danh sách giờ từng cú trống)."""
    seed = random.randrange(1 << 30) if seed is None else seed
    rnd = random.Random(seed)
    rng = np.random.default_rng(seed)
    beat = 60.0 / bpm
    bars = int(seconds / (beat * 4)) + 2
    N = int((bars * beat * 4 + 1.0) * SR)
    drums = np.zeros((2, N))
    bass_b = np.zeros((2, N))
    mel = np.zeros((2, N))
    key = rnd.choice([33, 34, 35, 36, 38, 40])             # nốt chủ (A1, Bb1, B1, C2, D2, E2)
    prog = rnd.choice(_PROGS)
    arp_pat = rnd.choice(_ARP)
    kick, clap, hat_c = _kick(), _clap(rng), _hat(rng)
    kicks, beats = [], []
    for b in range(bars):
        t0 = b * beat * 4
        off, kind = prog[b % 4]
        root = key + off
        chord = [root + 24 + x for x in ([0, 3, 7] if kind == "m" else [0, 4, 7])]
        breakdown = b >= 14 and b % 8 in (6, 7)
        has_kick = b >= 2 and not breakdown
        groove = b >= 4
        for q in range(4):
            tb = t0 + q * beat
            beats.append(tb)
            if has_kick:
                _add(drums, kick, tb, 0.95)
                kicks.append(tb)
            if b >= 1:
                _add(drums, hat_c, tb + beat / 2, 0.8)          # hat ở nhịp lệch, nghe là dance ngay
                if b >= 3:
                    _add(drums, hat_c, tb + beat / 4, 0.35)
                    _add(drums, hat_c, tb + beat * 0.75, 0.35)
            if groove and q in (1, 3) and not breakdown:
                _add(drums, clap, tb, 0.9)
            if groove and not breakdown:
                _add(bass_b, _bass(_hz(root + 12), beat * 0.45), tb + beat / 2, 0.9)   # bass nhịp lệch
        if groove:
            for s in range(16):
                m = chord[arp_pat[s] % 3] + (12 if s >= 12 else 0)
                _add(mel, _pluck(_hz(m), beat * 0.4), t0 + s * beat / 4, 0.55, pan=0.25 if s % 2 else -0.25)
        _add(mel, _pad([_hz(n) for n in chord], beat * 4), t0, 0.7)
    # "sidechain": bass, arp, pad bị nhấn xuống mỗi cú trống để nghe nảy nhịp
    duck = np.ones(N)
    L = int(0.26 * SR)
    curve = 1 - 0.78 * np.exp(-np.arange(L) / (0.085 * SR))
    for k in kicks:
        i = int(k * SR)
        n = min(L, N - i)
        if n > 0:
            duck[i:i + n] = np.minimum(duck[i:i + n], curve[:n])
    mix = drums + (bass_b + mel) * duck
    total = int(seconds * SR)
    mix = mix[:, :total]
    fade = int(min(1.5, seconds / 4) * SR)
    mix[:, -fade:] *= np.linspace(1, 0, fade)
    mix = np.tanh(mix * 0.95)                                    # chặn vỡ tiếng nhẹ nhàng
    mix = mix / max(1e-6, np.abs(mix).max()) * 0.8
    return mix, [b for b in beats if b < seconds], [k for k in kicks if k < seconds]


def write_wav(path, stereo):
    pcm = (np.clip(stereo.T, -1, 1) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    return Path(path)


def music_dir():
    return Path(C.MUSIC_DIR).expanduser() if getattr(C, "MUSIC_DIR", None) else C.ROOT / "music"


def _track_info(p, vocal):
    """Đọc thông tin từ tên file: ten_bai_128bpm_start52.mp3 (nhịp 128, bắt đầu từ giây 52, vd đoạn điệp khúc)."""
    m = re.search(r"(\d{2,3})\s*bpm", p.stem, re.I)
    s = re.search(r"start\s*(\d+)", p.stem, re.I)
    return {"path": p, "vocal": vocal, "bpm": int(m.group(1)) if m else 120, "start": int(s.group(1)) if s else 0}


def list_tracks():
    """Nhạc của bạn: thư mục music/ (không lời, dùng cho mọi video) và music/loi/ (CÓ LỜI, chỉ dùng cho video nhảy)."""
    base = music_dir()
    out = []
    if base.exists():
        out += [_track_info(p, False) for p in sorted(base.glob("*")) if p.is_file() and p.suffix.lower() in _AUDIO_EXT]
        sub = base / "loi"
        if sub.exists():
            out += [_track_info(p, True) for p in sorted(sub.glob("*")) if p.is_file() and p.suffix.lower() in _AUDIO_EXT]
    return out


def user_tracks(vocal_ok=False):
    return [t["path"] for t in list_tracks() if vocal_ok or not t["vocal"]]


def make_music(seconds, out_wav, bpm=124, seed=None, prefer_user=True, vocal_ok=False):
    """Trả về (đường dẫn wav, bpm, nguồn nhạc). Có nhạc bạn bỏ vào thư mục music/ thì ưu tiên dùng.
    vocal_ok=True (video nhảy, không có giọng kể) mới dùng thêm nhạc CÓ LỜI trong music/loi/. Video kể chuyện có giọng kể
    thì không dùng nhạc có lời vì lời hát chồng lên giọng kể. Không có nhạc của bạn thì tự tạo nhạc dance gốc."""
    tracks = [t for t in list_tracks() if vocal_ok or not t["vocal"]] if prefer_user else []
    if tracks:
        pick = random.Random(seed).choice(tracks)
        fade = max(0.5, min(2.0, seconds / 6))
        subprocess.run([C.FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-stream_loop", "-1", "-ss", str(pick["start"]),
                        "-i", str(pick["path"]), "-t", f"{seconds:.2f}",
                        "-af", f"loudnorm=I=-16:TP=-1.5:LRA=11,afade=t=in:st=0:d=0.25,"
                               f"afade=t=out:st={max(0, seconds - fade):.2f}:d={fade:.2f}",
                        "-ar", str(SR), "-ac", "2", str(out_wav)], check=True)
        kind = "nhạc có lời" if pick["vocal"] else "nhạc"
        return Path(out_wav), pick["bpm"], f"{kind} của bạn: {pick['path'].name}"
    mix, beats, kicks = synth(seconds, bpm, seed)
    write_wav(out_wav, mix)
    return Path(out_wav), bpm, "nhạc dance tự tạo bằng code (gốc)"
