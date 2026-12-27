"""LỒNG TIẾNG: thay giọng nước ngoài bằng giọng đọc tiếng Việt chạy theo từng câu (kiểu thuyết minh).
Mỗi câu phụ đề đã dịch -> đọc bằng giọng local (VieNeu-TTS) -> đặt đúng thời điểm câu gốc.
Câu đọc dài hơn câu gốc thì tự tăng tốc nhẹ cho khớp, không bao giờ chồng tiếng lên nhau."""
import array
import json
import math
import re
import subprocess
import wave
from pathlib import Path

import config as C
import recap  # dùng chung bộ đọc giọng nói

SR = 22050


def _read_wav(path):
    """Đọc wav thành mảng mẫu 16-bit mono 22050Hz (tự chuyển nếu khác định dạng)."""
    path = Path(path)
    with wave.open(str(path), "rb") as w:
        ok = w.getframerate() == SR and w.getnchannels() == 1 and w.getsampwidth() == 2
        data = w.readframes(w.getnframes()) if ok else None
    if data is None:
        conv = path.with_name(path.stem + "_22k.wav")
        subprocess.run([C.FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-i", str(path),
                        "-ar", str(SR), "-ac", "1", "-sample_fmt", "s16", str(conv)], check=True)
        with wave.open(str(conv), "rb") as w:
            data = w.readframes(w.getnframes())
    a = array.array("h")
    a.frombytes(data)
    return a


def _speedup(src, dst, factor):
    subprocess.run([C.FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-i", str(src),
                    "-filter:a", f"atempo={factor:.3f}", "-ar", str(SR), "-ac", "1", str(dst)], check=True)


def _write_silence(w, n):
    """Ghi n mẫu im lặng (từng đoạn 1 giây cho nhẹ RAM)."""
    block = bytes(2 * SR)
    while n > 0:
        k = min(n, SR)
        w.writeframes(block[:2 * k])
        n -= k


def build_track(segments, texts, duration, work_dir, out_wav):
    """Tạo 1 file giọng Việt chạy dọc theo video. Mỗi câu bắt đầu đúng giờ câu gốc, nếu câu trước còn đang đọc
    thì nối ngay sau đó (không bao giờ chồng tiếng, không bao giờ cắt cụt câu).
    GIỜ THẬT của từng câu được lưu vào work_dir/timeline.json để phụ đề bám theo đúng giọng đọc."""
    work = Path(work_dir)
    work.mkdir(parents=True, exist_ok=True)
    chunk = 600.0
    n_chunks = max(1, math.ceil(duration / chunk))
    gap = int(0.08 * SR)
    pos = 0  # số mẫu đã ghi = điểm giọng trước kết thúc
    parts, timeline = [], []
    done_lines = 0
    for c in range(n_chunks):
        c0, c1 = c * chunk, min(duration, (c + 1) * chunk)
        part, meta_f = work / f"chunk_{c:03d}.wav", work / f"chunk_{c:03d}.json"
        idxs = [i for i, s in enumerate(segments)
                if c0 <= s["start"] < c1 and texts[i] and re.search(r"\w", texts[i])]  # bỏ dòng chỉ có ♪ ... -
        if part.exists() and meta_f.exists():  # khối đã làm xong ở lần chạy trước
            meta = json.loads(meta_f.read_text())
            if "pos" in meta:
                pos = meta["pos"]
                timeline += meta.get("timeline", [])
            else:  # khối làm bằng bản cũ: chiếm đúng [c0, c1), không có giờ thật -> tạm dùng giờ câu gốc
                pos = int(c1 * SR)
                timeline += [[i, segments[i]["start"], segments[i]["end"]] for i in idxs]
            parts.append(part)
            done_lines += len(idxs)
            continue

        tl = []
        with wave.open(str(part), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SR)
            for i in idxs:
                seg = segments[i]
                wav = work / f"v_{i:05d}.wav"
                if not wav.exists():
                    recap.tts(texts[i], wav)
                samples = _read_wav(wav)
                start = max(int(seg["start"] * SR), pos + gap if pos > 0 else 0)
                nxt = segments[i + 1]["start"] if i + 1 < len(segments) else duration
                avail = max(0.4, nxt - start / SR)
                dur = len(samples) / SR
                if dur > avail * 1.03:  # đọc dài hơn chỗ trống -> tăng tốc vừa phải
                    fast = work / f"v_{i:05d}_x.wav"
                    _speedup(wav, fast, min(dur / avail, C.DUB_MAX_SPEEDUP))
                    samples = _read_wav(fast)
                _write_silence(w, start - pos)
                w.writeframes(samples.tobytes())
                pos = start + len(samples)
                tl.append([i, round(start / SR, 3), round(pos / SR, 3)])
                done_lines += 1
                if done_lines % 100 == 0:
                    print(f"   🔊 đã lồng tiếng {done_lines} câu")

        meta_f.write_text(json.dumps({"pos": pos, "timeline": tl}))
        timeline += tl
        parts.append(part)
        for f in work.glob("v_*.wav"):  # dọn file từng câu của khối đã xong
            f.unlink(missing_ok=True)
        print(f"   🔊 xong khối {c + 1}/{n_chunks} ({int(c0 // 60)}–{int(c1 // 60)} phút)")

    (work / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    lst = work / "list.txt"
    lst.write_text("".join(f"file '{p.name}'\n" for p in parts), encoding="utf-8")
    subprocess.run([C.FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0",
                    "-i", lst.name, "-c", "copy", str(Path(out_wav).resolve())], cwd=work, check=True)
    return Path(out_wav)
