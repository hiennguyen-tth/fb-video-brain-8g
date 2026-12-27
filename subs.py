"""Tạo phụ đề SRT (để tải về) và ASS (để burn vào video, kèm tiêu đề và watermark chạy)."""
import math

import textfix


def _srt_time(t):
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _ass_time(t):
    cs = int(round(max(t, 0) * 100))
    h, cs = divmod(cs, 360_000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def _wrap(text, max_chars):
    """Chia câu thành các dòng ngắn. Hỗ trợ cả ngôn ngữ không có dấu cách (Trung, Nhật)."""
    text = " ".join(text.split())
    if " " in text:
        tokens, joiner = text.split(" "), " "
    else:
        tokens, joiner = list(text), ""
    lines, cur = [], ""
    for tok in tokens:
        cand = f"{cur}{joiner}{tok}" if cur else tok
        if len(cand) > max_chars and cur:
            lines.append(cur)
            cur = tok
        else:
            cur = cand
    if cur:
        lines.append(cur)
    return lines


def split_cue(text, start, end, max_chars):
    """Một câu dài -> nhiều cue, mỗi cue tối đa 2 dòng, thời gian chia theo độ dài chữ."""
    lines = _wrap(text, max_chars)
    if not lines:
        return []
    blocks = ["\n".join(lines[i:i + 2]) for i in range(0, len(lines), 2)]
    total = sum(len(b) for b in blocks) or 1
    cues, t = [], start
    for b in blocks:
        d = (end - start) * len(b) / total
        cues.append((t, t + d, b))
        t += d
    return cues


def build_cues(segments, texts, max_chars, t0=0.0, t1=math.inf):
    """Lấy phụ đề trong khoảng [t0, t1), dời mốc thời gian về 0 (dùng cho clip)."""
    cues = []
    for seg, text in zip(segments, texts):
        if not text or seg["end"] <= t0 or seg["start"] >= t1:
            continue
        st = max(seg["start"], t0) - t0
        en = min(seg["end"], t1) - t0
        if en - st >= 0.2:
            cues.extend(split_cue(text, st, en, max_chars))
    return cues


def build_cues_dub(timeline, texts, max_chars, t0=0.0, t1=math.inf, hold=0.15):
    """Phụ đề bám theo GIỜ CỦA GIỌNG LỒNG TIẾNG (không theo giờ câu gốc), để chữ và tiếng luôn khớp nhau.
    timeline = [[chỉ_số_câu, giây_bắt_đầu, giây_kết_thúc], ...]"""
    items = sorted(timeline, key=lambda x: x[1])
    cues = []
    for k, (i, st, en) in enumerate(items):
        text = texts[i] if i < len(texts) else ""
        if not text:
            continue
        nxt = items[k + 1][1] if k + 1 < len(items) else math.inf
        en = max(en, min(en + hold, nxt - 0.02))  # giữ thêm chút xíu cho dễ đọc nhưng không đè câu sau
        if en <= t0 or st >= t1:
            continue
        s, e = max(st, t0) - t0, min(en, t1) - t0
        if e - s >= 0.2:
            cues.extend(split_cue(text, s, e, max_chars))
    return cues


def write_srt(cues, path):
    with open(path, "w", encoding="utf-8") as f:
        for i, (st, en, text) in enumerate(cues, 1):
            f.write(f"{i}\n{_srt_time(st)} --> {_srt_time(en)}\n{text}\n\n")
    return path


def _esc(text):
    text = textfix.safe(text)  # lớp bảo vệ cuối: chữ Hán sẽ hiện thành ô vuông nếu font không hỗ trợ
    return text.replace("\\", "").replace("{", "(").replace("}", ")").replace("\n", "\\N")


def write_ass(path, w, h, cues, *, font, sub_size, sub_align, sub_margin_v,
              duration, title=None, title_size=None, title_align=8, title_margin_v=0,
              watermark=None, wm_every=15, wm_opacity=0.35):
    ml = int(w * 0.06)
    outline = max(2, round(sub_size / 18))
    wm_alpha = f"{int((1 - wm_opacity) * 255):02X}"
    wm_size = max(24, int(min(w, h) * 0.035))
    lines = [
        "[Script Info]", "ScriptType: v4.00+", f"PlayResX: {w}", f"PlayResY: {h}",
        "WrapStyle: 0", "ScaledBorderAndShadow: yes", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, "
        "Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Sub,{font},{sub_size},&H00FFFFFF,&H000000FF,&H00000000,&H80000000,"
        f"-1,0,0,0,100,100,0,0,1,{outline},1,{sub_align},{ml},{ml},{sub_margin_v},1",
        f"Style: Title,{font},{title_size or sub_size},&H0000D7FF,&H000000FF,&H40000000,&H40000000,"
        f"-1,0,0,0,100,100,0,0,3,14,0,{title_align},{ml},{ml},{title_margin_v},1",
        f"Style: WM,{font},{wm_size},&H{wm_alpha}FFFFFF,&H000000FF,&H{wm_alpha}000000,&H00000000,"
        f"-1,0,0,0,100,100,0,0,1,1,0,5,0,0,0,1",
        "", "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    if title:
        lines.append(f"Dialogue: 1,{_ass_time(0)},{_ass_time(duration)},Title,,0,0,0,,{_esc(title)}")
    for st, en, text in cues:
        lines.append(f"Dialogue: 0,{_ass_time(st)},{_ass_time(en)},Sub,,0,0,0,,{_esc(text)}")
    if watermark:
        # Watermark chữ mờ, nhảy vị trí liên tục -> khó crop hay che
        spots = [(0.3, 0.42), (0.7, 0.58), (0.7, 0.42), (0.3, 0.58), (0.5, 0.5)]  # tránh vùng tiêu đề/phụ đề
        k, t = 0, 0.0
        while t < duration:
            x, y = spots[k % len(spots)]
            lines.append(f"Dialogue: 2,{_ass_time(t)},{_ass_time(min(t + wm_every, duration))},WM,,0,0,0,,"
                         f"{{\\pos({int(w * x)},{int(h * y)})}}{_esc(watermark)}")
            k += 1
            t += wm_every
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return path
