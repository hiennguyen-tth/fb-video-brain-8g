"""Render video bằng ffmpeg: gắn logo, watermark, phụ đề; cắt clip dọc 9:16 cho Reels."""
import subprocess
from pathlib import Path

import config as C
import subs

CLIP_W, CLIP_H = 1080, 1920
_checked = False


def _check_ffmpeg():
    global _checked
    if _checked:
        return
    out = subprocess.run([C.FFMPEG, "-hide_banner", "-filters"], capture_output=True, text=True).stdout
    if " subtitles " not in out:
        raise RuntimeError(f"ffmpeg đang dùng ({C.FFMPEG}) thiếu libass (filter 'subtitles').\n"
                           "Chạy: brew install ffmpeg-full  (chương trình sẽ tự tìm thấy, không cần sửa gì thêm)")
    _checked = True


def _run(cmd, cwd):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"ffmpeg lỗi:\n{p.stderr[-2000:]}")


def _bps(s):
    s = s.strip().upper()
    mult = {"K": 1e3, "M": 1e6}.get(s[-1], 1)
    return int(float(s.rstrip("KM")) * mult)


def _encode_args(bitrate):
    args = ["-c:v", C.VIDEO_ENCODER, "-b:v", str(bitrate)]
    if C.VIDEO_ENCODER == "libx264":
        args += ["-preset", "veryfast", "-maxrate", str(int(bitrate * 1.3)), "-bufsize", str(bitrate * 2)]
    return args + ["-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
                   "-ar", "48000", "-movflags", "+faststart"]


def _logo_chain(src_label, out_label, frame_w, input_idx):
    lw = max(32, int(frame_w * C.LOGO_WIDTH_RATIO)) // 2 * 2
    m = int(frame_w * 0.07)  # chừa lề: điện thoại màn hình dài cắt hai mép video Reels
    x, y = {
        "top-left": (f"{m}", f"{m}"),
        "top-right": (f"W-w-{m}", f"{m}"),
        "bottom-left": (f"{m}", f"H-h-{m}"),
        "bottom-right": (f"W-w-{m}", f"H-h-{m}"),
    }.get(C.LOGO_POSITION, (f"W-w-{m}", f"{m}"))
    return (f"[{input_idx}:v]scale={lw}:-1,format=rgba,colorchannelmixer=aa={C.LOGO_OPACITY}[lg];"
            f"[{src_label}][lg]overlay={x}:{y}:format=auto[{out_label}]")


def _audio(meta, dub_idx, dur):
    """Trả về (filter âm thanh, tham số map). Có lồng tiếng: tiếng gốc nhỏ làm nền + giọng Việt."""
    if dub_idx is None:
        return None, ["-map", "0:a?"]
    voice = f"[{dub_idx}:a]aresample=48000,volume={C.DUB_VOICE_VOLUME},apad[avo]"
    if meta["has_audio"] and C.DUB_ORIGINAL_VOLUME > 0:
        chain = (f"[0:a]volume={C.DUB_ORIGINAL_VOLUME},aresample=48000[abg];{voice};"
                 f"[abg][avo]amix=inputs=2:duration=first:normalize=0[aout]")
    else:
        chain = voice.replace("[avo]", "[aout]")
    return chain, ["-map", "[aout]", "-t", f"{dur:.2f}", "-ac", "2"]


def _source_bitrate(src):
    """Bitrate (bit/giây) của video gốc, 0 nếu không đọc được."""
    try:
        out = subprocess.run([C.FFPROBE, "-v", "error", "-show_entries", "format=bit_rate",
                              "-of", "default=nw=1:nk=1", str(src)], capture_output=True, text=True).stdout
        return int(float(out.strip() or 0))
    except (ValueError, OSError):
        return 0


def needs_main_render(has_cues):
    return C.RENDER_MAIN != "off" and bool(C.logo_file() or C.WATERMARK_TEXT or has_cues)


def _add_dub(inputs, chains, meta, dub_wav, dur, start=None):
    if not dub_wav:
        return _audio(meta, None, dur)[1]
    idx = sum(1 for x in inputs if x == "-i")
    inputs += (["-ss", f"{start:.2f}", "-t", f"{dur:.2f}"] if start is not None else []) + ["-i", str(dub_wav)]
    chain, maps = _audio(meta, idx, dur)
    chains.append(chain)
    return maps


def render_main(src, out, meta, cues, dub_wav=None):
    """Video gốc + logo + watermark + phụ đề (nếu có). Bitrate tự giới hạn để file < 10GB."""
    _check_ffmpeg()
    out = Path(out)
    w, h, dur = meta["width"], meta["height"], meta["duration"]
    vertical = h > w
    inputs, chains, label = ["-i", str(src)], [], "0:v"

    logo = C.logo_file()
    if logo:
        inputs += ["-i", str(logo)]
        chains.append(_logo_chain(label, "vlogo", w, 1))
        label = "vlogo"

    if cues or C.WATERMARK_TEXT:
        size = int((w if vertical else h) * (0.06 if vertical else 0.055))
        ass = subs.write_ass(out.with_suffix(".ass"), w, h, cues, font=C.SUB_FONT,
                             sub_size=size, sub_align=2, sub_margin_v=int(h * 0.07),
                             duration=dur, watermark=C.WATERMARK_TEXT or None,
                             wm_every=C.WATERMARK_EVERY, wm_opacity=C.WATERMARK_OPACITY)
        chains.append(f"[{label}]subtitles={ass.name}[vsub]")
        label = "vsub"

    amap = _add_dub(inputs, chains, meta, dub_wav, dur)
    cap = int(C.FB_MAX_BYTES * 0.92 * 8 / max(dur, 1)) - 200_000
    bitrate = max(1_000_000, min(_bps(C.VIDEO_BITRATE), cap))
    # Render ở bitrate cao hơn video gốc chỉ làm file nặng thêm, không đẹp hơn -> khớp theo video gốc
    src_bps = meta.get("bitrate") or _source_bitrate(src)
    if src_bps:
        bitrate = min(bitrate, max(1_000_000, int(src_bps * 1.25)))
    cmd = [C.FFMPEG, "-y", "-hide_banner", *inputs, "-filter_complex", ";".join(chains),
           "-map", f"[{label}]", *amap, *_encode_args(bitrate), out.name]
    _run(cmd, cwd=out.parent)
    return out


def render_clip(src, out, start, end, meta, cues, title, dub_wav=None):
    """Cắt 1 đoạn -> Reels dọc 1080x1920, có tiêu đề, phụ đề, logo, watermark."""
    _check_ffmpeg()
    out = Path(out)
    dur = end - start
    w, h = meta["width"], meta["height"]
    inputs = ["-ss", f"{start:.2f}", "-t", f"{dur:.2f}", "-i", str(src)]

    if h > w:  # video gốc đã dọc
        base = (f"[0:v]scale={CLIP_W}:{CLIP_H}:force_original_aspect_ratio=decrease,"
                f"pad={CLIP_W}:{CLIP_H}:(ow-iw)/2:(oh-ih)/2,setsar=1[base]")
        layout = "full"
    elif C.CLIP_LAYOUT == "crop":
        base = f"[0:v]scale=-2:{CLIP_H},crop={CLIP_W}:{CLIP_H},setsar=1[base]"
        layout = "full"
    else:  # blur: video ngang ở giữa, nền là chính video làm mờ
        base = (f"[0:v]split=2[bg][fg];"
                f"[bg]scale=270:480:force_original_aspect_ratio=increase,crop=270:480,"
                f"boxblur=8:2,scale={CLIP_W}:{CLIP_H}[bgb];"
                f"[fg]scale={CLIP_W}:-2[fgs];"
                f"[bgb][fgs]overlay=(W-w)/2:(H-h)/2,setsar=1[base]")
        layout = "blur"

    chains, label = [base], "base"
    logo = C.logo_file()
    if logo:
        inputs += ["-i", str(logo)]
        chains.append(_logo_chain(label, "vlogo", CLIP_W, 1))
        label = "vlogo"

    if layout == "blur":
        fg_h = int(CLIP_W * h / w)
        top, bottom = (CLIP_H - fg_h) // 2, (CLIP_H + fg_h) // 2
        # tiêu đề nằm ngay trên khung video, phụ đề ngay dưới khung video
        t_align, t_mv = 2, CLIP_H - top + 50
        s_align, s_mv = 8, bottom + 50
    else:
        t_align, t_mv = 8, 230
        s_align, s_mv = 2, 380

    ass = subs.write_ass(out.with_suffix(".ass"), CLIP_W, CLIP_H, cues, font=C.SUB_FONT,
                         sub_size=62, sub_align=s_align, sub_margin_v=s_mv, duration=dur,
                         title=title, title_size=66, title_align=t_align, title_margin_v=t_mv,
                         watermark=C.WATERMARK_TEXT or None, wm_every=C.WATERMARK_EVERY,
                         wm_opacity=C.WATERMARK_OPACITY)
    chains.append(f"[{label}]subtitles={ass.name}[vout]")
    amap = _add_dub(inputs, chains, meta, dub_wav, dur, start)

    cmd = [C.FFMPEG, "-y", "-hide_banner", *inputs, "-filter_complex", ";".join(chains),
           "-map", "[vout]", *amap, "-r", "30",
           *_encode_args(_bps(C.CLIP_BITRATE)), out.name]
    _run(cmd, cwd=out.parent)
    return out
