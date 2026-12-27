"""Video TÓM TẮT có giọng đọc: AI nghe hiểu video gốc -> viết lời dẫn bằng ngôn ngữ đích ->
đọc thành giọng nói (Piper, chạy local) -> ghép lên đúng cảnh, tiếng gốc vặn nhỏ làm nền."""
import re
import shutil
import subprocess
import wave
from pathlib import Path

import requests
from pydantic import BaseModel, Field

import config as C
import ai
import textfix
import render
import subs


# =============== 1. VIẾT LỜI DẪN ===============
class _Scene(BaseModel):
    start_second: float = Field(description="Giây trong video gốc có hình minh họa đúng lời dẫn")
    narration: str = Field(description="Lời dẫn để đọc thành tiếng")


class _Scenes(BaseModel):
    scenes: list[_Scene]


SCRIPT_PROMPT = """Bạn là người dẫn chuyện của kênh TÓM TẮT video bằng {target}.
Đây là đoạn {start}–{end} của video gốc (mốc [Xs] là số giây tính từ đầu video).

TÓM TẮT ĐOẠN NÀY:
{summary}

MÔ TẢ HÌNH ẢNH:
{visual}

LỜI THOẠI GỐC (ngôn ngữ: {lang}):
{speech}

LỜI DẪN NGAY TRƯỚC ĐÓ (để nối mạch, không lặp lại):
{prev}

Viết {n} cảnh lời dẫn kể lại diễn biến của đoạn này:
- Mỗi cảnh: lời dẫn {wmin}-{wmax} từ bằng {target}, giọng kể chuyện cuốn hút, ngôi thứ ba.
- Viết để ĐỌC THÀNH TIẾNG: câu ngắn gọn, không emoji, không ký hiệu, không mốc thời gian.
- start_second: mốc giây trong khoảng {s0}–{s1} có hình ảnh khớp với lời dẫn.
- Theo đúng thứ tự thời gian, chỉ kể những gì có trong video, không bịa.
- Không dùng dấu ngoặc kép; nếu cần trích lời nhân vật thì dùng dấu nháy đơn."""

PLAIN_TAIL = """

ĐỊNH DẠNG TRẢ LỜI (rất quan trọng): mỗi cảnh viết trên MỘT DÒNG theo mẫu
<số giây> | <lời dẫn>
Ví dụ: {ex} | Người phụ nữ bước vào căn phòng và phát hiện ra một bí mật.
Chỉ viết đúng {n} dòng như vậy, không viết gì khác, không dùng dấu ngoặc kép."""
_LINE = re.compile(r"^\s*(?:[-*•]|\d+[.)])?\s*(\d+(?:\.\d+)?)\s*[|:–—]\s*(.+?)\s*$")


def _plain_scenes(prompt, t0, t1):
    """Cách dự phòng khi AI viết JSON sai: nhờ AI viết text thường, tự đọc từng dòng 'giây | lời dẫn'."""
    txt = ai._chat([{"role": "user", "content": prompt + PLAIN_TAIL.format(
        ex=int(t0 + 30), n=C.RECAP_SCENES_PER_CHUNK)}], temperature=0.6)
    out = []
    for line in txt.splitlines():
        m = _LINE.match(line)
        if m:
            narr = m.group(2).strip().strip('"“”')
            if narr:
                out.append((float(m.group(1)), narr))
    return out


class _RecapPost(BaseModel):
    title: str = Field(description="Tiêu đề video tóm tắt, dưới 80 ký tự")
    hook: str = Field(description="Câu mở đầu gây tò mò, 1 câu")
    caption: str = Field(description="Caption 2-4 câu, không hashtag")


POST_PROMPT = """Đây là lời dẫn của một video TÓM TẮT (dài {length}) làm từ video gốc:

{narration}

Viết tiêu đề, câu mở đầu và caption cho bài đăng video tóm tắt này. Không viết hashtag."""


def _windows(duration):
    size = C.CHUNK_MINUTES * 60 if duration > C.LONG_VIDEO_MINUTES * 60 else C.RECAP_SHORT_WINDOW_SECONDS
    out, t = [], 0.0
    while t < duration - 5:
        out.append((t, min(t + size, duration)))
        t += size
    return out


def write_script(segments, notes, chapters, duration, lang):
    transcript = ai.as_lines(segments)
    chap_by_start = {int(c["start"]): c["text"] for c in (chapters or [])}
    scenes, prev = [], "(đây là đoạn đầu tiên)"
    wins = _windows(duration)
    for k, (t0, t1) in enumerate(wins, 1):
        prompt = SCRIPT_PROMPT.format(
            target=C.TARGET_LANG, start=ai.hms(t0), end=ai.hms(t1),
            summary=chap_by_start.get(int(t0), "(không có)"),
            visual=ai.fit(ai._notes_between(notes, t0, t1), 600) or "(không có)",
            speech=ai.fit(ai.lines_between(transcript, t0, t1), ai._speech_budget(3000)) or "(không có lời thoại)",
            lang=lang or "không rõ", prev=prev, n=C.RECAP_SCENES_PER_CHUNK,
            wmin=C.RECAP_WORDS_MIN, wmax=C.RECAP_WORDS_MAX, s0=int(t0), s1=int(t1))
        picked = []
        try:
            res = ai._json_chat([{"role": "user", "content": prompt}], _Scenes, temperature=0.6)
            picked = [(float(sc.start_second), sc.narration) for sc in res.scenes]
        except RuntimeError:
            print(f"   ↩️  Đoạn {ai.hms(t0)}: AI viết JSON lỗi, thử lại bằng định dạng text thường...")
            try:
                picked = _plain_scenes(prompt, t0, t1)
            except RuntimeError as e:
                print(f"   ⚠️  {e}")
        added = 0
        for sec, narr in picked:
            text = ai.strip_foreign(" ".join(narr.split()))  # không để chữ Hán: hiện ô vuông, giọng đọc sai
            if not text:
                continue
            start = min(max(sec, t0), max(t0, t1 - 3))
            scenes.append({"start": round(start, 2), "narration": text})
            prev = text
            added += 1
        if not added:
            print(f"   ⚠️  Bỏ qua đoạn {ai.hms(t0)}: không viết được lời dẫn (video tóm tắt sẽ thiếu đoạn này)")
            continue
        print(f"   🎙  viết lời dẫn {k}/{len(wins)}")
    scenes.sort(key=lambda s: s["start"])
    if not scenes:
        raise RuntimeError("Không viết được lời dẫn nào cho video tóm tắt")

    words = sum(len(s["narration"].split()) for s in scenes)
    narration = "\n".join(s["narration"] for s in scenes)
    brand = ai.brand_text(C.BRAND_FILE)
    post = ai._json_chat([
        {"role": "system", "content": ai.WRITER_SYSTEM.format(brand=brand, target=C.TARGET_LANG)},
        {"role": "user", "content": POST_PROMPT.format(
            length=f"khoảng {max(1, round(words / 150))} phút", narration=narration[:5000])},
    ], _RecapPost, temperature=0.6).model_dump()
    return {"scenes": scenes, **ai.fix_fields(post, ("title", "hook", "caption"))}


# =============== 2. ĐỌC THÀNH GIỌNG NÓI (local) ===============
_voice = None


DEFAULT_VOICE = "vi_VN-vais1000-medium"
_KNOWN = {"vais1000": "vi_VN-vais1000-medium", "25hours_single": "vi_VN-25hours_single-low",
          "25hours": "vi_VN-25hours_single-low", "vivos": "vi_VN-vivos-x_low"}
_PIPER_NAME = re.compile(r"^[a-z]{2,3}_[A-Z]{2}-[A-Za-z0-9_]+-(x_low|low|medium|high)$")
_DASHES = str.maketrans({"–": "-", "—": "-", "‐": "-", "‑": "-", "−": "-"})  # các loại gạch ngang lạ do sao chép
_resolved = {}


def resolve_voice(name=None):
    """Chuẩn hoá tên giọng Piper. Tự sửa các lỗi gõ thường gặp (để trống, thiếu phần chất lượng, gạch ngang lạ,
    chỉ ghi 'vais1000'...) và báo rõ, thay vì để cả video chết giữa chừng."""
    raw = (name if name is not None else C.TTS_VOICE or "").strip().strip("\"'")
    if raw in _resolved:
        return _resolved[raw]
    n = raw.translate(_DASHES)
    out, note = None, ""
    if n.lower().endswith(".onnx") or _PIPER_NAME.match(n):
        out = n
    else:
        key = re.sub(r"[^a-z0-9_]+", "_", n.lower())
        out = next((v for k, v in _KNOWN.items() if k in key), None)
        if out:
            note = f"Tên giọng '{raw}' chưa đúng dạng, đã hiểu là {out}."
    if out is None:
        out = DEFAULT_VOICE
        note = (("TTS_VOICE đang để trống" if not raw else f"TTS_VOICE='{raw}' không phải tên giọng Piper")
                + f", tạm dùng {out}.\n   Giọng Piper hợp lệ: vi_VN-vais1000-medium, vi_VN-25hours_single-low, "
                  "vi_VN-vivos-x_low.\n   Muốn dùng giọng macOS (như Linh): ghi TTS_ENGINE=say và TTS_SAY_VOICE=Linh. "
                  "Nghe thử: python main.py voicetest")
    if note:
        print(f"   ⚠️  {note}")
    _resolved[raw] = out
    return out


def voice_label():
    """Mô tả giọng đang dùng, để in ra màn hình mỗi lần dựng video (khỏi phải đoán)."""
    if C.TTS_ENGINE == "say":
        return f"giọng macOS '{C.TTS_SAY_VOICE}'"
    spk = f", người nói số {C.TTS_SPEAKER}" if C.TTS_SPEAKER is not None else ""
    return f"Piper {resolve_voice()}{spk}, tốc độ {C.TTS_SPEED:g}"


def _voice_files(name=None):
    """Tự tải giọng Piper lần đầu (vd vi_VN-vais1000-medium), lần sau dùng file có sẵn.
    name cũng có thể là đường dẫn tới file .onnx của bạn (cần file .onnx.json cùng tên bên cạnh)."""
    name = resolve_voice(name)
    own = Path(name).expanduser()
    if own.suffix == ".onnx":
        if not own.exists() or not Path(str(own) + ".json").exists():
            raise RuntimeError(f"Không thấy giọng {own} (cần cả file {own.name} và {own.name}.json)")
        return own
    d = C.ROOT / "voices"
    d.mkdir(exist_ok=True)
    onnx, cfg = d / f"{name}.onnx", d / f"{name}.onnx.json"
    if onnx.exists() and cfg.exists():
        return onnx
    lang, rest = name.split("-", 1)
    speaker, quality = rest.rsplit("-", 1)
    base = (f"https://huggingface.co/rhasspy/piper-voices/resolve/main/"
            f"{lang.split('_')[0]}/{lang}/{speaker}/{quality}/{name}")
    for url, dst in ((base + ".onnx", onnx), (base + ".onnx.json", cfg)):
        print(f"   ⬇️  tải giọng đọc {dst.name} (chỉ lần đầu)...")
        with requests.get(url, stream=True, timeout=120) as r:
            r.raise_for_status()
            with open(dst.with_suffix(dst.suffix + ".part"), "wb") as f:
                for chunk in r.iter_content(1 << 20):
                    f.write(chunk)
        dst.with_suffix(dst.suffix + ".part").replace(dst)
    return onnx


_voices = {}  # giọng Piper đã nạp, để đổi giọng giữa chừng (vd khi nghe thử) không phải nạp lại


def _get_voice(name=None):
    from piper import PiperVoice
    key = resolve_voice(name)
    if key not in _voices:
        _voices[key] = PiperVoice.load(str(_voice_files(key)))
    return _voices[key]


def _silence(out_wav, seconds=0.25):
    """File wav im lặng, dùng cho câu không đọc được (chỉ có dấu câu, nhạc ♪, câu rỗng...)."""
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(22050)
        wf.writeframes(b"\x00\x00" * int(22050 * seconds))


_tts_fail = 0  # số câu liên tiếp phải thay bằng im lặng; quá nhiều nghĩa là giọng đọc hỏng thật


_warned_spk = set()


def _tts_piper(text, out_wav, voice=None, speaker=None):
    v = _get_voice(voice)
    spk = C.TTS_SPEAKER if speaker is None else speaker  # giọng nhiều người nói: chọn người thứ mấy
    n = getattr(getattr(v, "config", None), "num_speakers", None)
    if spk is not None and n is not None:
        if n <= 1:
            spk = None  # giọng chỉ có một người nói thì không cần chọn
        elif spk >= n:
            if (voice, spk) not in _warned_spk:
                _warned_spk.add((voice, spk))
                print(f"   ⚠️  TTS_SPEAKER={spk} vượt quá số người nói của giọng này (0 đến {n - 1}), tạm dùng người số 0")
            spk = 0
    with wave.open(str(out_wav), "wb") as wf:
        if hasattr(v, "synthesize_wav"):  # piper-tts >= 1.3
            try:
                from piper import SynthesisConfig
                v.synthesize_wav(text, wf, syn_config=SynthesisConfig(length_scale=C.TTS_SPEED, speaker_id=spk))
            except ImportError:
                v.synthesize_wav(text, wf)
        else:  # bản cũ
            kw = {"length_scale": C.TTS_SPEED}
            if spk is not None:
                kw["speaker_id"] = spk
            v.synthesize(text, wf, **kw)


def _tts_say(text, out_wav, voice=None):
    """Giọng có sẵn của macOS (cài thêm trong Cài đặt > Trợ năng > Nội dung được đọc > Giọng hệ thống)."""
    aiff = Path(out_wav).with_suffix(".aiff")
    subprocess.run(["say", "-v", voice or C.TTS_SAY_VOICE, "-o", str(aiff), text], check=True)
    subprocess.run([C.FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-i", str(aiff),
                    "-ar", "22050", "-ac", "1", str(out_wav)], check=True)
    aiff.unlink(missing_ok=True)


def tts(text, out_wav, engine=None, voice=None, speaker=None):
    global _tts_fail
    text = ai.spoken(textfix.safe(text))  # chữ Hán không đọc được; tên riêng đọc theo cách bạn ghi trong names.txt
    if not re.search(r"\w", text or ""):  # chỉ có dấu câu / ký hiệu / rỗng: không có gì để đọc
        return _silence(out_wav)
    engine = (engine or C.TTS_ENGINE).lower()
    if engine == "say":
        return _tts_say(text, out_wav, voice)
    try:
        _tts_piper(text, out_wav, voice, speaker)
        _tts_fail = 0
    except ImportError:
        if shutil.which("say"):
            print("   ⚠️  Chưa cài piper-tts (pip install piper-tts), tạm dùng giọng macOS")
            C.TTS_ENGINE = "say"
            return _tts_say(text, out_wav, voice)
        raise RuntimeError("Chưa cài piper-tts. Chạy: pip install piper-tts")
    except (wave.Error, EOFError):
        # Piper không tạo ra âm thanh nào cho câu này (câu quá lạ). Thay bằng im lặng, đừng làm chết cả video.
        _tts_fail += 1
        if _tts_fail > 25:
            raise RuntimeError("Giọng đọc liên tục không tạo ra âm thanh. Kiểm tra lại piper-tts và file giọng "
                               "trong thư mục voices/.")
        _silence(out_wav)


def _audio_seconds(path):
    out = subprocess.run([C.FFPROBE, "-v", "error", "-show_entries", "format=duration",
                          "-of", "default=nw=1:nk=1", str(path)], capture_output=True, text=True).stdout
    return float(out.strip() or 0)


# =============== 3. GHÉP VIDEO ===============
def _render_scene(src, out, start, dur, voice_wav, meta, text):
    w = min(meta["width"], 1920) // 2 * 2
    h = int(w * meta["height"] / meta["width"]) // 2 * 2
    inputs = ["-ss", f"{start:.2f}", "-t", f"{dur:.2f}", "-i", str(src), "-i", str(voice_wav)]
    chains = [f"[0:v]scale={w}:{h},setsar=1,fps=30[vbase]"]
    label = "vbase"
    logo = C.logo_file()
    if logo:
        inputs += ["-i", str(logo)]
        chains.append(render._logo_chain(label, "vlogo", w, 2))
        label = "vlogo"

    cues = subs.split_cue(text, 0, dur - 0.3, 26 if h > w else 42) if C.RECAP_SUBS else []
    if cues or C.WATERMARK_TEXT:
        vertical = h > w
        size = int((w if vertical else h) * (0.06 if vertical else 0.055))
        ass = subs.write_ass(Path(out).with_suffix(".ass"), w, h, cues, font=C.SUB_FONT,
                             sub_size=size, sub_align=2, sub_margin_v=int(h * 0.07), duration=dur,
                             watermark=C.WATERMARK_TEXT or None, wm_every=C.WATERMARK_EVERY,
                             wm_opacity=C.WATERMARK_OPACITY)
        chains.append(f"[{label}]subtitles={Path(ass).name}[vout]")
        label = "vout"

    if meta["has_audio"]:  # tiếng gốc nhỏ làm nền + giọng đọc
        chains.append(f"[0:a]volume={C.RECAP_BG_VOLUME},aresample=48000[abg];"
                      f"[1:a]aresample=48000,volume=1.6[avo];"
                      f"[abg][avo]amix=inputs=2:duration=longest:normalize=0[aout]")
    else:
        chains.append("[1:a]aresample=48000,apad[aout]")
    cmd = [C.FFMPEG, "-y", "-hide_banner", *inputs, "-filter_complex", ";".join(chains),
           "-map", f"[{label}]", "-map", "[aout]", "-t", f"{dur:.2f}", "-ac", "2",
           *render._encode_args(render._bps(C.CLIP_BITRATE)), Path(out).name]
    render._run(cmd, cwd=Path(out).parent)


def build(src, out_path, script, meta, work_dir):
    """TTS từng cảnh rồi ghép thành video tóm tắt. Có lưu tiến độ theo cảnh."""
    render._check_ffmpeg()
    work = Path(work_dir)
    work.mkdir(parents=True, exist_ok=True)
    scenes = script["scenes"]
    parts = []
    for i, sc in enumerate(scenes):
        wav = work / f"voice_{i:03d}.wav"
        part = work / f"scene_{i:03d}.mp4"
        if not part.exists():
            if not wav.exists():
                tts(sc["narration"], wav)
            voice_len = _audio_seconds(wav)
            dur = voice_len + C.RECAP_GAP_SECONDS
            start = min(sc["start"], max(0.0, meta["duration"] - dur))
            _render_scene(src, part, start, dur, wav, meta, sc["narration"])
        parts.append(part)
        print(f"   🎬 cảnh tóm tắt {i + 1}/{len(scenes)}")

    lst = work / "list.txt"
    lst.write_text("".join(f"file '{p.name}'\n" for p in parts), encoding="utf-8")
    render._run([C.FFMPEG, "-y", "-hide_banner", "-f", "concat", "-safe", "0", "-i", lst.name,
                 "-c", "copy", "-movflags", "+faststart", str(Path(out_path).resolve())], cwd=work)
    return Path(out_path)
