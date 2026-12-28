"""Bộ não 100% local: mlx-whisper (nghe) + Qwen3.5 qua Ollama (nhìn, dịch, chọn highlight, viết bài)."""
import gc
import json
import re
import subprocess
import time
from pathlib import Path
from pydantic import BaseModel, Field, ValidationError
import httpx
import ollama

import config as C
import textfix

client = ollama.Client(host=C.OLLAMA_HOST, timeout=C.LLM_TIMEOUT)  # có thời gian chờ tối đa, không chờ vô tận


def est_tokens(text):
    """Ước lượng số token (hơi dư cho an toàn): chữ Hàn/Hán/Nhật ~1,3 token mỗi chữ, chữ Latinh/Việt ~0,5."""
    return sum(1.3 if ord(c) > 0x2E80 else 0.5 for c in text)


def fit(text, budget):
    """Rút gọn văn bản cho vừa ngân sách token (lấy đều các dòng khắp đoạn), để lời nhắc không tràn bộ nhớ ngữ cảnh.
    Tràn ngữ cảnh làm model mất phần hướng dẫn ở đầu rồi chạy loạn."""
    if est_tokens(text) <= budget:
        return text
    lines = text.splitlines()
    if len(lines) <= 1:
        return text[:max(1, int(budget / 1.3))]
    k = int(est_tokens(text) // budget) + 1
    return "\n".join(lines[::k])


def _speech_budget(extra=2600):
    """Ngân sách token cho phần lời thoại trong 1 lời nhắc: bộ nhớ ngữ cảnh trừ hướng dẫn, mô tả hình và chỗ cho câu trả lời."""
    return max(400, C.NUM_CTX - extra)
_STRUCTURED_OK = C.STRUCTURED_OUTPUT  # tự tắt nếu bản Ollama không hỗ trợ structured output


class StructuredUnavailable(Exception):
    pass
_TS = re.compile(r"^\[(\d+)s\]")


def hms(sec):
    sec = int(sec)
    h, m, s = sec // 3600, sec % 3600 // 60, sec % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


# =============== 0. Quản lý RAM ===============
def unload_llm():
    """Đẩy Qwen ra khỏi RAM (dùng trước khi chạy Whisper hoặc render)."""
    for m in {C.MODEL, C.TRANSLATE_MODEL}:
        try:
            client.generate(model=m, prompt="", keep_alive=0)
        except Exception:
            pass


# =============== 1. NGHE: lời thoại ===============
def _is_junk(s):
    """Câu Whisper 'nghe nhầm' khi thật ra không có lời nói (nhạc, tiếng động) hoặc lặp chữ vô nghĩa."""
    if not re.search(r"\w", s["text"]):
        return True                                                  # chỉ có ♪ ... -
    if s.get("no_speech_prob", 0) > 0.6 and s.get("avg_logprob", 0) < -1.0:
        return True                                                  # không có người nói
    return s.get("compression_ratio", 0) > 2.4                       # lặp chữ vô nghĩa


def _whisper(path, language, quiet=False):
    import mlx_whisper
    r = mlx_whisper.transcribe(
        str(path),
        path_or_hf_repo=C.WHISPER_MODEL,
        language=language,
        condition_on_previous_text=False,  # giảm lặp chữ khi có nhạc nền
        verbose=False,                     # hiện thanh tiến trình
    )
    raw = [s for s in r.get("segments", []) if s["text"].strip()]
    segs = []
    for s in raw:
        text = s["text"].strip()
        if _is_junk(s):
            continue
        if len(segs) >= 2 and segs[-1]["text"] == text and segs[-2]["text"] == text:  # lặp quá 2 lần liên tiếp
            continue
        segs.append({"start": float(s["start"]), "end": float(s["end"]), "text": text})
    if len(raw) > len(segs) and not quiet:
        print(f"   🧹 Bỏ {len(raw) - len(segs)}/{len(raw)} câu nghe nhầm (nhạc nền, tiếng động, lặp vô nghĩa)")
    lang = r.get("language", "") or ""
    del r
    _free_mlx()
    return segs, lang


def detect_language(wav_path, duration):
    """Nhận diện ngôn ngữ NÓI bằng cách nghe thử vài đoạn 30 giây rải đều trong video rồi bỏ phiếu.
    (Chỉ nghe đoạn đầu dễ sai nếu mở đầu là nhạc hoặc im lặng.) Trả về mã như 'zh', hoặc None nếu không có lời nói."""
    if C.WHISPER_LANG:
        return C.WHISPER_LANG
    unload_llm()
    wav_path = Path(wav_path)
    n = 1 if duration <= 90 else (3 if duration <= 900 else 5)
    votes = {}
    for k in range(n):
        t0 = 0.0 if n == 1 else max(0.0, duration * (k + 1) / (n + 1) - 15)
        sample = wav_path.with_name(f"lang_{k}.wav")
        subprocess.run([C.FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{t0:.1f}", "-t", "30",
                        "-i", str(wav_path), str(sample)], check=True)
        try:
            segs, lg = _whisper(sample, None, quiet=True)
        finally:
            sample.unlink(missing_ok=True)
        chars = sum(len(s["text"]) for s in segs)
        if lg and chars >= 10:
            votes[lg] = votes.get(lg, 0) + chars
    if not votes:
        return None
    print(f"   🗣  Nhận diện ngôn ngữ từ {n} mẫu: " +
          ", ".join(f"{k} ({v} ký tự)" for k, v in sorted(votes.items(), key=lambda x: -x[1])))
    return max(votes, key=votes.get)


def transcribe(wav_path, duration=0):
    """Trả về (segments, lang). Âm thanh dài được chia đoạn để không tràn RAM."""
    unload_llm()
    wav_path = Path(wav_path)
    lang = C.WHISPER_LANG
    if not lang and duration > 90:
        lang = detect_language(wav_path, duration)  # nghe nhiều đoạn rồi bỏ phiếu, chắc hơn chỉ nghe đoạn đầu
    chunk = C.WHISPER_CHUNK_MINUTES * 60
    if duration <= chunk * 1.2:
        return _whisper(wav_path, lang)

    segments = []
    n = int(duration // chunk) + 1
    for k in range(n):
        t0 = k * chunk
        if t0 >= duration - 1:
            break
        part = wav_path.with_name(f"part_{k:03d}.wav")
        subprocess.run([C.FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-ss", str(t0),
                        "-t", str(chunk), "-i", str(wav_path), str(part)], check=True)
        segs, detected = _whisper(part, lang)
        lang = lang or detected  # đoạn đầu nhận diện ngôn ngữ, các đoạn sau dùng theo
        segments += [{**s, "start": s["start"] + t0, "end": s["end"] + t0} for s in segs]
        part.unlink(missing_ok=True)
        print(f"   🎧 đã nghe {k + 1}/{n} đoạn")
    return segments, lang or ""


def _free_mlx():
    gc.collect()
    try:
        import mlx.core as mx
        (getattr(mx, "clear_cache", None) or mx.metal.clear_cache)()
    except Exception:
        pass


def as_lines(segments, texts=None):
    texts = texts or [s["text"] for s in segments]
    return "\n".join(f"[{s['start']:.0f}s] {t}" for s, t in zip(segments, texts) if t)


def lines_between(transcript, t0, t1, max_chars=None):
    out = []
    for line in transcript.splitlines():
        m = _TS.match(line)
        if m and t0 <= int(m.group(1)) < t1:
            out.append(line)
    text = "\n".join(out)
    return text[:max_chars] if max_chars else text


# =============== 2. Gọi Qwen local ===============
def name_rule():
    """Quy tắc dặn AI về tên riêng bằng chữ Hán/Hàn/Nhật, tuỳ ngôn ngữ đích."""
    if not textfix.needs_latin():
        return ""
    if C.TARGET_LANG_CODE.lower().startswith("vi"):
        return ("QUY TẮC TÊN RIÊNG: tuyệt đối KHÔNG để chữ Hán/Hàn/Nhật trong kết quả. "
                "Tên người, địa danh TIẾNG TRUNG: phiên âm Hán-Việt, viết hoa từng chữ (东阳 -> Đông Dương, 李明 -> Lý Minh). "
                "Tên người TIẾNG HÀN: phiên âm La-tinh chuẩn, mỗi âm tiết viết hoa, cách nhau dấu cách, không gạch nối "
                "(김서진 -> Kim Seo Jin). Tên TIẾNG NHẬT: phiên âm Hepburn (田中 -> Tanaka). "
                "Thương hiệu đã viết bằng chữ Latinh thì giữ nguyên. Tuyệt đối không tự bịa tên không có trong lời thoại.")
    return (f"QUY TẮC TÊN RIÊNG: tuyệt đối KHÔNG để chữ Hán/Hàn/Nhật trong kết quả. "
            f"Viết tên riêng bằng chữ Latinh (pinyin hoặc romaji) cho phù hợp với {C.TARGET_LANG}.")


_GLOSSARY = []  # [(tên gốc, cách viết bằng ngôn ngữ đích)] của video đang xử lý


def set_glossary(items):
    """items: [(gốc, việt)] hoặc [(gốc, việt, bắt_buộc)]. Mục do người dùng ghi là bắt buộc, do AI lập chỉ là gợi ý."""
    global _GLOSSARY
    _GLOSSARY = [(i[0], i[1], bool(i[2]) if len(i) > 2 else False) for i in (items or []) if i[0] and i[1]]


_NAMES = []   # tên do người dùng ghi trong names.txt: {"src", "vi", "say", "aliases"}
_SAY = {}     # {tên hiển thị: cách đọc} chỉ dùng cho giọng đọc


def parse_names(text):
    """Mỗi dòng: tên gốc = tên Việt | cách đọc ; tên nghe nhầm 1, tên nghe nhầm 2   (# là ghi chú)"""
    out = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        src, rest = line.split("=", 1)
        main, _, alias = rest.partition(";")
        vi, _, say = main.partition("|")
        src, vi, say = src.strip(), vi.strip(), say.strip()
        if not src or not vi:
            continue
        out.append({"src": src, "vi": vi, "say": say or None,
                    "aliases": [a.strip() for a in re.split(r"[,，、;]", alias) if a.strip()]})
    return out


def load_names(video_path=None):
    """names.txt ở thư mục dự án (dùng cho mọi video) + video.names.txt đặt cạnh video (riêng cho video đó, ưu tiên hơn)."""
    files = [C.NAMES_FILE]
    if video_path:
        files.append(Path(video_path).with_suffix(".names.txt"))
    merged = {}
    for f in files:
        if f.exists():
            for e in parse_names(f.read_text(encoding="utf-8", errors="ignore")):
                merged[e["src"]] = e
    return list(merged.values())


def set_names(names, ai_items=None):
    """Đặt bảng tên cho video đang xử lý: tên bạn ghi là BẮT BUỘC, tên AI lập chỉ để GỢI Ý (không đè lên tên của bạn)."""
    global _NAMES, _SAY
    _NAMES = list(names or [])
    _SAY = {e["vi"]: e["say"] for e in _NAMES if e.get("say")}
    have = {e["src"] for e in _NAMES}
    set_glossary([(e["src"], e["vi"], True) for e in _NAMES]
                 + [(s, v, False) for s, v in (ai_items or []) if s not in have])


def apply_aliases(segments, names):
    """Sửa các tên bị AI nghe nhầm (do bạn liệt kê sau dấu ;) về đúng tên gốc, trước khi dịch."""
    n = 0
    for e in names or []:
        for a in e["aliases"]:
            for s in segments:
                if a in s["text"]:
                    s["text"] = s["text"].replace(a, e["src"])
                    n += 1
    return n


def spoken(text):
    """Chỉ dùng cho GIỌNG ĐỌC: đổi tên hiển thị sang cách đọc (vd 'Kim Seo Jin' -> 'Kim Xơ Chin'). Phụ đề vẫn giữ nguyên."""
    for vi, say in sorted(_SAY.items(), key=lambda x: -len(x[0])):
        text = re.sub(rf"(?<!\w){re.escape(vi)}(?!\w)", say, text)
    return text


def _glossary_rule(messages):
    """Chỉ nhắc những tên có xuất hiện trong lời nhắc này (đỡ dài), để cả video gọi MỘT tên duy nhất cho mỗi nhân vật."""
    text = " ".join(m["content"] for m in messages if isinstance(m.get("content"), str))
    hits = [(s, v, f) for s, v, f in _GLOSSARY if s in text or v in text]
    out = []
    fixed = [f"{s} = {v}" for s, v, f in hits if f][:20]
    sugg = [f"{s} = {v}" for s, v, f in hits if not f][:20]
    if fixed:
        out.append("BẢNG TÊN RIÊNG (BẮT BUỘC dùng đúng cách viết này, nhất quán trong cả video): " + "; ".join(fixed))
    if sugg:
        out.append("Tên riêng nên viết thống nhất như sau (gợi ý): " + "; ".join(sugg))
    return "\n".join(out)


def _with_rules(messages):
    if any("images" in m for m in messages):  # lời nhắc xem ảnh cần ghi nguyên văn chữ trên màn hình
        return messages
    rule = "\n\n".join(r for r in (name_rule(), _glossary_rule(messages)) if r)
    if not rule:
        return messages
    msgs = [dict(m) for m in messages]
    if msgs[0]["role"] == "system":
        if rule not in msgs[0]["content"]:
            msgs[0]["content"] += "\n\n" + rule
    else:
        msgs.insert(0, {"role": "system", "content": rule})
    return msgs


def _chat(messages, fmt=None, temperature=0.3, retries=3, max_tokens=None, model=None, nmt=False):
    """nmt=True: model dịch chuyên dụng (TranslateGemma) chỉ nhận đúng 1 lời nhắc theo khuôn cố định,
    nên không chèn quy tắc hệ thống và không gửi tham số think."""
    if not nmt:
        messages = _with_rules(messages)
    use_model = model or C.MODEL
    for attempt in range(1, retries + 1):
        try:
            kwargs = dict(
                model=use_model, messages=messages, format=fmt, keep_alive=C.KEEP_ALIVE,
                options={"num_ctx": C.NUM_CTX, "temperature": temperature,
                         "num_predict": max_tokens or C.LLM_MAX_TOKENS},  # chặn model viết lan man vô tận
            )
            if not nmt:
                kwargs["think"] = False  # không cần suy luận dài -> nhanh hơn nhiều
            r = client.chat(**kwargs)
            return r.message.content.strip()
        except httpx.TimeoutException:
            if fmt is not None:
                # Ollama bản MLX mới hay treo ở bước structured output (xử lý xong lời nhắc rồi đứng im).
                # Bỏ ép schema, chuyển sang JSON bằng prompt thay vì chờ thêm.
                unload_llm()
                time.sleep(3)
                raise StructuredUnavailable("structured output bị treo (timeout)") from None
            if attempt >= min(retries, 2):
                raise RuntimeError(
                    f"Ollama không trả lời sau {C.LLM_TIMEOUT:.0f} giây (model bị treo hoặc máy thiếu RAM). "
                    "Thử: bấm Ctrl+C, chạy lại ./start_ollama_8gb.sh, đóng bớt ứng dụng nặng. "
                    "Muốn bỏ bước dò highlight: CLIPS_ENABLED=false trong .env") from None
            print(f"   ⚠️  Ollama quá chậm (hơn {C.LLM_TIMEOUT:.0f}s), giải phóng model rồi thử lại...")
            unload_llm()
            time.sleep(5)
        except ollama.ResponseError as e:
            if fmt is not None and (e.status_code == 501 or "structured output" in str(e.error).lower()):
                raise StructuredUnavailable(str(e.error)) from e
            if e.status_code == 404:
                raise RuntimeError(f"Chưa có model {use_model}. Chạy: ollama pull {use_model}") from e
            if attempt == retries or e.status_code not in (500, 502, 503):
                raise RuntimeError(
                    f"Ollama lỗi {e.status_code}: {e.error}\n"
                    "Nếu là lỗi 500 thì thường do thiếu RAM. Thử: đóng Chrome/app nặng, chạy ./start_ollama_8gb.sh, "
                    "hoặc đặt MODEL=qwen3.5:2b trong .env") from e
            print(f"   ⚠️  Ollama lỗi {e.status_code} (lần {attempt}), giải phóng RAM rồi thử lại...")
            unload_llm()
            time.sleep(5 * attempt)


JSON_INSTRUCTION = """

=== ĐỊNH DẠNG TRẢ LỜI ===
Chỉ trả về MỘT object JSON hợp lệ theo JSON Schema dưới đây.
Không viết gì khác ngoài JSON, không dùng ```, không giải thích.
QUAN TRỌNG: bên trong các chuỗi chữ KHÔNG dùng dấu ngoặc kép ("), nếu cần trích lời thì dùng dấu nháy đơn (').
JSON Schema:
{schema}"""


def _prompt_schema(schema):
    """Bỏ các khoá 'title' mô tả (chính là tên lớp như '_RecapPost') khỏi schema đưa cho AI, vì model nhỏ hay chép
    nhầm nó thành nội dung của trường 'title'. Tên TRƯỜNG (kể cả trường tên 'title') được giữ nguyên."""
    def clean(node):
        if isinstance(node, dict):
            out = {}
            for k, v in node.items():
                if k == "title" and isinstance(v, str):
                    continue
                out[k] = ({name: clean(sub) for name, sub in v.items()}
                          if k == "properties" and isinstance(v, dict) else clean(v))
            return out
        if isinstance(node, list):
            return [clean(x) for x in node]
        return node
    return clean(schema)


def _echoes_schema(obj, model_cls):
    """Một trường đang chứa tên lớp (vd tiêu đề = '_RecapPost') nghĩa là model chép schema chứ không viết nội dung."""
    names = {model_cls.__name__, model_cls.__name__.lstrip("_")}
    return any(isinstance(v, str) and v.strip() in names for v in obj.model_dump().values())


def _extract_json(text):
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    text = re.sub(r"```(?:json)?", "", text).strip()
    a, b = text.find("{"), text.rfind("}")
    if a < 0 or b <= a:
        raise ValueError("không tìm thấy JSON trong câu trả lời")
    return json.loads(text[a:b + 1])


def _json_chat(messages, model_cls, temperature=0.4, tries=3, max_tokens=None, model=None):
    """Hỏi model và nhận JSON đúng schema.
    Ưu tiên structured output của Ollama; nếu bản Ollama không hỗ trợ (lỗi 501)
    thì tự chuyển sang yêu cầu JSON bằng prompt + bóc tách + kiểm tra + nhờ model sửa."""
    global _STRUCTURED_OK
    schema = model_cls.model_json_schema()
    if _STRUCTURED_OK:
        try:
            raw = _chat(messages, fmt=schema, temperature=temperature, max_tokens=max_tokens, model=model)
            obj = model_cls.model_validate_json(raw)
            if not _echoes_schema(obj, model_cls):
                return obj
        except StructuredUnavailable:
            _STRUCTURED_OK = False
            print("   ℹ️  Ollama bản này không hỗ trợ structured output -> chuyển sang chế độ JSON thường")
        except ValidationError:
            pass

    msgs = [*messages[:-1], {**messages[-1], "content": messages[-1]["content"] + JSON_INSTRUCTION.format(
        schema=json.dumps(_prompt_schema(schema), ensure_ascii=False))}]
    last = None
    for _ in range(tries):
        raw = _chat(msgs, temperature=temperature, max_tokens=max_tokens, model=model)
        try:
            obj = model_cls.model_validate(_extract_json(raw))
            if _echoes_schema(obj, model_cls):
                raise ValueError("một trường đang ghi tên schema thay vì nội dung thật, hãy viết nội dung thật")
            return obj
        except (ValueError, ValidationError) as e:
            last = e
            msgs = [*msgs, {"role": "assistant", "content": raw},
                    {"role": "user", "content": f"JSON chưa hợp lệ: {str(e)[:300]}\n"
                                                "Hãy trả lại CHỈ một object JSON đúng schema, không giải thích."}]
            temperature = 0.2
    raise RuntimeError(f"Model không trả được JSON hợp lệ sau {tries} lần: {last}")


# =============== 3. DỊCH phụ đề ===============
def needs_translation(lang_code):
    return bool(lang_code) and lang_code != C.TARGET_LANG_CODE


class _Lines(BaseModel):
    lines: list[str]


LANG_NAMES = {"zh": "tiếng Trung", "en": "tiếng Anh", "ko": "tiếng Hàn", "ja": "tiếng Nhật", "th": "tiếng Thái",
              "fr": "tiếng Pháp", "es": "tiếng Tây Ban Nha", "de": "tiếng Đức", "ru": "tiếng Nga",
              "id": "tiếng Indonesia", "vi": "tiếng Việt"}


def lang_name(code):
    return LANG_NAMES.get((code or "").lower().split("-")[0], code)


TRANSLATE_PROMPT = """Bạn là dịch giả phim chuyên nghiệp, đang dịch phụ đề từ {src} sang {target}.
{context}{prev}{nxt}
Hãy dịch {n} dòng ở cuối. Trả về JSON {{"lines": [...]}} có ĐÚNG {n} phần tử, theo đúng thứ tự, mỗi phần tử là bản dịch của 1 dòng.

Cách dịch:
- Dịch THOÁT Ý, đúng như người bản xứ nói chuyện tự nhiên. KHÔNG dịch từng chữ. Thành ngữ, tục ngữ, cách nói đặc trưng thì dùng cách diễn đạt tương đương trong {target}.
- Xưng hô đúng quan hệ và bối cảnh (ví dụ anh/em, ta/ngươi, bệ hạ/thần, cô/cậu), thống nhất trong cả video.
- Câu ngắn gọn, dễ đọc thành tiếng, độ dài không quá khoảng 1,3 lần câu gốc.
- Dòng bị cắt dở giữa câu thì dịch nối mạch với dòng liền trước/sau, không bịa thêm ý.
- Nếu đầu dòng có "(tối đa N chữ)": đó là giới hạn độ dài để bản dịch đọc kịp nhịp người nói, hãy diễn đạt gọn trong giới hạn đó. KHÔNG chép phần "(tối đa ... chữ)" vào kết quả.
- Không giải thích, không ghi chú, không để sót chữ gốc.

{numbered}"""


_SLOT_TAG = re.compile(r"^\(?\s*tối đa\s*\d+\s*chữ\s*\)?\s*", re.I)

# ---- Model dịch chuyên dụng (TranslateGemma): chỉ nhận đúng MỘT lời nhắc theo khuôn cố định ----
_NMT_LANGS = {"ko": ("Korean", "ko"), "zh": ("Chinese", "zh-Hans"), "ja": ("Japanese", "ja"), "en": ("English", "en"),
              "vi": ("Vietnamese", "vi"), "th": ("Thai", "th"), "fr": ("French", "fr"), "es": ("Spanish", "es"),
              "de": ("German", "de"), "ru": ("Russian", "ru"), "id": ("Indonesian", "id")}
NMT_PROMPT = ("You are a professional {sn} ({sc}) to {tn} ({tc}) translator. Your goal is to accurately convey the "
              "meaning and nuances of the original {sn} text while adhering to {tn} grammar, vocabulary, and cultural "
              "sensitivities.\nProduce only the {tn} translation, without any additional explanations or commentary. "
              "Please translate the following {sn} text into {tn}:\n\n\n{text}")


def is_nmt():
    return "translategemma" in (C.TRANSLATE_MODEL or "").lower()


def _nmt_lang(code, fallback=None):
    return _NMT_LANGS.get((code or "").lower().split("-")[0], (fallback or code, code))


def _prep_names(text):
    """Thay tên gốc bằng tên Việt NGAY TRONG câu gốc: model dịch thường giữ nguyên chữ Latinh nên tên sẽ ra đúng ý bạn."""
    for s, v, fixed in sorted(_GLOSSARY, key=lambda x: -len(x[0])):
        if fixed and s in text:
            text = text.replace(s, v)
    return text


def _nmt_call(text, src):
    sn, sc = _nmt_lang(src)
    tn, tc = _nmt_lang(C.TARGET_LANG_CODE, C.TARGET_LANG)
    return _chat([{"role": "user", "content": NMT_PROMPT.format(sn=sn, sc=sc, tn=tn, tc=tc, text=text)}],
                 temperature=0.1, max_tokens=max(300, 60 * (text.count("\n") + 1)),
                 model=C.TRANSLATE_MODEL, nmt=True)


def _nmt_batch(texts, src):
    prepped = [_prep_names(t) for t in texts]
    if len(prepped) > 1:
        out = _nmt_call("\n".join(f"{i + 1}. {t}" for i, t in enumerate(prepped)), src)
        raw = [x for x in out.splitlines() if x.strip()]
        if len(raw) == len(prepped) and all(re.match(r"\s*\d+[.)]", x) for x in raw):
            return [re.sub(r"^\s*\d+[.)]\s*", "", x).strip() for x in raw]
    return [_nmt_call(t, src).strip() or t for t in prepped]  # lệch dòng hoặc chỉ 1 câu: dịch từng câu một


def _bullets(items):
    return "\n".join(f"- {t}" for t in items)


def _translate_batch(texts, src, context="", prev=None, nxt=None, slots=None):
    numbered = "\n".join(f"{i + 1}. " + (f"(tối đa {slots[i]} chữ) " if slots else "") + t
                         for i, t in enumerate(texts))
    msg = [{"role": "user", "content": TRANSLATE_PROMPT.format(
        n=len(texts), src=lang_name(src), target=C.TARGET_LANG, numbered=numbered,
        context=f"BỐI CẢNH VIDEO: {context}\n\n" if context else "",
        prev=("CÁC DÒNG ĐÃ DỊCH NGAY TRƯỚC ĐÓ (chỉ để nối mạch, KHÔNG dịch lại):\n" + _bullets(prev) + "\n\n") if prev else "",
        nxt=("CÁC DÒNG NGAY SAU (chỉ để hiểu ngữ cảnh, KHÔNG dịch):\n" + _bullets(nxt) + "\n\n") if nxt else "")}]
    try:
        out = _json_chat(msg, _Lines, temperature=0.3, max_tokens=max(1000, 80 * len(texts)),
                         model=C.TRANSLATE_MODEL).lines
        if len(out) == len(texts):
            return [_SLOT_TAG.sub("", o).strip() or t for o, t in zip(out, texts)]
    except RuntimeError:
        pass
    if len(texts) == 1:
        return texts  # bất đắc dĩ: giữ nguyên câu gốc
    mid = len(texts) // 2  # lệch số dòng -> chia đôi rồi dịch lại, nửa sau nối mạch từ nửa đầu
    s1, s2 = (slots[:mid], slots[mid:]) if slots else (None, None)
    first = _translate_batch(texts[:mid], src, context, prev, texts[mid:mid + 2], s1)
    return first + _translate_batch(texts[mid:], src, context, first[-3:], nxt, s2)


GLOSSARY_PROMPT = """Dưới đây là lời thoại của một video bằng {src}. Hãy liệt kê các TÊN RIÊNG xuất hiện nhiều lần \
(tên người, biệt danh, địa danh, tên tổ chức, danh xưng đặc biệt) kèm cách viết bằng {target}.
{rule}
Mỗi tên một dòng, đúng dạng:
<tên gốc> | <cách viết bằng {target}>
Chỉ liệt kê tối đa 25 tên quan trọng nhất. Không giải thích, không đánh số.

LỜI THOẠI:
{text}"""


def build_glossary(segments, lang, known=None):
    """Bảng tên riêng cho cả video để mọi bản dịch, tóm tắt, bài viết đều gọi MỘT tên duy nhất cho mỗi nhân vật
    (tránh cùng một người lúc là 'Đông Dương' lúc là 'Đông Ương')."""
    lines = [s["text"] for s in segments]
    full = "\n".join(lines)
    k = max(1, -(-len(full) // 6000))  # lấy mẫu rải đều toàn video, khoảng 6000 ký tự
    try:
        out = _chat([{"role": "user", "content": GLOSSARY_PROMPT.format(
            src=lang_name(lang), target=C.TARGET_LANG, rule=name_rule(),
            text=fit("\n".join(lines[::k]), max(400, C.NUM_CTX - 1500)))}],
            temperature=0.2, max_tokens=700)
    except RuntimeError:
        return []
    items, seen = [], set()
    for line in out.splitlines():
        if "|" not in line:
            continue
        a, b = (re.sub(r"^\d+[.)]\s*", "", p.strip(" \t-*•\"“”`")) for p in line.split("|", 1))
        if not a or not b or a == b or len(a) > 30 or len(b) > 40 or a in seen or a in (known or ()):
            continue
        if a not in full:  # tên AI tự bịa, không có trong lời thoại
            continue
        if textfix.needs_latin() and textfix.has_cjk(b):
            continue
        seen.add(a)
        items.append((a, b))
    return items[:25]


FIX_PROMPT = """Câu sau viết bằng {target} nhưng còn sót chữ Hán/Hàn/Nhật. Hãy viết lại câu để KHÔNG còn chữ Hán/Hàn/Nhật nào:
- Tên người, địa danh bằng chữ Hán: {han}
- Tên Hàn/Nhật: viết bằng chữ Latinh theo cách phiên âm quen thuộc.
- Giữ nguyên nghĩa và phần còn lại của câu. Chỉ trả về đúng câu đã sửa, không giải thích.

Câu: {text}"""
_FIX_CACHE = {}


def strip_foreign(text, use_llm=True):
    """Đổi chữ Hán/Hàn/Nhật còn sót trong văn bản sang chữ Latinh. Văn bản không có thì giữ nguyên.
    Thứ tự: nhờ AI (ra phiên âm Hán-Việt) -> nếu vẫn sót thì dùng pinyin -> bỏ hẳn."""
    if not text or not textfix.has_cjk(text) or not textfix.needs_latin():
        return text
    key = (text, use_llm)
    if key in _FIX_CACHE:
        return _FIX_CACHE[key]
    out = textfix.romanize(text)  # phương án cuối
    if use_llm:
        try:
            if textfix.cjk_ratio(text) > 0.4:  # gần như cả câu chưa dịch -> dịch lại
                fixed = _translate_batch([text], "ngôn ngữ gốc")[0]
            else:
                han = ("phiên âm Hán-Việt (ví dụ 东阳 -> Đông Dương, 李明 -> Lý Minh)."
                       if C.TARGET_LANG_CODE.lower().startswith("vi") else "viết bằng pinyin.")
                fixed = _chat([{"role": "user", "content": FIX_PROMPT.format(
                    target=C.TARGET_LANG, han=han, text=text)}], temperature=0.1, max_tokens=300)
            fixed = " ".join(fixed.strip().strip('"“”').split())
            if fixed:
                out = fixed if not textfix.has_cjk(fixed) else textfix.romanize(fixed)
        except Exception:
            pass
    _FIX_CACHE[key] = out
    return out


def fix_fields(d, keys=("title", "hook", "caption", "summary")):
    """Sửa các trường văn bản trong dict, bỏ hashtag còn chữ nước ngoài."""
    for k in keys:
        if isinstance(d.get(k), str):
            d[k] = strip_foreign(d[k])
    if isinstance(d.get("chapters"), list):
        d["chapters"] = [strip_foreign(x) for x in d["chapters"]]
    if isinstance(d.get("hashtags"), list):
        d["hashtags"] = [t for t in d["hashtags"] if not textfix.has_cjk(t)]
    return d


def _slots(segments, part):
    """Số chữ tối đa cho mỗi câu để bản dịch đọc kịp nhịp người nói (khoảng 4,5 chữ mỗi giây)."""
    out = []
    for i in part:
        s = segments[i]
        nxt = segments[i + 1]["start"] if i + 1 < len(segments) else s["end"] + 1.0
        out.append(max(3, round((min(nxt, s["end"] + 1.0) - s["start"]) * 4.5)))
    return out


def translate_segments(segments, src_lang, only=None, context=None):
    """Dịch các segment (chỉ những index trong `only` nếu có). Trả về list text cùng độ dài.
    context(t0, t1) -> đoạn tóm tắt nội dung video quanh khoảng thời gian đó, giúp dịch đúng ngữ cảnh."""
    idx = sorted(only) if only is not None else list(range(len(segments)))
    result = [None] * len(segments)
    n = max(1, C.TRANSLATE_LINES_PER_CALL)
    for k in range(0, len(idx), n):
        part = idx[k:k + n]
        ctx = context(segments[part[0]]["start"], segments[part[-1]]["end"]) if context else ""
        prev = [result[j] for j in idx[max(0, k - 3):k] if result[j]]                       # 3 dòng vừa dịch
        nxt = [s["text"] for s in segments[part[-1] + 1:part[-1] + 3]]                      # 2 dòng sau (chỉ để hiểu)
        texts = [segments[i]["text"] for i in part]
        if is_nmt():
            trs = _nmt_batch(texts, src_lang)
        else:
            trs = _translate_batch(texts, src_lang, ctx, prev, nxt, _slots(segments, part))
        for i, t in zip(part, trs):
            result[i] = strip_foreign(t)  # bản dịch còn sót chữ Hán -> đổi sang phiên âm
        print(f"   🌐 đã dịch {min(k + n, len(idx))}/{len(idx)} câu")
    return result


def indices_in(segments, ranges):
    return {i for i, s in enumerate(segments)
            if any(s["end"] > a and s["start"] < b for a, b in ranges)}


# =============== 4. NHÌN frame ===============
VISION_PROMPT = """Đây là {n} khung hình trích từ một video, theo thứ tự thời gian tại: {stamps}.
Lời thoại quanh các thời điểm này để tham khảo (có thể trống hoặc là ngôn ngữ khác):
{ctx}

Mô tả ngắn gọn bằng {target} cho nhóm khung hình này: bối cảnh, người/vật chính, hành động,
chữ xuất hiện trên màn hình (ghi nguyên văn, nếu không phải {target} thì kèm bản dịch trong ngoặc),
không khí/cảm xúc. Chỉ mô tả những gì thấy được, không suy đoán. Tối đa 120 từ."""


def describe_frames(frames, transcript):
    """Trả về list (giây_bắt_đầu, ghi_chú)."""
    notes = []
    step = max(1, C.FRAMES_PER_CALL)
    for i in range(0, len(frames), step):
        batch = frames[i:i + step]
        t0, t1 = batch[0][0], batch[-1][0]
        ctx = lines_between(transcript, t0 - 30, t1 + 30, 800) or transcript[:800]
        stamps = ", ".join(hms(t) for t, _ in batch)
        try:
            text = _chat([{
                "role": "user",
                "content": VISION_PROMPT.format(n=len(batch), stamps=stamps,
                                                ctx=ctx or "(không có lời thoại)", target=C.TARGET_LANG),
                "images": [p for _, p in batch],
            }], temperature=0.2, retries=2, max_tokens=400)
        except RuntimeError:
            if len(batch) == 1:
                raise
            print("   ⚠️  Nhiều ảnh một lúc bị lỗi, chuyển sang xem từng ảnh...")
            text = " ".join(_chat([{
                "role": "user",
                "content": VISION_PROMPT.format(n=1, stamps=hms(t), ctx=ctx[:400] or "(không có)",
                                                target=C.TARGET_LANG),
                "images": [p]}], temperature=0.2, max_tokens=400) for t, p in batch)
        notes.append((t0, f"[{stamps}] {text}"))
        print(f"   👁  đã xem frame {i + len(batch)}/{len(frames)}")
    return notes


def _notes_between(notes, t0, t1):
    return "\n".join(f"[{int(t)}s] {n}" for t, n in notes if t0 <= t < t1)


# =============== 5. TÓM TẮT theo đoạn (video dài) ===============
CHUNK_PROMPT = """Đây là một đoạn của video dài, từ {start} đến {end}.

MÔ TẢ HÌNH ẢNH:
{visual}

LỜI THOẠI GỐC (ngôn ngữ: {lang}):
{speech}

Viết bằng {target}:
Dòng 1: tiêu đề ngắn cho đoạn này (dưới 10 từ).
Các dòng sau: tóm tắt 60-100 từ, nêu chủ đề chính, khoảnh khắc đáng chú ý kèm mốc thời gian,
tên riêng/con số quan trọng được nhắc tới. Không bịa thêm."""


def summarize_chunks(notes, transcript, duration, lang):
    size = C.CHUNK_MINUTES * 60
    chapters, n_chunks = [], int(duration // size) + 1
    for k in range(n_chunks):
        t0, t1 = k * size, min((k + 1) * size, duration)
        if t1 - t0 < 5:
            continue
        text = _chat([{"role": "user", "content": CHUNK_PROMPT.format(
            start=hms(t0), end=hms(t1),
            visual=fit(_notes_between(notes, t0, t1), 700) or "(không có)",
            speech=fit(lines_between(transcript, t0, t1), _speech_budget(2400)) or "(không có lời thoại)",
            lang=lang or "không rõ", target=C.TARGET_LANG)}], temperature=0.3, max_tokens=600)
        chapters.append({"start": t0, "end": t1, "text": text})
        print(f"   📚 tóm tắt đoạn {k + 1}/{n_chunks} ({hms(t0)}–{hms(t1)})")
    return chapters


def chapters_text(chapters):
    return "\n\n".join(f"[{hms(c['start'])}–{hms(c['end'])}]\n{c['text']}" for c in chapters)


# =============== 6. CHỌN HIGHLIGHT để cắt Reels ===============
class _Moment(BaseModel):
    start_second: float = Field(description="Giây bắt đầu, lấy từ mốc [Xs] trong dữ liệu")
    end_second: float = Field(description="Giây kết thúc")
    score: int = Field(description="Mức độ hấp dẫn 1-10")
    title: str = Field(description="Tiêu đề gắn lên video, gây tò mò, tối đa 10 từ")
    caption: str = Field(description="Caption 1-2 câu cho Reels, không hashtag")
    hashtags: list[str] = Field(description="3-6 hashtag")


class _Picks(BaseModel):
    moments: list[_Moment]


HIGHLIGHT_PROMPT = """Bạn là editor chuyên cắt video ngắn viral cho Facebook Reels.
Dưới đây là dữ liệu đoạn {start}–{end} của một video (mốc [Xs] là giây tính từ đầu video gốc).

MÔ TẢ HÌNH ẢNH:
{visual}

LỜI THOẠI (ngôn ngữ: {lang}):
{speech}

Chọn 0 đến 2 khoảnh khắc hay nhất để cắt thành Reels dài {cmin}-{cmax} giây:
- Tự đứng được: người xem hiểu mà không cần xem phần trước (có mở đầu và kết ý rõ).
- Ưu tiên: câu nói đắt, cao trào, hài hước, bất ngờ, thông tin hữu ích, cảm xúc mạnh.
- Bắt đầu đúng đầu câu, kết thúc đúng cuối câu, lấy theo mốc [Xs].
- Nếu đoạn này nhạt thì trả về danh sách rỗng.
title, caption, hashtags viết bằng {target}, theo giọng văn của Page:
{brand}"""


HIGHLIGHT_PLAIN = """

ĐỊNH DẠNG TRẢ LỜI (rất quan trọng): mỗi khoảnh khắc MỘT DÒNG, các phần cách nhau bằng dấu |
<giây bắt đầu> | <giây kết thúc> | <điểm 1-10> | <tiêu đề> | <caption> | <hashtag1 hashtag2 hashtag3>
Nếu không có khoảnh khắc nào hay thì chỉ viết đúng một chữ: KHONG
Không viết gì khác, không dùng dấu ngoặc kép."""


def _plain_moments(prompt):
    """Cách dự phòng khi AI viết JSON sai: nhờ AI viết text thường rồi tự đọc từng dòng."""
    out = []
    txt = _chat([{"role": "user", "content": prompt + HIGHLIGHT_PLAIN}], temperature=0.5, max_tokens=700)
    for line in txt.splitlines():
        parts = [p.strip().strip('"“”') for p in line.split("|")]
        if len(parts) < 6:
            continue
        try:
            a, b, score = float(parts[0]), float(parts[1]), int(float(parts[2]))
        except ValueError:
            continue
        tags = [t if t.startswith("#") else f"#{t}" for t in re.split(r"[\s,]+", parts[5]) if t]
        out.append({"start_second": a, "end_second": b, "score": score, "title": parts[3],
                    "caption": parts[4], "hashtags": tags[:6]})
    return out


def find_highlights(segments, notes, duration, lang):
    transcript = as_lines(segments)
    brand = brand_text(C.BRAND_FILE)[:900]
    size = C.HIGHLIGHT_WINDOW_MINUTES * 60
    windows = int(duration // size) + 1
    cands = []
    deadline = time.time() + C.HIGHLIGHT_BUDGET_MINUTES * 60
    for k in range(windows):
        if time.time() > deadline:  # không để bước phụ này giữ cả video lại hàng giờ
            print(f"   ⏱  Hết {C.HIGHLIGHT_BUDGET_MINUTES:.0f} phút dành cho dò highlight, dùng những gì đã tìm được")
            break
        t0, t1 = k * size, min((k + 1) * size, duration)
        if t1 - t0 < C.CLIP_MIN_SECONDS:
            continue
        t_start = time.time()
        speech = fit(lines_between(transcript, t0, t1), _speech_budget(3000))
        visual = fit(_notes_between(notes, t0, t1), 600)
        if not speech and not visual:
            continue
        prompt = HIGHLIGHT_PROMPT.format(
            start=hms(t0), end=hms(t1), visual=visual or "(không có)",
            speech=speech or "(không có lời thoại)", lang=lang or "không rõ",
            cmin=int(C.CLIP_MIN_SECONDS), cmax=int(C.CLIP_MAX_SECONDS),
            target=C.TARGET_LANG, brand=brand)
        try:
            picks = _json_chat([{"role": "user", "content": prompt}], _Picks, temperature=0.5, max_tokens=900)
            cands += [m.model_dump() for m in picks.moments]
        except RuntimeError:
            print(f"   ↩️  Cửa sổ {hms(t0)}: AI viết JSON lỗi, thử lại bằng định dạng text thường...")
            try:
                cands += _plain_moments(prompt)
            except RuntimeError as e:
                print(f"   ⚠️  bỏ qua cửa sổ {hms(t0)}: {e}")
        print(f"   ✂️  dò highlight {k + 1}/{windows} ({time.time() - t_start:.0f}s)")
    return _finalize(cands, segments, duration)


def _finalize(cands, segments, duration):
    """Khớp mốc vào ranh giới câu, ép độ dài, bỏ trùng, giữ top CLIPS_MAX."""
    starts = [s["start"] for s in segments]
    ends = [s["end"] for s in segments]
    good = []
    for m in cands:
        a, b = float(m["start_second"]), float(m["end_second"])
        if not (0 <= a < duration) or b <= a:
            continue
        if starts:  # khớp đầu câu gần nhất
            a = min(starts, key=lambda x: abs(x - a))
            later = [e for e in ends if e > a + C.CLIP_MIN_SECONDS - 0.5]
            if later:
                b = min(later, key=lambda x: abs(x - b))
        b = min(b, a + C.CLIP_MAX_SECONDS, duration)
        if b - a < C.CLIP_MIN_SECONDS:
            b = min(a + C.CLIP_MIN_SECONDS, duration)
        if b - a < min(C.CLIP_MIN_SECONDS, 10):
            continue
        m.update(start=round(a, 2), end=round(b, 2))
        good.append(m)
    good.sort(key=lambda m: -m["score"])
    chosen = []
    for m in good:
        if all(m["end"] + 30 <= c["start"] or m["start"] >= c["end"] + 30 for c in chosen):
            chosen.append(m)
        if len(chosen) >= C.CLIPS_MAX:
            break
    for m in chosen:  # tiêu đề/caption clip không được sót chữ Hán (sẽ hiện thành ô vuông trên video)
        fix_fields(m, ("title", "caption"))
    return sorted(chosen, key=lambda m: m["start"])


# =============== 7. VIẾT BÀI cho video chính ===============
class PostDraft(BaseModel):
    summary: str = Field(description="Tóm tắt nội dung video trong 2-3 câu")
    title: str = Field(description="Tiêu đề ngắn dưới 80 ký tự")
    hook: str = Field(description="Câu mở đầu gây tò mò, 1 câu")
    caption: str = Field(description="Phần thân caption, không chứa hashtag")
    hashtags: list[str] = Field(description="5-8 hashtag liên quan, có dấu #")
    chapters: list[str] = Field(
        description="Chỉ cho video dài: 4-10 mốc dạng 'h:mm:ss Tiêu đề ngắn' lấy từ phần tóm tắt theo đoạn. "
                    "Video ngắn thì để danh sách rỗng.")
    warnings: list[str] = Field(description="Rủi ro cần người duyệt kiểm tra; rỗng nếu không có")


WRITER_SYSTEM = """Bạn là biên tập viên mạng xã hội cho một Facebook Page.
Viết TOÀN BỘ nội dung (tiêu đề, caption, hashtag, chương) bằng {target}, kể cả khi video gốc là ngôn ngữ khác.
Luôn tuân thủ hồ sơ Page dưới đây. Chỉ dựa trên nội dung video được cung cấp, không bịa
tên quán, giá, địa chỉ hay sự kiện không có trong lời thoại hoặc hình ảnh.

HỒ SƠ PAGE:
{brand}"""

WRITER_USER = """Thông tin video: dài {duration}, định dạng {fmt}, ngôn ngữ gốc: {lang}.

{body}

Hãy viết bài đăng Facebook cho video này và trả về JSON đúng schema."""


def write_post(body, meta, fmt_name):
    brand = brand_text(C.BRAND_FILE)
    return fix_fields(_json_chat([
        {"role": "system", "content": WRITER_SYSTEM.format(brand=brand, target=C.TARGET_LANG)},
        {"role": "user", "content": WRITER_USER.format(
            duration=hms(meta["duration"]), fmt=fmt_name,
            lang=meta.get("language") or "không rõ", body=body)},
    ], PostDraft, temperature=0.6).model_dump())


def short_body(notes, transcript):
    return ("MÔ TẢ HÌNH ẢNH (theo thời gian):\n" + "\n".join(n for _, n in notes)
            + "\n\nLỜI THOẠI:\n" + (fit(transcript, _speech_budget(2800)) or "(video không có lời thoại)"))


def long_body(chapters):
    return "TÓM TẮT THEO TỪNG ĐOẠN:\n" + fit(chapters_text(chapters), _speech_budget(2000))


# =============== 8. CAPTION RIÊNG CHO TỪNG PAGE ===============
class PageCaption(BaseModel):
    title: str = Field(description="Tiêu đề ngắn dưới 80 ký tự")
    hook: str = Field(description="Câu mở đầu gây tò mò, 1 câu")
    caption: str = Field(description="Phần thân caption, không chứa hashtag")


REWRITE_USER = """Cùng một video sẽ được đăng ở nhiều Page. Đây là bài đăng đã viết cho Page khác:

TIÊU ĐỀ: {title}
CÂU MỞ ĐẦU: {hook}
CAPTION: {caption}

THÔNG TIN VIDEO:
{info}

Hãy viết phiên bản MỚI cho Page "{page_name}":
- Theo đúng giọng văn và đối tượng của Page này (trong hồ sơ Page).
- Khác hẳn câu chữ và góc tiếp cận, không lặp lại nguyên câu nào của bài trên.
- Giữ đúng sự thật trong video, không bịa thêm.
- Không viết hashtag."""


def rewrite_for_page(draft, page):
    brand = brand_text(page["brand"])
    info = draft.get("_summary") or draft.get("_from") or ""
    if draft.get("_chapter_summaries"):
        info += "\n" + draft["_chapter_summaries"][:2500]
    base = draft["pages"].get(C.PAGES[0]["key"]) or draft
    out = _json_chat([
        {"role": "system", "content": WRITER_SYSTEM.format(brand=brand, target=C.TARGET_LANG)},
        {"role": "user", "content": REWRITE_USER.format(
            title=base.get("title", ""), hook=base.get("hook", ""), caption=base.get("caption", ""),
            info=info or "(xem caption ở trên)", page_name=page["name"])},
    ], PageCaption, temperature=0.8)
    return fix_fields(out.model_dump(), ("title", "hook", "caption"))


_LINK_RE = re.compile(r"^\s*[-*•]?\s*link\s*[:：]\s*(.+?)\s*$", re.I)
_URL_RE = re.compile(r"https?://\S+")


def read_brand(path):
    """Đọc file brand.md. Trả về (nội dung cho AI đọc, danh sách link).
    Các dòng 'LINK: nhãn | https://...' được tách ra: AI không đọc, chương trình tự gắn vào caption."""
    path = Path(path) if path else None
    if not path or not path.exists():
        return "", []
    text, links = [], []
    for line in path.read_text(encoding="utf-8").splitlines():
        m = _LINK_RE.match(line)
        if m:
            u = _URL_RE.search(m.group(1))
            if u:
                label = m.group(1)[:u.start()].strip().rstrip("|").strip()
                links.append(f"{label} {u.group(0)}".strip())
            continue
        text.append(line)
    return "\n".join(text), links


def brand_text(path):
    return read_brand(path)[0]


def page_brand_path(page_key=None):
    page = next((p for p in C.PAGES if p["key"] == page_key), None) or C.PAGES[0]
    return page["brand"]


def link_lines(draft, page_key=None):
    """Tất cả link gắn vào bài: link Shopee (riêng video > riêng Page > .env) rồi tới các dòng LINK trong brand.md."""
    if draft.get("no_links") and not C.STICK_LINK:  # bản nháp cũ đã đánh dấu no_links vẫn được gắn link khi đã bật STICK_LINK
        return []
    out = []
    shop = link_line(draft, page_key)
    if shop:
        out.append(shop)
    out += read_brand(page_brand_path(page_key))[1]
    return out


def link_line(draft, page_key=None):
    """Dòng link sản phẩm. Ưu tiên: link riêng của video > link riêng của Page > link chung trong .env.
    Đặt link_url = "" trong bản nháp để tắt link cho video đó."""
    if "link_url" in draft:
        url = draft.get("link_url") or ""
        label = draft.get("link_label") or C.LINK_LABEL
    else:
        page = next((p for p in C.PAGES if p["key"] == page_key), None) or {}
        url = page.get("link_url") or C.LINK_URL
        label = page.get("link_label") or C.LINK_LABEL
    url = url.strip()
    return f"{label} {url}".strip() if url else ""


_STRIP_URL = re.compile(r"https?://\S+")
_STRIP_TAG = re.compile(r"(?<!\w)#(?=\w*[^\W\d_])\w+")


def _plain(text):
    """Bỏ link và hashtag mà AI lỡ chép vào lời văn (chương trình tự gắn link/hashtag, tránh bị lặp 2 lần)."""
    text = _STRIP_URL.sub("", text or "")
    text = _STRIP_TAG.sub("", text)
    text = textfix.safe(text)
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    return text.strip()


_TAG_RE = re.compile(r"#\w+", re.U)


def brand_hashtags(page_key=None):
    """Hashtag cố định ghi trong brand.md của Page (dòng có chữ 'Hashtag'). Bài người que không nhờ AI đọc brand nên phải gắn riêng."""
    path = page_brand_path(page_key)
    if not path or not Path(path).exists():
        return []
    out = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if "hashtag" in line.lower():
            out += _TAG_RE.findall(line)
    return list(dict.fromkeys(out))


def merged_hashtags(draft, page_key=None):
    """Hashtag của bài + hashtag cố định của Page + hashtag phổ biến (VIRAL_TAGS), không trùng, tối đa MAX_HASHTAGS."""
    seen, out = set(), []
    for t in list(draft.get("hashtags", [])) + brand_hashtags(page_key) + list(C.VIRAL_TAGS):
        t = t if t.startswith("#") else f"#{t}"
        if t.lower() not in seen:
            seen.add(t.lower())
            out.append(t)
    return out[:max(1, C.MAX_HASHTAGS)]


def compose_caption(draft, page_key=None):
    """Ghép caption hoàn chỉnh. Caption riêng theo Page, hashtag và mục lục dùng chung."""
    own = (draft.get("pages") or {}).get(page_key) or draft
    tags = " ".join(merged_hashtags(draft, page_key))
    chapters = "\n".join(draft.get("chapters") or []) if C.CAPTION_CHAPTERS else ""
    links = link_lines(draft, page_key)
    link = "\n".join(links) if C.LINK_MODE in ("caption", "both") else ""
    if C.LINK_MODE in ("comment", "both") and links:
        cta_comment = "👇 Link ở bình luận đầu tiên"
    else:
        cta_comment = ""
    parts = [_plain(own.get("hook", "")), _plain(own.get("caption", "")),
             f"📌 Nội dung:\n{chapters}" if chapters else "",
             draft.get("cta", "").strip(), cta_comment, link, tags]
    return "\n\n".join(p for p in parts if p)
