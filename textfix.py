"""Xử lý chữ Hán/Hàn/Nhật còn sót trong văn bản tiếng Việt.
Nếu để sót: font không có chữ đó nên hiện thành ô vuông, giọng đọc tiếng Việt cũng đọc sai."""
import re
import unicodedata

import config as C

_CJK_CLASS = r"\u1100-\u11ff\u3040-\u30ff\u3130-\u318f\u3400-\u4dbf\u4e00-\u9fff\uac00-\ud7af\uf900-\ufaff"
_CJK = re.compile(f"[{_CJK_CLASS}]")
_CJK_RUN = re.compile(f"[{_CJK_CLASS}]+")


def has_cjk(text):
    return bool(text and _CJK.search(text))


def needs_latin():
    """Chỉ cần xử lý khi ngôn ngữ đích viết bằng chữ Latinh (không phải tiếng Trung/Nhật/Hàn)."""
    return C.TARGET_LANG_CODE.lower().split("-")[0] not in ("zh", "ja", "ko")


def cjk_ratio(text):
    """Tỉ lệ chữ cái là chữ Hán/Hàn/Nhật. Cao nghĩa là cả câu chưa được dịch."""
    letters = [c for c in text if c.isalpha()]
    return sum(1 for c in letters if _CJK.match(c)) / len(letters) if letters else 0.0


def romanize(text):
    """Dự phòng không cần AI: chữ Hán -> pinyin không dấu (vd 东阳 -> Dong Yang). Chữ Hàn/Nhật thì bỏ."""
    text = unicodedata.normalize("NFKC", text)  # đổi dấu câu toàn chiều rộng (， ？) về dạng thường
    try:
        from pypinyin import lazy_pinyin, Style
    except ImportError:
        lazy_pinyin = None

    def repl(m):
        han = "".join(ch for ch in m.group(0) if "\u3400" <= ch <= "\u9fff" or "\uf900" <= ch <= "\ufaff")
        if lazy_pinyin and han:
            return " " + " ".join(s.capitalize() for s in lazy_pinyin(han, style=Style.NORMAL)) + " "
        return " "

    out = _CJK_RUN.sub(repl, text)
    out = re.sub(r"\s+([,.!?;:])", r"\1", out)
    return re.sub(r"\s{2,}", " ", out).strip()


def safe(text):
    """Dùng ở bước cuối (vẽ chữ lên video, đọc giọng): đảm bảo không còn chữ Hán/Hàn/Nhật."""
    if needs_latin() and has_cjk(text):
        return romanize(text)
    return text
