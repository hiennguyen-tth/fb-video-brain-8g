"""Đọc cấu hình từ file .env và pages.json."""
import json
import os
import re
from pathlib import Path
from dotenv import dotenv_values, load_dotenv

ROOT = Path(__file__).resolve().parent
ENV_FILE = ROOT / ".env"
# .env LUÔN THẮNG. Trước đây biến đã export sẵn trong terminal (vd "export TTS_VOICE=...") đè lên .env, nên sửa .env
# xong mà chương trình vẫn dùng giá trị cũ. Giờ giá trị trong .env được ưu tiên và có báo khi có biến bị đè.
_stale = []
if ENV_FILE.exists():
    for _k, _v in dotenv_values(ENV_FILE).items():
        if _v and _k in os.environ and os.environ[_k] != _v:
            _stale.append(_k)
    load_dotenv(ENV_FILE, override=True)
if _stale:
    print("ℹ️  Terminal đang đặt sẵn " + ", ".join(_stale[:6]) + (" ..." if len(_stale) > 6 else "")
          + " với giá trị khác .env. Chương trình dùng giá trị trong .env.")


def _get(key, default=""):
    return os.getenv(key, default).strip()


def _bool(key, default):
    v = _get(key, default) or default  # dòng để trống = chưa đặt, dùng mặc định
    return v.lower() in ("1", "true", "yes", "on")


def _num(key, default, cast):
    """Đọc số từ .env. Để trống hoặc ghi sai (không phải số) thì dùng giá trị mặc định thay vì làm chương trình chết."""
    v = _get(key)
    if v == "":
        return cast(default)
    try:
        return cast(v)
    except ValueError:
        print(f"⚠️  .env: {key}={v!r} không phải số, dùng mặc định {default}")
        return cast(default)


def _int(key, default):
    return _num(key, default, int)


def _float(key, default):
    return _num(key, default, float)


# ----- ffmpeg -----
# Homebrew tách ffmpeg làm 2 bản: "ffmpeg" (rút gọn, thiếu libass) và "ffmpeg-full" (đầy đủ,
# không tự vào PATH). Ưu tiên: FFMPEG_BIN trong .env -> ffmpeg-full -> ffmpeg trong PATH.
def _find_bin(name, env_key):
    explicit = _get(env_key)
    if explicit:
        return explicit
    for d in ("/opt/homebrew/opt/ffmpeg-full/bin", "/usr/local/opt/ffmpeg-full/bin"):
        p = Path(d) / name
        if p.exists():
            return str(p)
    return name


FFMPEG = _find_bin("ffmpeg", "FFMPEG_BIN")
FFPROBE = _find_bin("ffprobe", "FFPROBE_BIN")

# ----- Model -----
OLLAMA_HOST = _get("OLLAMA_HOST", "http://127.0.0.1:11434")
MODEL = _get("MODEL", "qwen3.5:9b")
NUM_CTX = _int("NUM_CTX", "8192")
KEEP_ALIVE = _get("KEEP_ALIVE", "10m")

WHISPER_MODEL = _get("WHISPER_MODEL", "mlx-community/whisper-large-v3-turbo")
WHISPER_LANG = _get("WHISPER_LANG", "") or None

# ----- Giới hạn khi gọi AI (tránh treo cả đêm) -----
# Hashtag phổ biến gắn thêm vào mọi bài (ngăn cách bằng dấu phẩy). Hãy cập nhật theo thứ đang hot: vào Reels, gõ chủ đề vào ô tìm kiếm rồi xem hashtag nào đang có nhiều video.
VIRAL_TAGS = [t.strip() for t in (_get("VIRAL_TAGS") or "#xuhuong,#reels,#hoathinh,#haihuoc,#giaitri,#viral").split(",") if t.strip()]
MAX_HASHTAGS = _int("MAX_HASHTAGS", "10")  # tổng số hashtag tối đa mỗi bài (hashtag của tập + của Page đi trước, hashtag phổ biến lấp chỗ còn lại)
STRUCTURED_OUTPUT = _bool("STRUCTURED_OUTPUT", "true")     # false = không ép schema JSON của Ollama (dùng khi Ollama bị treo), chuyển sang JSON bằng prompt
LLM_TIMEOUT = _float("LLM_TIMEOUT", "300")            # giây chờ tối đa cho 1 câu trả lời; quá thì thử lại
LLM_MAX_TOKENS = _int("LLM_MAX_TOKENS", "1500")       # độ dài tối đa 1 câu trả lời; model không được viết lan man vô tận
HIGHLIGHT_BUDGET_MINUTES = _float("HIGHLIGHT_BUDGET_MINUTES", "15")  # tổng thời gian tối đa cho bước dò highlight

# ----- Ngôn ngữ đích -----
TARGET_LANG = _get("TARGET_LANG", "tiếng Việt")
TARGET_LANG_CODE = _get("TARGET_LANG_CODE", "vi")
TRANSLATE_LINES_PER_CALL = _int("TRANSLATE_LINES_PER_CALL", "30")

# ----- Frame -----
SCENE_THRESHOLD = _float("SCENE_THRESHOLD", "0.3")
MIN_FRAMES = _int("MIN_FRAMES", "6")
MAX_FRAMES = _int("MAX_FRAMES", "14")
FRAMES_PER_CALL = _int("FRAMES_PER_CALL", "4")

# ----- Video dài -----
LONG_VIDEO_MINUTES = _float("LONG_VIDEO_MINUTES", "20")
LONG_FRAMES_PER_MINUTE = _float("LONG_FRAMES_PER_MINUTE", "0.5")
LONG_MAX_FRAMES = _int("LONG_MAX_FRAMES", "120")
CHUNK_MINUTES = _float("CHUNK_MINUTES", "10")
CHUNK_SPEECH_CHARS = _int("CHUNK_SPEECH_CHARS", "5000")

# ----- Logo / watermark chống reup -----
LOGO_PATH = _get("LOGO_PATH", "logo.png")
LOGO_POSITION = _get("LOGO_POSITION", "top-right")
LOGO_WIDTH_RATIO = _float("LOGO_WIDTH_RATIO", "0.14")
LOGO_OPACITY = _float("LOGO_OPACITY", "0.9")
WATERMARK_TEXT = _get("WATERMARK_TEXT", "")
WATERMARK_EVERY = _int("WATERMARK_EVERY", "15")
WATERMARK_OPACITY = _float("WATERMARK_OPACITY", "0.35")

# ----- Phụ đề -----
SUB_FONT = _get("SUB_FONT", "Arial")
SUBS_MAIN = _get("SUBS_MAIN", "auto").lower()   # auto | on | off
SUBS_CLIPS = _bool("SUBS_CLIPS", "true")

# ----- Clip highlight -----
CLIPS_ENABLED = _bool("CLIPS_ENABLED", "true")
CLIPS_MIN_VIDEO_MINUTES = _float("CLIPS_MIN_VIDEO_MINUTES", "5")
CLIPS_MAX = _int("CLIPS_MAX", "5")
CLIP_MIN_SECONDS = _float("CLIP_MIN_SECONDS", "20")
CLIP_MAX_SECONDS = _float("CLIP_MAX_SECONDS", "60")
CLIP_LAYOUT = _get("CLIP_LAYOUT", "blur").lower()  # blur | crop
CLIP_CTA = _get("CLIP_CTA", "👉 Xem full video trên Page nhé!")
CLIP_SPACING_HOURS = _float("CLIP_SPACING_HOURS", "4")
HIGHLIGHT_WINDOW_MINUTES = _float("HIGHLIGHT_WINDOW_MINUTES", "10")

# ----- Lồng tiếng Việt cho video tiếng nước ngoài -----
DUB_ENABLED = _bool("DUB_ENABLED", "true")
DUB_ORIGINAL_VOLUME = _float("DUB_ORIGINAL_VOLUME", "0.15")  # 0 = tắt hẳn tiếng gốc
DUB_VOICE_VOLUME = _float("DUB_VOICE_VOLUME", "1.6")
DUB_MAX_SPEEDUP = _float("DUB_MAX_SPEEDUP", "1.5")

# ----- Video tóm tắt có giọng đọc -----
RECAP_ENABLED = _bool("RECAP_ENABLED", "true")
RECAP_MIN_VIDEO_MINUTES = _float("RECAP_MIN_VIDEO_MINUTES", "5")
RECAP_SCENES_PER_CHUNK = _int("RECAP_SCENES_PER_CHUNK", "2")
RECAP_SHORT_WINDOW_SECONDS = _float("RECAP_SHORT_WINDOW_SECONDS", "120")
RECAP_WORDS_MIN = _int("RECAP_WORDS_MIN", "25")
RECAP_WORDS_MAX = _int("RECAP_WORDS_MAX", "45")
RECAP_BG_VOLUME = _float("RECAP_BG_VOLUME", "0.12")
RECAP_GAP_SECONDS = _float("RECAP_GAP_SECONDS", "0.4")
RECAP_SUBS = _bool("RECAP_SUBS", "true")
# Dòng để trống trong .env (vd "TTS_VOICE=") được coi như chưa đặt, dùng giá trị mặc định
# Giọng đọc: VieNeu-TTS chạy local (pip install vieneu). TTS_ENGINE=say để dùng giọng có sẵn của macOS.
TTS_ENGINE = {"piper": "vieneu"}.get((_get("TTS_ENGINE") or "vieneu").lower(), (_get("TTS_ENGINE") or "vieneu").lower())  # vieneu | say
_voice = _get("TTS_VOICE")
TTS_VOICE = "" if _voice.startswith(("vi_VN", "vi-VN")) else _voice   # tên giọng Piper cũ trong .env thì bỏ qua; để trống = giọng mặc định
TTS_MODE = _get("TTS_MODE")   # để trống = v3turbo (48 kHz, CPU). Máy yếu thử TTS_MODE=v3nano
TTS_SPEED = _float("TTS_SPEED", "1.0")  # <1 đọc nhanh hơn, >1 chậm hơn
TTS_SAY_VOICE = _get("TTS_SAY_VOICE") or "Linh"

# ----- Render -----
RENDER_MAIN = _get("RENDER_MAIN", "auto").lower()  # auto | off
VIDEO_ENCODER = _get("VIDEO_ENCODER", "h264_videotoolbox")
VIDEO_BITRATE = _get("VIDEO_BITRATE", "6M")
CLIP_BITRATE = _get("CLIP_BITRATE", "8M")

# ----- Facebook -----
FB_PAGE_ID = _get("FB_PAGE_ID")
FB_PAGE_TOKEN = _get("FB_PAGE_TOKEN")
FB_GRAPH_VERSION = _get("FB_GRAPH_VERSION", "v23.0")
FB_APP_ID = _get("FB_APP_ID")
FB_APP_SECRET = _get("FB_APP_SECRET")
FB_MAX_SECONDS = 240 * 60          # giới hạn Facebook: 4 giờ
FB_MAX_BYTES = 10 * 1024 ** 3      # và 10GB
FB_CHUNK_RETRIES = _int("FB_CHUNK_RETRIES", "8")
FB_VERIFY_SECONDS = _int("FB_VERIFY_SECONDS", "90")  # sau khi upload, chờ tối đa bấy nhiêu giây để hỏi Facebook xem video đã lên chưa

# ----- Hành vi -----
AUTO_PUBLISH = _bool("AUTO_PUBLISH", "false")
# Chế độ "đăng xong đâu dọn đó rồi làm tiếp": đăng xong video nào thì xoá file render/tạm của video đó
PARALLEL_PAGES = _bool("PARALLEL_PAGES", "true")   # upload lên nhiều Page cùng lúc (nhanh hơn nếu mạng không nghẽn)
AUTO_CLEAN = _bool("AUTO_CLEAN", "true")             # đăng xong thì xoá file render/tạm của bài đó
CLEAN_ORIGINALS = _bool("CLEAN_ORIGINALS", "true")   # xoá luôn video gốc sau khi đăng xong (không lấy lại được!)
POST_TOGETHER = _bool("POST_TOGETHER", "true")        # video chính + clip + tóm tắt của cùng 1 video lên CÙNG GIỜ
UPLOAD_MB_PER_SEC = _float("UPLOAD_MB_PER_SEC", "1.0")  # tốc độ upload giả định lần đầu, sau đó tự đo
SCHEDULE_MAX_DAYS = _float("SCHEDULE_MAX_DAYS", "28")   # Facebook: Reels hẹn tối đa 29 ngày
AUTO_RETRY_MINUTES = _float("AUTO_RETRY_MINUTES", "30")
POST_SLOTS = [s.strip() for s in _get("POST_SLOTS", "").split(",") if s.strip()]
REELS_MAX_SECONDS = _float("REELS_MAX_SECONDS", "90")
POLL_SECONDS = _int("POLL_SECONDS", "20")

# ----- Chế độ máy ít RAM (8GB) -----
def _ram_gb():
    try:
        return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 1024 ** 3
    except (ValueError, OSError, AttributeError):
        return 16.0


RAM_GB = _ram_gb()
WHISPER_CHUNK_MINUTES = _float("WHISPER_CHUNK_MINUTES", "20")
_low = _get("LOW_MEMORY", "auto").lower()
LOW_MEMORY = _low in ("1", "true", "yes", "on") or (_low == "auto" and RAM_GB <= 10)

if LOW_MEMORY:
    if ":9b" in MODEL or ":27b" in MODEL:
        print(f"ℹ️  Máy có {RAM_GB:.0f}GB RAM: tự đổi {MODEL} -> qwen3.5:4b "
              f"(đặt MODEL=qwen3.5:4b trong .env để tắt thông báo này)")
        MODEL = "qwen3.5:4b"
    NUM_CTX = min(NUM_CTX, 4096)
    FRAMES_PER_CALL = min(FRAMES_PER_CALL, 2)
    MAX_FRAMES = min(MAX_FRAMES, 10)
    LONG_MAX_FRAMES = min(LONG_MAX_FRAMES, 80)
    CHUNK_SPEECH_CHARS = min(CHUNK_SPEECH_CHARS, 3000)
    TRANSLATE_LINES_PER_CALL = min(TRANSLATE_LINES_PER_CALL, 20)
    WHISPER_CHUNK_MINUTES = min(WHISPER_CHUNK_MINUTES, 10)
    KEEP_ALIVE = "2m"

# Model dùng riêng cho bước DỊCH (mặc định = MODEL). Gợi ý máy 8GB: translategemma (model dịch chuyên dụng của Google, 3,3GB)
TRANSLATE_MODEL = _get("TRANSLATE_MODEL") or MODEL
# File tên riêng do bạn tự ghi (chắc chắn đúng, ưu tiên hơn AI): mỗi dòng "tên gốc = tên Việt | cách đọc ; tên nghe nhầm"
NAMES_FILE = ROOT / "names.txt"

# ----- Video người que (nhảy dance, kể chuyện) -----
STICK_LINK = _bool("STICK_LINK", "true")        # gắn link (LINK_URL, dòng LINK trong brand.md) và bình luận link vào bài người que như mọi video; đặt false để tắt
STICK_HASHTAGS = _get("STICK_HASHTAGS") or "#quetieu,#hoathinhvui"   # hashtag cố định của kênh, thêm tối đa 2 hashtag theo chủ đề
STICK_SERIES = _get("STICK_SERIES") or "Que Tếu"   # tên series/kênh, hiện nhỏ ở góc video và cuối caption
# ---------- Nền tranh AI & nét vẽ ----------
STICK_BG_DIR = _get("STICK_BG_DIR") or "backgrounds"   # thư mục ảnh nền (tạo bằng: python main.py aibg)
AIBG_ENGINE = (_get("AIBG_ENGINE") or "auto").lower()  # auto | ollama | diffusers
AIBG_OLLAMA_MODEL = _get("AIBG_OLLAMA_MODEL") or "x/flux2-klein:4b"   # mô hình vẽ ảnh của Ollama (chỉ có trên macOS)
AIBG_MODEL = _get("AIBG_MODEL") or "Lykon/dreamshaper-8"
AIBG_VARIANTS = _int("AIBG_VARIANTS", "2")          # mỗi loại cảnh vẽ mấy tấm (để các tập không giống hệt nhau)
AIBG_STEPS = _int("AIBG_STEPS", "22")
STICK_OUTLINE = _bool("STICK_OUTLINE", "true")       # viền đậm quanh nhân vật cho nổi trên nền tranh

# ---------- YouTube ----------
YT_ENABLED = _bool("YT_ENABLED", "false")            # đăng thêm lên YouTube (Shorts)
YT_CLIENT_SECRET = _get("YT_CLIENT_SECRET") or "client_secret.json"   # file OAuth client tải từ Google Cloud
YT_TOKEN = _get("YT_TOKEN") or "youtube_token.json"  # quyền đăng, tạo ra bởi lệnh ytlogin
_mfk = (_get("YT_MADE_FOR_KIDS") or "").strip().lower()
YT_MADE_FOR_KIDS = None if _mfk == "" else _mfk in ("1", "true", "yes", "on", "co", "có")   # bạn phải tự khai báo
YT_CATEGORY = _get("YT_CATEGORY") or "23"           # 23 = Hài kịch, 1 = Phim và hoạt hình, 24 = Giải trí
YT_NOTIFY = _bool("YT_NOTIFY", "true")               # báo cho người đăng ký kênh khi có video mới
YT_ONLY_STICK = _bool("YT_ONLY_STICK", "true")       # chỉ đăng video hoạt hình tự làm (video lấy từ nguồn khác dễ dính bản quyền)
STICK_SOURCE = (_get("STICK_SOURCE") or "series").lower()   # series = bộ truyện dài tập theo thứ tự | library = truyện lẻ viết sẵn | ai = AI tự viết | mix = xen kẽ library/ai
STICK_FPS = _int("STICK_FPS", "30")
STICK_FONT = _get("STICK_FONT")        # đường dẫn phông .ttf có tiếng Việt (bóng thoại); để trống = tự tìm
MUSIC_DIR = _get("MUSIC_DIR")          # thư mục nhạc CỦA BẠN (có giấy phép); trống = dùng thư mục music/

# ----- Thư mục -----
INBOX = ROOT / "inbox"
DONE = ROOT / "done"
# Có ổ cứng ngoài? Đặt RENDERS_DIR / WORK_DIR trỏ sang đó (vd /Volumes/SSD/renders) để đỡ tốn ổ trong.
WORK = Path(_get("WORK_DIR")).expanduser() if _get("WORK_DIR") else ROOT / "work"
DRAFTS = ROOT / "drafts"
RENDERS = Path(_get("RENDERS_DIR")).expanduser() if _get("RENDERS_DIR") else ROOT / "renders"
STICK_DIR = Path(_get("STICK_DIR")).expanduser() if _get("STICK_DIR") else ROOT / "stick"
DB_PATH = ROOT / "jobs.db"
BRAND_FILE = ROOT / "brand.md"
VIDEO_EXT = {".mp4", ".mov", ".m4v", ".mkv", ".webm"}


def logo_file():
    if not LOGO_PATH:
        return None
    p = Path(LOGO_PATH)
    p = p if p.is_absolute() else ROOT / p
    return p if p.exists() else None


# ----- Nguồn chữ để dịch/lồng tiếng -----
# auto = nếu video có phụ đề có sẵn (file .srt cùng tên cạnh video, hoặc phụ đề nhúng) thì dùng nó cho chính xác
# whisper = luôn để AI nghe và bóc lời thoại
SUBS_SOURCE = _get("SUBS_SOURCE", "auto").lower()

# ----- Caption -----
# true = thêm mục lục mốc thời gian (📌 Nội dung) vào caption video dài. Mặc định tắt cho gọn.
CAPTION_CHAPTERS = _bool("CAPTION_CHAPTERS", "false")

# ----- Link sản phẩm (Shopee...) -----
LINK_URL = _get("LINK_URL")
LINK_LABEL = _get("LINK_LABEL", "🛒 Mua sản phẩm trong video:")
LINK_MODE = _get("LINK_MODE", "caption").lower()   # caption | comment | both

# ----- Danh sách Page -----
# Nhiều Page: tạo file pages.json (xem pages.example.json), token đặt trong .env dạng FB_TOKEN_<KEY>.
# Một Page: không cần pages.json, dùng FB_PAGE_ID / FB_PAGE_TOKEN như cũ.
PAGES_FILE = ROOT / "pages.json"


def _load_pages():
    if PAGES_FILE.exists():
        pages = []
        for p in json.loads(PAGES_FILE.read_text(encoding="utf-8")):
            key = re.sub(r"[^a-z0-9_]", "_", str(p["key"]).lower())
            brand = Path(p.get("brand") or "brand.md")
            pages.append({
                "key": key,
                "name": p.get("name", key),
                "page_id": str(p["page_id"]),
                "token": _get(f"FB_TOKEN_{key.upper()}") or p.get("token", ""),
                "brand": brand if brand.is_absolute() else ROOT / brand,
                "link_url": str(p.get("link_url", "")).strip(),
                "link_label": str(p.get("link_label", "")).strip(),
            })
        if not pages:
            raise SystemExit("pages.json rỗng")
        return pages
    return [{"key": "main", "name": "Page", "page_id": FB_PAGE_ID,
             "token": FB_PAGE_TOKEN, "brand": ROOT / "brand.md", "link_url": "", "link_label": ""}]


PAGES = _load_pages()
BRAND_FILE = PAGES[0]["brand"]  # Page đầu tiên là Page chính, dùng khi phân tích video


def page_by_key(key):
    for p in PAGES:
        if p["key"] == key:
            return p
    raise SystemExit(f"Không có Page '{key}'. Các Page: {', '.join(p['key'] for p in PAGES)}")


for d in (INBOX, DONE, WORK, DRAFTS, RENDERS):
    d.mkdir(exist_ok=True)
