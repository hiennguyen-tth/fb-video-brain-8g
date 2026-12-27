"""Dùng phụ đề CÓ SẴN của video thay vì nghe đoán bằng AI: file .srt/.vtt/.ass cùng tên đặt cạnh video
(vd video.mp4 + video.vi.srt), hoặc phụ đề nhúng trong file mp4/mkv. Chữ, tên riêng và giờ đều chính xác hơn."""
import json
import re
import subprocess
from pathlib import Path

import config as C

_TEXT_CODECS = {"subrip", "srt", "ass", "ssa", "webvtt", "mov_text", "text"}  # bỏ phụ đề dạng ảnh (PGS, DVD)
_SUB_EXT = (".srt", ".vtt", ".ass", ".ssa")
_LANG = {"vie": "vi", "vi": "vi", "vietnamese": "vi", "chi": "zh", "zho": "zh", "zh": "zh", "chinese": "zh",
         "cmn": "zh", "yue": "zh", "eng": "en", "en": "en", "english": "en", "kor": "ko", "ko": "ko",
         "korean": "ko", "jpn": "ja", "ja": "ja", "japanese": "ja", "tha": "th", "th": "th", "thai": "th",
         "fra": "fr", "fre": "fr", "fr": "fr", "spa": "es", "es": "es", "ind": "id", "id": "id",
         "rus": "ru", "ru": "ru", "deu": "de", "ger": "de", "de": "de"}
_VI_CHARS = set("ăâđêôơưàáạảãằắặẳẵầấậẩẫèéẹẻẽềếệểễìíịỉĩòóọỏõồốộổỗờớợởỡùúụủũừứựửữỳýỵỷỹ")
_TIME = re.compile(r"(?:(\d+):)?(\d{1,2}):(\d{2})[,.](\d{1,3})\s*-->\s*(?:(\d+):)?(\d{1,2}):(\d{2})[,.](\d{1,3})")


def norm_lang(tag):
    """'vie' / 'vi' / 'zh-CN' / 'Vietnamese' -> 'vi' / 'zh'... None nếu không biết."""
    if not tag:
        return None
    first = re.split(r"[-_.\s]", str(tag).strip().lower())[0]
    return _LANG.get(first)


def guess_lang(text):
    """Đoán ngôn ngữ của chữ qua bộ chữ (dùng khi file/luồng phụ đề không ghi ngôn ngữ)."""
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return "en"
    n = len(letters)
    hangul = sum(1 for c in letters if "\uac00" <= c <= "\ud7af")
    kana = sum(1 for c in letters if "\u3040" <= c <= "\u30ff")
    han = sum(1 for c in letters if "\u4e00" <= c <= "\u9fff")
    if hangul / n > 0.2:
        return "ko"
    if kana / n > 0.1:
        return "ja"
    if han / n > 0.2:
        return "zh"
    if sum(1 for c in letters if c.lower() in _VI_CHARS) / n > 0.08:
        return "vi"
    if sum(1 for c in letters if "\u0400" <= c <= "\u04ff") / n > 0.3:
        return "ru"
    if sum(1 for c in letters if "\u0e00" <= c <= "\u0e7f") / n > 0.3:
        return "th"
    return "en"


def _read(path):
    data = Path(path).read_bytes()
    for enc in ("utf-8-sig", "utf-16", "gb18030", "latin-1"):
        try:
            return data.decode(enc)
        except (UnicodeDecodeError, UnicodeError):
            continue
    return data.decode("utf-8", errors="ignore")


def _clean(text):
    text = re.sub(r"<[^>]+>", "", text)           # <i> <b> <font ...>
    text = re.sub(r"\{\\[^}]*\}", "", text)        # {\an8} và các mã của .ass
    text = text.replace("\\N", " ").replace("\\n", " ").replace("&nbsp;", " ")
    text = re.sub(r"[♪♫]+", " ", text)
    return " ".join(text.split())


def _sec(h, m, s, ms):
    return int(h or 0) * 3600 + int(m) * 60 + int(s) + int(ms.ljust(3, "0")) / 1000


def parse_srt(raw):
    """Đọc nội dung .srt (và .vtt) thành [{start, end, text}]."""
    cues = []
    for block in re.split(r"\r?\n\s*\r?\n", raw.replace("\ufeff", "").strip()):
        lines = block.splitlines()
        for k, line in enumerate(lines):
            m = _TIME.search(line)
            if not m:
                continue
            a, b = _sec(*m.group(1, 2, 3, 4)), _sec(*m.group(5, 6, 7, 8))
            text = _clean(" ".join(lines[k + 1:]))
            if text and re.search(r"\w", text) and b > a:
                cues.append({"start": a, "end": b, "text": text})
            break
    return sorted(cues, key=lambda c: c["start"])


def _ffmpeg_to_srt(args, out):
    r = subprocess.run([C.FFMPEG, "-y", "-hide_banner", "-loglevel", "error", *args, str(out)],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[-300:])


def sidecars(video):
    """File phụ đề cùng tên đặt cạnh video: video.srt, video.vi.srt, video.zh-CN.vtt ..."""
    video = Path(video)
    out = []
    for f in sorted(video.parent.iterdir()):
        if f.suffix.lower() not in _SUB_EXT:
            continue
        if f.stem == video.stem:
            out.append((f, None))
        elif f.stem.startswith(video.stem + "."):
            out.append((f, f.stem[len(video.stem) + 1:]))
    return out


def embedded(video):
    """Các luồng phụ đề dạng chữ nhúng trong file video: [(số_luồng, mã_ngôn_ngữ)]."""
    r = subprocess.run([C.FFPROBE, "-v", "error", "-select_streams", "s", "-show_entries",
                        "stream=index,codec_name:stream_tags=language", "-of", "json", str(video)],
                       capture_output=True, text=True)
    try:
        info = json.loads(r.stdout or "{}")
    except ValueError:
        return []
    return [(s["index"], (s.get("tags") or {}).get("language"))
            for s in info.get("streams", []) if s.get("codec_name") in _TEXT_CODECS]


def _sane(cues, duration):
    """Loại phụ đề có vẻ không thuộc video này hoặc quá thưa."""
    if len(cues) < 5:
        return False
    if cues[-1]["start"] > duration + 60:  # dòng cuối nằm xa sau khi video đã hết: phụ đề của video khác
        return False
    spoken = sum(c["end"] - c["start"] for c in cues)
    return len(cues) >= 20 or spoken >= 0.1 * duration


def find_best(video, work_dir, duration):
    """Tìm phụ đề có sẵn tốt nhất. Ưu tiên đúng ngôn ngữ đích (khỏi phải dịch), sau đó là bản nhiều dòng nhất.
    Trả về {"segments", "lang", "source"} hoặc None nếu video không có phụ đề dùng được."""
    work = Path(work_dir)
    work.mkdir(parents=True, exist_ok=True)
    cands = []

    def add(cues, tag, source):
        if _sane(cues, duration):
            lang = norm_lang(tag) or guess_lang(" ".join(c["text"] for c in cues[:200]))
            cands.append({"segments": cues, "lang": lang, "source": source})

    for f, tag in sidecars(video):
        try:
            if f.suffix.lower() == ".srt":
                raw = _read(f)
            else:  # .vtt/.ass/.ssa: ffmpeg đổi sang .srt
                conv = work / f"{f.stem}.conv.srt"
                _ffmpeg_to_srt(["-i", str(f)], conv)
                raw = _read(conv)
            add(parse_srt(raw), tag, f"file {f.name}")
        except Exception:
            continue
    for idx, tag in embedded(video):
        try:
            out = work / f"embedded_{idx}.srt"
            _ffmpeg_to_srt(["-i", str(video), "-map", f"0:{idx}"], out)
            add(parse_srt(_read(out)), tag, f"phụ đề nhúng trong video (luồng {idx}" + (f", {tag}" if tag else "") + ")")
        except Exception:
            continue
    if not cands:
        return None
    target = C.TARGET_LANG_CODE.split("-")[0].lower()
    cands.sort(key=lambda c: (c["lang"] != target, -len(c["segments"])))
    return cands[0]
