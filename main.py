"""fb-video-brain: AI local phân tích video, dịch phụ đề, gắn logo, cắt Reels và đăng Facebook Page.

  python main.py run                          # chạy nền, theo dõi thư mục inbox/
  python main.py analyze video.mp4            # xử lý 1 file ngay
  python main.py list                         # xem các job (video chính + clip)
  python main.py show 3                       # xem bản nháp job 3
  python main.py approve 3                    # đăng ngay job 3
  python main.py approve 3 --at next          # hẹn khung giờ kế tiếp trong POST_SLOTS
  python main.py approve 3 --at "2026-11-20 19:30"
  python main.py approve 3 --at next --with-clips   # đăng video chính + rải các clip vào các khung sau
  python main.py reject 3
  python main.py retry 3                      # chạy tiếp job lỗi từ bước bị dừng
  python main.py retry 3 --fresh              # làm lại job từ đầu
  python main.py retry 3 --recap              # chỉ làm lại video tóm tắt
  python main.py status 3                     # trạng thái video trên Facebook
  python main.py reset 3                      # gỡ job bị kẹt do dừng giữa chừng
  python main.py approve 3 --page panda       # chỉ đăng lên 1 Page
  python main.py recaption 3                  # viết lại caption cho các Page phụ
  python main.py pages                        # xem danh sách Page đang cấu hình
  python main.py report                       # video chính và các clip đã lên Page nào, lỗi gì
  python main.py stickauto                    # MỘT LỆNH: dựng tập kế tiếp của bộ truyện Que Tếu, đăng luôn
  python main.py stickauto --kind mix --count 21   # làm sẵn 1 tuần: 14 tập truyện + 7 đại chiến, hẹn giờ 3 bài/ngày
  python main.py series                       # xem tiến độ bộ truyện (--next N để làm lại từ tập N)
  python main.py aibg                         # AI vẽ nền tranh cho phim (chạy một lần, khoảng 20 đến 30 phút)
  python main.py ytlogin                      # đăng nhập kênh YouTube (một lần), sau đó video tự đăng lên cả YouTube
  python main.py ytupload 12 --at next        # đăng riêng lên YouTube một video đã có
  python main.py ytlong --count 8             # ghép 8 tập thành 1 video ngang dài ~5 phút, đăng YouTube (không phải Shorts)
  python main.py ytupload --pending           # đăng bù các video còn thiếu YouTube (vd hôm trước chạm giới hạn)
  python main.py stickauto --source ai        # để AI tự nghĩ chủ đề và viết truyện (kém ổn định hơn)
  python main.py stickauto --count 3          # làm 3 video, xếp vào các khung giờ đăng
  python main.py stickauto --every 8          # cứ 8 giờ tự làm và đăng 1 video
  python main.py stickauto --no-post          # chỉ tạo bản nháp để bạn duyệt
  python main.py stickbattle                  # ĐẠI CHIẾN VŨ ĐẠO: hai nhân vật thi nhảy, người xem bình chọn 1 hay 2
  python main.py stickdance                   # dựng video người que nhảy dance + nhạc gốc
  python main.py stickstory "chủ đề"          # AI viết truyện, người que diễn, giọng kể + nhạc nền
  python main.py stickstory --script a.txt    # kể chuyện theo kịch bản tự viết
  python main.py music --seconds 60           # chỉ tạo bản nhạc dance gốc
  python main.py musiclist                    # xem nhạc của bạn trong music/ (không lời) và music/loi/ (có lời)
  python main.py voicecheck                   # xem CHÍNH XÁC giọng nào đang được dùng và vì sao
  python main.py voicetest                    # nghe thử các giọng đọc để chọn giọng ưng ý
  python main.py voicetest --speakers         # nghe thử từng người nói (nam/nữ) của giọng nhiều người
  python main.py disk                         # xem ổ đĩa còn bao nhiêu, thứ gì chiếm chỗ
  python main.py clean                        # xoá file render của video đã đăng xong
  python main.py clean --deep                 # dọn thêm mọi thứ còn sót (video dựng dở, file nghe thử...)
  python main.py link 3 "https://s.shopee.vn/xxx"   # gắn link Shopee cho video 3 và các clip con
  python main.py link 3 off                   # tắt link cho video 3
  python main.py comment 3                    # bình luận link vào video đã đăng
"""
import argparse
import gc
import re
import subprocess
import threading
import json
import os
import shutil
import sys
import time
import traceback
from datetime import datetime, timedelta
from pathlib import Path

import config as C
import store
import media
import ai
import subs
import render
import facebook as fb
import recap
import dub
import subsrc

try:  # bộ lọc thông báo vô hại của macOS; thiếu file này cũng không sao
    import quiet
except ImportError:
    quiet = None


class PublishError(Exception):
    pass


# ---------- Tiện ích ----------
def draft_path(job_id):
    return C.DRAFTS / f"{job_id:04d}.json"


def load_draft(job_id):
    return json.loads(draft_path(job_id).read_text(encoding="utf-8"))


def save_draft(job_id, data):
    draft_path(job_id).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def next_slot(after=None, min_lead_minutes=15):
    earliest = datetime.now() + timedelta(minutes=min_lead_minutes)
    if after and after + timedelta(minutes=1) > earliest:
        earliest = after + timedelta(minutes=1)
    if not C.POST_SLOTS:
        return earliest if not after else after + timedelta(hours=C.CLIP_SPACING_HOURS)
    for day in range(0, 30):
        d = (earliest + timedelta(days=day)).date()
        for s in sorted(C.POST_SLOTS):
            hh, mm = map(int, s.split(":"))
            t = datetime(d.year, d.month, d.day, hh, mm)
            if t >= earliest:
                return t
    return None


def parse_when(at):
    if not at:
        return None
    t = next_slot() if at == "next" else datetime.strptime(at, "%Y-%m-%d %H:%M")
    if t < datetime.now() + timedelta(minutes=10):
        sys.exit("Facebook yêu cầu hẹn giờ cách hiện tại ít nhất 10 phút.")
    return t


# ---------- Dung lượng ổ đĩa ----------
def _dir_size(p):
    total = 0
    for root, _, files in os.walk(p):
        for f in files:
            try:
                total += os.path.getsize(os.path.join(root, f))
            except OSError:
                pass
    return total


def _gb(n):
    return f"{n / 1024 ** 3:.1f}GB" if n >= 1024 ** 3 else f"{n / 1024 ** 2:.0f}MB"


def _free_bytes():
    """Chỗ trống nhỏ nhất trong các ổ mà chương trình ghi vào (renders/ và work/ có thể ở ổ khác nhau)."""
    return min(shutil.disk_usage(C.RENDERS).free, shutil.disk_usage(C.WORK).free)


def _is_cleanable(j):
    """Video chính đã đăng/bỏ và mọi clip con của nó cũng đã đăng/bỏ -> an toàn để xoá file render."""
    return (j["kind"] == "main" and j["status"] in ("published", "rejected")
            and all(c["status"] in ("published", "rejected") for c in store.children(j["id"])))


def _cleanable_jobs():
    return [j for j in store.all_jobs(1_000_000) if _is_cleanable(j)]


def _stick_in_use():
    """Tên các thư mục người que đang được một job CHƯA đăng xong dùng tới (không được xoá)."""
    root = C.STICK_DIR.resolve()
    keep, seen = set(), set()
    for j in store.all_jobs(1_000_000):
        try:
            rel = Path(j["path"]).resolve().relative_to(root)
        except ValueError:
            continue
        (keep if j["status"] not in ("published", "rejected") else seen).add(rel.parts[0])
    return keep, seen


def _leftovers(min_hours=2.0, deep=False):
    """File/thư mục còn sót mà không job nào cần nữa. Trả về [(đường dẫn, dung lượng, lý do)].
    Chỉ tính thứ đã không đổi suốt min_hours giờ, để không xoá nhầm thứ đang được tạo dở bởi một lệnh khác."""
    out, now = [], time.time()

    def newest(p):  # file bên trong đang được ghi (vd ffmpeg đang dựng) thì thư mục chưa phải "cũ"
        t = p.stat().st_mtime
        if p.is_dir():
            for f in p.rglob("*"):
                try:
                    t = max(t, f.stat().st_mtime)
                except OSError:
                    pass
        return t

    old = lambda p: now - newest(p) >= min_hours * 3600

    if C.STICK_DIR.exists():
        keep, seen = _stick_in_use()
        for d in C.STICK_DIR.iterdir():
            if not d.is_dir() or d.name.startswith("nhac_") or d.name in keep or not old(d):
                continue  # nhac_* là nhạc bạn chủ động tạo bằng lệnh music, giữ lại
            out.append((d, _dir_size(d), "video người que đã đăng xong/bỏ" if d.name in seen
                        else "video người que dựng dở (bị lỗi hoặc bị dừng), không thuộc job nào"))
    mau = C.ROOT / "voices" / "mau"
    if mau.exists():
        for f in mau.iterdir():
            if now - newest(f) >= (0.25 if deep else 24) * 3600:
                out.append((f, _dir_size(f) if f.is_dir() else f.stat().st_size, "file nghe thử giọng đọc"))
    known = {j["id"] for j in store.all_jobs(1_000_000)}
    for base in (C.RENDERS, C.WORK):
        if base.exists():
            for d in base.iterdir():
                if d.is_dir() and d.name.isdigit() and int(d.name) not in known and old(d):
                    out.append((d, _dir_size(d), f"thư mục của job {int(d.name)} đã không còn trong danh sách"))
    if deep:
        for d in C.ROOT.rglob("__pycache__"):
            if ".venv" not in d.parts and d.is_dir():
                out.append((d, _dir_size(d), "bộ nhớ đệm Python (tự sinh lại)"))
        for f in list(C.ROOT.glob("*.part")) + list((C.ROOT / "voices").glob("*.part")):
            out.append((f, f.stat().st_size, "file tải dở"))
    return out


def housekeeping():
    """Dọn ngầm những thứ chắc chắn vô dụng (video người que dựng dở, file nghe thử, thư mục mồ côi)."""
    freed, n = 0, 0
    for p, size, _ in _leftovers():
        shutil.rmtree(p, ignore_errors=True) if p.is_dir() else p.unlink(missing_ok=True)
        freed += size
        n += 1
    if n:
        print(f"   🧹 Dọn tự động {n} mục còn sót, giải phóng {_gb(freed)}")
    return freed


def _discard_stick_dir(d):
    """Dựng lỗi hoặc bị dừng giữa chừng thì xoá thư mục dang dở, trừ khi đã có job dùng nó."""
    keep, seen = _stick_in_use()
    if Path(d).name not in keep and Path(d).name not in seen:
        shutil.rmtree(d, ignore_errors=True)


def clean_job(job_id, originals=None):
    """Xoá file render/tạm của 1 video đã đăng xong. Trả về số byte giải phóng."""
    originals = C.CLEAN_ORIGINALS if originals is None else originals
    j = store.get(job_id)
    if not j or not _is_cleanable(j):
        return 0
    freed = 0
    for p in (C.RENDERS / f"{job_id:04d}", C.WORK / f"{job_id:04d}"):
        if p.exists():
            freed += _dir_size(p)
            shutil.rmtree(p, ignore_errors=True)
    src = Path(j["path"])
    if C.STICK_DIR in src.parents and src.parent.exists():
        freed += _dir_size(src.parent)
        shutil.rmtree(src.parent, ignore_errors=True)
    if originals and src.exists() and src.parent == C.DONE:
        freed += src.stat().st_size
        src.unlink()
    if freed >= 1024 ** 2:
        print(f"   🧹 Đã dọn {_gb(freed)} của video này. Ổ đĩa còn trống {_gb(_free_bytes())}")
    return freed


_DUR = {}


def _job_duration(path):
    """Độ dài video (giây), có nhớ lại để khỏi đọc file nhiều lần."""
    if path not in _DUR:
        try:
            _DUR[path] = media.probe(path)["duration"]
        except Exception:
            _DUR[path] = 0
    return _DUR[path]


def disk_need(dur, st=None):
    """Chỗ trống cần cho phần việc CÒN LẠI của video. Phần đã làm xong (lưu trong st) thì không tính lại:
    video đã render xong thì chỉ còn upload, và upload không tốn ổ đĩa."""
    gb = 1024 ** 3
    need = 0.5 * gb                                        # dự phòng
    if st is None:
        return int(render._bps(C.VIDEO_BITRATE) * dur / 8 + dur * 80_000 + 1.5 * gb)  # làm từ đầu
    if not st.has("render_path"):                          # video chính chưa render
        need += render._bps(C.VIDEO_BITRATE) * dur / 8 + dur * 80_000
    elif st.get("render_path") and not Path(st.get("render_path")).exists():
        need += render._bps(C.VIDEO_BITRATE) * dur / 8     # file render đã mất, phải render lại
    if C.RECAP_ENABLED and dur >= C.RECAP_MIN_VIDEO_MINUTES * 60 and not st.get("recap_job"):
        need += 1.0 * gb                                   # video tóm tắt + file tạm từng cảnh
    moments = st.get("moments")
    if C.CLIPS_ENABLED and (moments is None or len(st.get("clips_done", {})) < len(moments)):
        need += 0.3 * gb                                   # các clip
    return int(need)


def _job_state(job_id):
    f = C.WORK / f"{job_id:04d}" / "state.json"
    return State(f) if f.exists() else None


def disk_check(dur, st=None):
    """(đủ chỗ?, cần bao nhiêu, còn bao nhiêu). Nếu thiếu và bật AUTO_CLEAN thì dọn video đã đăng xong trước."""
    need = disk_need(dur, st)
    free = _free_bytes()
    if free < need and C.AUTO_CLEAN:
        for j in _cleanable_jobs():
            clean_job(j["id"])
        free = _free_bytes()
    return free >= need, need, free


def _delete_after_post(job_id, job, uploaded):
    """Đăng xong lên mọi Page thì xoá ngay file vừa upload để trả lại ổ đĩa."""
    freed = 0
    up = Path(uploaded)
    src = Path(job["path"])
    inside_renders = C.RENDERS in up.parents
    if inside_renders and up.exists():            # bản đã render (main.mp4, clip, tóm tắt)
        freed += up.stat().st_size
        up.unlink()
    if job["kind"] == "main" and C.STICK_DIR in src.parents and src.parent.exists():  # video người que: dọn cả thư mục
        freed += _dir_size(src.parent)
        shutil.rmtree(src.parent, ignore_errors=True)
    if job["kind"] == "main" and C.CLEAN_ORIGINALS and src.exists():   # video gốc
        freed += src.stat().st_size
        src.unlink()
    elif job["kind"] == "main" and src.exists() and src.parent == C.INBOX and not C.CLEAN_ORIGINALS:
        shutil.move(str(src), C.DONE / src.name)
        store.update(job_id, path=str(C.DONE / src.name))
    if job["kind"] == "main":
        clean_job(job_id, originals=False)        # dọn thư mục tạm nếu clip/tóm tắt cũng xong
    elif job["parent_id"]:
        clean_job(job["parent_id"], originals=False)
    if freed:
        print(f"   🧹 Đã xoá video vừa đăng, giải phóng {_gb(freed)}. Ổ đĩa còn trống {_gb(_free_bytes())}")


def ensure_disk(dur, st=None):
    """Báo lỗi rõ ràng nếu ổ đĩa không đủ chỗ, thay vì để ffmpeg chết giữa chừng."""
    ok, need, free = disk_check(dur, st)
    if ok:
        return
    mine = sum(_dir_size(p) for p in (C.INBOX, C.DONE, C.RENDERS, C.WORK))
    lines = [f"Ổ đĩa không đủ chỗ: còn trống {_gb(free)}, phần việc còn lại cần khoảng {_gb(need)}.",
             "   Xem cái gì đang chiếm chỗ: python main.py disk",
             "   Dọn video đã đăng xong:    python main.py clean"]
    if not (C.AUTO_CLEAN and C.CLEAN_ORIGINALS):
        lines.append("   Hoặc bật AUTO_CLEAN=true để tự dọn, CLEAN_ORIGINALS=true để xoá cả video gốc.")
    if mine < need:
        lines.append(f"   Lưu ý: thư mục dự án chỉ chiếm {_gb(mine)}, dọn nó không đủ. Cần giải phóng chỗ ở nơi khác trên máy "
                     "(Thùng rác, Cài đặt hệ thống > Dung lượng). Tìm thư mục nặng: "
                     "du -h -d 1 ~ 2>/dev/null | sort -hr | head -15")
    raise RuntimeError("\n".join(lines))


# ---------- Lưu tiến độ từng bước ----------
class State:
    """Lưu kết quả từng bước vào work/<id>/state.json.
    Bị dừng hoặc lỗi giữa chừng thì lần sau chạy tiếp từ bước đó."""

    def __init__(self, path):
        self.path = Path(path)
        self.d = {}
        if self.path.exists():
            try:
                self.d = json.loads(self.path.read_text(encoding="utf-8"))
            except ValueError:
                self.d = {}

    def has(self, key):
        return key in self.d

    def get(self, key, default=None):
        return self.d.get(key, default)

    def drop(self, *keys):
        for k in keys:
            self.d.pop(k, None)
        self.set("_", None)

    def set(self, key, value):
        self.d[key] = value
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.d, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.path)
        return value


def _resumed(st, key, label):
    if st.has(key):
        print(f"   ↪️  {label}: dùng kết quả đã lưu")
        return True
    return False


def voice_check(play=True):
    """Kiểm tra CHÍNH XÁC giọng nào đang được dùng và vì sao (đọc .env, biến terminal, tên giọng, file giọng)."""
    env_file = C.ENV_FILE
    print(f"📄 Tệp cấu hình đang đọc: {env_file}")
    if not env_file.exists():
        print("   ❌ KHÔNG có file .env ở đó. Chương trình đang dùng toàn bộ giá trị mặc định.")
    else:
        import datetime as _dt
        print(f"   sửa lần cuối: {_dt.datetime.fromtimestamp(env_file.stat().st_mtime):%d/%m/%Y %H:%M:%S}")
        found = {}
        for n, line in enumerate(env_file.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
            m = re.match(r"\s*(TTS_[A-Z_]+)\s*=(.*)", line)
            if m:
                found.setdefault(m.group(1), []).append((n, m.group(2).split(" #")[0].strip()))
        print("   Các dòng giọng đọc trong .env:" + ("" if found else " (không có dòng nào, dùng mặc định)"))
        for k, items in found.items():
            print(f"     {k:14} = {items[-1][1] or '(để trống)'}   (dòng {items[-1][0]})")
            if len(items) > 1:
                print(f"       ⚠️  {k} bị đặt {len(items)} lần (dòng " + ", ".join(str(i[0]) for i in items)
                      + "): dòng CUỐI CÙNG thắng. Xoá bớt cho khỏi nhầm.")
    print(f"\n🎙  Chương trình ĐANG DÙNG: {recap.voice_label()}")
    if C.TTS_ENGINE == "say":
        print("   (đang dùng giọng macOS vì TTS_ENGINE=say. Muốn dùng Piper: TTS_ENGINE=piper)")
    else:
        try:
            f = recap._voice_files()
            print(f"   file giọng: {f} ({f.stat().st_size / 1024 ** 2:.0f}MB)" if Path(f).exists() else f"   file giọng: {f}")
        except Exception as e:
            print(f"   ⚠️  chưa nạp được giọng: {e}")
    out = C.ROOT / "voices" / "mau"
    out.mkdir(parents=True, exist_ok=True)
    wav = out / "dang_dung.wav"
    recap.tts("Xin chào, đây là giọng mà chương trình đang dùng để kể chuyện.", wav)
    print(f"\n▶ Đã tạo bản nghe thử đúng giọng đang dùng: {wav}")
    if play and shutil.which("afplay"):
        subprocess.run(["afplay", str(wav)])
    print("Nếu nghe KHÔNG phải giọng bạn chọn: sửa dòng TTS_VOICE trong file .env ở trên, LƯU file, rồi dừng (Ctrl+C) "
          "và chạy lại lệnh. Chương trình đang chạy từ trước vẫn dùng giọng cũ.")


# ---------- Nghe thử giọng đọc ----------
PIPER_VOICES = ["vi_VN-vais1000-medium", "vi_VN-25hours_single-low", "vi_VN-vivos-x_low"]
SAMPLE_TEXT = ("Xin chào các bạn. Hôm nay mình sẽ kể cho các bạn nghe một câu chuyện rất thú vị. "
               "Hãy cùng xem nhé!")


def voice_test(text=None, play=True):
    """Tạo bản nghe thử cùng một câu bằng mọi giọng có thể dùng, để bạn chọn giọng ưng ý."""
    text = text or SAMPLE_TEXT
    out = C.ROOT / "voices" / "mau"
    out.mkdir(parents=True, exist_ok=True)
    made = []
    print("Đang tạo bản nghe thử (giọng nào chưa có sẽ được tải về, chỉ lần đầu)...")
    for name in PIPER_VOICES:
        try:
            wav = out / f"{name}.wav"
            recap.tts(text, wav, engine="piper", voice=name)
            made.append((f"Piper: {name}", wav, f"TTS_ENGINE=piper\n   TTS_VOICE={name}"))
        except Exception as e:
            print(f"   ❌ {name}: {e}")
    if shutil.which("say"):  # giọng tiếng Việt có sẵn của macOS
        r = subprocess.run(["say", "-v", "?"], capture_output=True, text=True)
        for line in r.stdout.splitlines():
            m = re.match(r"^(.+?)\s{2,}vi_VN\b", line)
            if not m:
                continue
            name = m.group(1).strip()
            try:
                wav = out / f"macos_{re.sub(r'[^A-Za-z0-9]+', '_', name)}.wav"
                recap.tts(text, wav, engine="say", voice=name)
                made.append((f"macOS: {name}", wav, f"TTS_ENGINE=say\n   TTS_SAY_VOICE={name}"))
            except Exception as e:
                print(f"   ❌ macOS {name}: {e}")
    if not made:
        print("Không tạo được giọng nào.")
        return
    print(f"\nFile nghe thử nằm ở: {out}")
    for name, wav, cfg in made:
        print(f"\n▶ {name}\n   Muốn dùng giọng này, ghi vào .env:\n   {cfg}")
        if play and shutil.which("afplay"):
            subprocess.run(["afplay", str(wav)])
    print("\nĐổi giọng xong thì khởi động lại chương trình. Video đang làm dở: xoá thư mục work/<số job>/dub "
          "để cả video dùng cùng một giọng.")


def speaker_test(voice, text=None, play=True, count=16):
    """Giọng Piper có nhiều người nói (nam, nữ khác nhau): tạo bản nghe thử từng người để bạn chọn."""
    text = text or SAMPLE_TEXT
    voice = recap.resolve_voice(voice)
    onnx = recap._voice_files(voice)
    try:
        n = int(json.loads(Path(str(onnx) + ".json").read_text(encoding="utf-8")).get("num_speakers", 1))
    except (OSError, ValueError):
        n = 1
    if n <= 1:
        print(f"Giọng {voice} chỉ có 1 người nói, không có gì để chọn thêm.")
        return
    ids = list(range(min(n, max(1, count))))
    out = C.ROOT / "voices" / "mau"
    out.mkdir(parents=True, exist_ok=True)
    print(f"Giọng {voice} có {n} người nói (số 0 đến {n - 1}). Tạo bản nghe thử {len(ids)} người đầu...")
    for sid in ids:
        wav = out / f"{voice}_nguoi{sid}.wav"
        try:
            recap.tts(text, wav, engine="piper", voice=voice, speaker=sid)
        except Exception as e:
            print(f"   ❌ người số {sid}: {e}")
            continue
        print(f"\n▶ Người nói số {sid}   (muốn dùng: TTS_VOICE={voice}  TTS_SPEAKER={sid})")
        if play and shutil.which("afplay"):
            subprocess.run(["afplay", str(wav)])
    print(f"\nXem thêm người khác: python main.py voicetest --speakers {voice} --count {n}")


# ---------- Video người que ----------
def register_stick(res, post, label, publish=None, when=None):
    """Đưa video người que vào hệ thống đăng bài như mọi video khác: có bản nháp, approve, hẹn giờ, nhiều Page."""
    path = Path(res["video"]).resolve()
    jid = store.add(path) or store.get_by_path(path)["id"]
    dur = res["duration"]
    save_draft(jid, {
        "format": "reel" if dur <= C.REELS_MAX_SECONDS else "video",
        "title": post["title"], "hook": post["hook"], "caption": post["caption"],
        "hashtags": post["hashtags"], "render_path": str(path),
        "no_links": not C.STICK_LINK, "youtube": True,
        "_from": label, "_summary": post["caption"], "_meta": {"duration": dur, "file": str(path)}})
    store.update(jid, status="review")
    if len(C.PAGES) > 1:
        try:
            ensure_page_captions(jid)
        except Exception as e:
            print(f"   ⚠️  Chưa viết được caption riêng cho các Page ({e}), lúc đăng sẽ viết bù")
    print(f"\n✅ Xong! Video: {path}  ({ai.hms(dur)})")
    print_draft(jid)
    if publish is None:
        publish = C.AUTO_PUBLISH
    if publish:
        try:
            publish_job(jid, when)
        except PublishError as e:
            print(f"   ❌ {e}\n   Video vẫn còn ở bản nháp, đăng lại bằng: python main.py approve {jid}")
    else:
        print(f"\nĐăng lên Page: python main.py approve {jid}      (hẹn giờ: --at next)")
    return jid


def stick_dir(kind):
    """Thư mục riêng cho mỗi video. Tên luôn khác nhau (kể cả khi hai video bắt đầu cùng một giây)."""
    base = C.STICK_DIR / f"{kind}_{datetime.now():%Y%m%d_%H%M%S_%f}"  # có micro-giây vì thư mục cũ bị xoá sau khi đăng
    d, i = base, 2
    while d.exists() or store.get_by_path((d / "story.mp4").resolve()) or store.get_by_path((d / "dance.mp4").resolve()):
        d = base.with_name(f"{base.name}_{i}")
        i += 1
    d.mkdir(parents=True, exist_ok=True)
    return d


def cmd_stickdance(args):
    import stick
    d = stick_dir("nhay")
    try:
        print(f"💃 Dựng video người que nhảy dance {args.seconds}s...")
        res = stick.make_dance(d, args.seconds, args.bpm, args.seed)
        post = stick.write_post("dance")
        ai.unload_llm()
        register_stick(res, post, f"người que nhảy dance, {res['bpm']} BPM, {res['music']}")
    except BaseException:
        _discard_stick_dir(d)
        raise
    finally:
        gc.collect()


def cmd_stickbattle(args):
    import stick
    d = stick_dir("dai-chien")
    try:
        print("🥊 Dựng video ĐẠI CHIẾN VŨ ĐẠO (hai nhân vật thi nhảy, người xem bình chọn)...")
        res = stick.make_battle(d, args.bpm, args.seed)
        post = stick.write_post("battle")
        register_stick(res, post, f"đại chiến vũ đạo, {res['music']}")
    except BaseException:
        _discard_stick_dir(d)
        raise
    finally:
        gc.collect()


def cmd_stickstory(args):
    import stick
    d = stick_dir("kechuyen")
    try:
        _stickstory(args, stick, d)
    except BaseException:
        _discard_stick_dir(d)  # dựng lỗi hoặc bị dừng: không để thư mục dở dang chiếm ổ đĩa
        raise
    finally:
        gc.collect()


def _stickstory(args, stick, d):
    if args.script:
        story = stick.parse_script(Path(args.script).expanduser().read_text(encoding="utf-8"))
        if len(story["scenes"]) < 1:
            sys.exit("File kịch bản không có cảnh nào.")
        topic = story["title"]
    else:
        if not args.topic:
            sys.exit('Cần chủ đề hoặc kịch bản. Ví dụ: python main.py stickstory "chú mèo lạc đường"')
        topic = args.topic
        print(f"✍️  AI viết kịch bản {args.scenes} cảnh về: {topic}")
        story = stick.llm_story(topic, args.scenes)
    (d / "kich_ban.json").write_text(json.dumps(story, ensure_ascii=False, indent=2), encoding="utf-8")
    print(stick.describe_story(story))
    print(f"   (kịch bản lưu ở {d / 'kich_ban.json'})")
    if not args.no_voice:
        ai.unload_llm()  # nhường RAM cho giọng đọc
    res = stick.make_story(story, d, voice=not args.no_voice, seed=args.seed)
    post = stick.write_post("story", topic, story)
    ai.unload_llm()
    register_stick(res, post, f"người que kể chuyện '{story['title']}', {res['music']}")


def _stick_history():
    try:
        return json.loads(store.get_meta("stick_topics") or "[]")
    except ValueError:
        return []


def stick_auto_once(args, n):
    """Một lượt tự động: nghĩ chủ đề, viết truyện (hoặc dựng video nhảy), dựng video, đăng luôn."""
    kind = args.kind
    if kind == "mix":  # cứ 2 truyện thì 1 đại chiến vũ đạo
        c = int(store.get_meta("stick_counter") or 0)
        store.set_meta("stick_counter", c + 1)
        kind = "battle" if c % 3 == 2 else "story"
    when = None
    at = args.at or ("now" if args.count == 1 and not args.every else "next")
    if at == "next":
        when = next_free_slot(15)
        if when is None:
            print("⏳ Hàng đợi hẹn giờ đã kín, chưa tạo thêm video.")
            return None
    elif at != "now":
        when = parse_when(at)
    publish = not args.no_post
    housekeeping()
    d = stick_dir("tudong")
    try:
        return _stick_auto_body(args, n, kind, when, publish, d)
    except BaseException:
        _discard_stick_dir(d)
        raise
    finally:
        gc.collect()


def _gag_history():
    try:
        return json.loads(store.get_meta("stick_gags") or "[]")
    except ValueError:
        return []


def _stick_auto_body(args, n, kind, when, publish, d):
    import stick
    story = topic = None
    if kind == "story":
        source = args.source or C.STICK_SOURCE  # library | ai | mix
        if source == "mix":  # xen kẽ: lần chẵn truyện viết sẵn, lần lẻ AI
            c = int(store.get_meta("stick_mix") or 0)
            store.set_meta("stick_mix", c + 1)
            source = "library" if c % 2 == 0 else "ai"
        if args.topic:
            source = "ai"  # bạn chỉ định chủ đề thì để AI viết theo chủ đề đó
        if source == "series":
            import series
            ep_n = int(store.get_meta("series_next") or 1)
            if ep_n > len(series.EPISODES):
                print(f"\n📺 Đã làm hết {len(series.EPISODES)} tập của bộ truyện, chuyển sang truyện lẻ viết sẵn.")
                source = "library"
            else:
                story = stick.series_story(ep_n)
                print(f"\n🎬 [{n}] Tập {ep_n}/{len(series.EPISODES)}: {story['title']}   ({story['arc']})")
        if source == "ai":
            history = _stick_history()
            topic, src = (args.topic, "bạn chỉ định") if args.topic else stick.pick_topic(history, [C.ROOT / "topics.txt", C.ROOT / "topic.txt"])
            print(f"\n🎬 [{n}] Chủ đề: {topic}   ({src})")
            for attempt in range(3):
                try:
                    print(f"✍️  AI viết kịch bản {args.scenes} cảnh (lần {attempt + 1})...")
                    story = stick.llm_story(topic, args.scenes)
                    break
                except Exception as e:  # Ollama chưa chạy (ConnectionError), AI viết sai định dạng, hết giờ chờ...
                    print(f"   ⚠️  {(str(e).splitlines() or [type(e).__name__])[0][:160]}")
            if story is None:
                print("   AI chưa viết được truyện đạt chuẩn, dùng truyện viết sẵn trong thư viện (câu chữ chắc chắn đúng).")
                source = "library"
        if source == "library":
            story = stick.library_story(_gag_history())
            topic = None
            print(f"\n🎬 [{n}] Truyện viết sẵn: {story['title']}   (thư viện {len(stick.gags.GAGS)} truyện)")
    if kind == "story":
        (d / "kich_ban.json").write_text(json.dumps(story, ensure_ascii=False, indent=2), encoding="utf-8")
        print(stick.describe_story(story))
        if not args.no_voice:
            ai.unload_llm()
        res = stick.make_story(story, d, voice=not args.no_voice)
        post = stick.write_post("story", topic, story)
        label = f"hoạt hình '{story['title']}' (tự động), {res['music']}"
    elif kind == "battle":
        print(f"\n🎬 [{n}] Dựng video đại chiến vũ đạo...")
        res = stick.make_battle(d, args.bpm)
        post = stick.write_post("battle")
        label = f"đại chiến vũ đạo (tự động), {res['music']}"
    else:
        print(f"\n🎬 [{n}] Dựng video nhảy dance...")
        res = stick.make_dance(d, args.seconds, args.bpm)
        post = stick.write_post("dance")
        label = f"nhảy dance (tự động), {res['music']}"
    ai.unload_llm()
    try:
        jid = register_stick(res, post, label, publish=publish, when=when)
    finally:  # đã có bản nháp của tập này (kể cả khi đăng lỗi) thì lần sau làm tập kế tiếp, không làm trùng
        if kind == "story" and story.get("episode") and store.get_by_path(Path(res["video"]).resolve()):
            store.set_meta("series_next", story["episode"] + 1)
    if kind == "story":
        if story.get("library_id"):
            store.set_meta("stick_gags", json.dumps((_gag_history() + [story["library_id"]])[-100:]))
        elif topic and not args.topic:
            store.set_meta("stick_topics", json.dumps((_stick_history() + [topic])[-200:], ensure_ascii=False))
    return jid


def cmd_stickauto(args):
    """Một lệnh: tự nghĩ chủ đề, tự viết truyện, dựng video người que, đăng luôn. --every N để chạy lặp mỗi N giờ."""
    n = 0
    print(f"🤖 Chế độ tự động: {args.count} video mỗi lượt"
          + (f", lặp lại mỗi {args.every:g} giờ" if args.every else "") + (", CHỈ TẠO BẢN NHÁP (không đăng)" if args.no_post else ", ĐĂNG LUÔN"))
    try:
        while True:
            for _ in range(args.count):
                n += 1
                try:
                    stick_auto_once(args, n)
                except (KeyboardInterrupt, SystemExit):
                    raise
                except Exception as e:
                    print(f"❌ Video {n} lỗi: {e}")
                    traceback.print_exc()
            if not args.every:
                break
            ai.unload_llm()  # nghỉ nhiều giờ thì trả hết RAM cho máy
            gc.collect()
            wake = time.time() + args.every * 3600
            print(f"\n😴 Nghỉ tới {datetime.fromtimestamp(wake):%d/%m %H:%M} rồi làm tiếp. Ctrl+C để dừng.")
            while time.time() < wake:
                time.sleep(30)
    except KeyboardInterrupt:
        print("\nĐã dừng.")


def cmd_ytlogin(args):
    import youtube as yt
    try:
        yt.login()
    except yt.YTError as e:
        sys.exit(f"❌ {e}")
    if C.YT_MADE_FOR_KIDS is None:
        print("⚠️  Còn thiếu: đặt YT_MADE_FOR_KIDS=false (hoặc true) trong .env trước khi đăng.")
    if not C.YT_ENABLED:
        print("⚠️  Còn thiếu: đặt YT_ENABLED=true trong .env để video tự đăng lên YouTube.")


def cmd_ytupload(args):
    """Đăng lên YouTube một video đã có, hoặc (--pending) đăng bù mọi video còn thiếu YouTube."""
    if not C.YT_ENABLED:
        sys.exit("Chưa bật YouTube: đặt YT_ENABLED=true trong .env")
    if args.pending:
        todo = [j for j in store.all_jobs(1_000_000) if j["status"] in ("partial", "review", "failed")
                and draft_path(j["id"]).exists() and yt_wanted(load_draft(j["id"])) and not yt_post(j["id"])
                and store.posts_for(j["id"])]  # chỉ những video đã lên Facebook mà còn thiếu YouTube
        if not todo:
            print("✅ Không có video nào còn thiếu YouTube.")
            return
        print(f"📺 Đăng bù {len(todo)} video lên YouTube (đúng giờ hẹn của Facebook, giờ đã qua thì công khai ngay)")
        for j in sorted(todo, key=lambda x: x["id"]):
            times = [r["scheduled_at"] for r in store.posts_for(j["id"]).values() if r["scheduled_at"]]
            when = datetime.fromtimestamp(min(times)) if times and min(times) > time.time() + 300 else None
            try:
                publish_job(j["id"], when)
            except PublishError as e:
                print(f"   ⏸  [{j['id']}] {str(e).splitlines()[0]}")
                if "quotaExceeded" in (store.get(j["id"])["error"] or "") or "uploadLimitExceeded" in (store.get(j["id"])["error"] or ""):
                    print("   Dừng ở đây vì đã chạm giới hạn của YouTube hôm nay. Mai chạy lại lệnh này.")
                    break
        return
    if args.id is None:
        sys.exit("Ghi số job (vd: python main.py ytupload 12) hoặc --pending để đăng bù tất cả")
    job = store.get(args.id)
    if not job or not draft_path(args.id).exists():
        sys.exit(f"Không có job {args.id} hoặc job chưa có bản nháp")
    d = load_draft(args.id)
    path = Path(d.get("render_path") or job["path"])
    if not path.exists():
        sys.exit(f"File video đã bị dọn sau khi đăng Facebook ({path}). Chỉ đăng được video còn file.")
    err = yt_publish(args.id, d, path, parse_when(args.at) if args.at else None)
    if err:
        sys.exit(f"❌ {err}")


def cmd_ytlong(args):
    """Ghép nhiều tập thành MỘT video ngang 16:9 dài vài phút và đăng lên YouTube như video thường (không phải Shorts).
    Cả video chỉ tốn một lượt đăng trong ngày, nên hợp với lúc kênh đang bị giới hạn số video."""
    import stick
    import youtube as yt
    import gags
    if not C.YT_ENABLED:
        sys.exit("Chưa bật YouTube: đặt YT_ENABLED=true trong .env")
    if C.YT_MADE_FOR_KIDS is None:
        sys.exit("Chưa khai báo YT_MADE_FOR_KIDS trong .env (false hoặc true).")
    n = max(2, min(args.count, 20))
    d = stick_dir("tonghop")
    try:
        hist, picked, clips, titles, durs = _gag_history(), [], [], [], []
        for i in range(n):
            story = stick.library_story(hist + picked)
            picked.append(story["library_id"])
            sub_d = d / f"t{i + 1}"
            sub_d.mkdir()
            print(f"🎬 Tập {i + 1}/{n}: {story['title']}")
            ai.unload_llm()
            res = stick.make_story(story, sub_d, voice=True, seed=None)
            clips.append(Path(res["video"]))
            titles.append(story["title"])
            durs.append(float(res.get("duration") or 0))
        out = d / "tonghop.mp4"
        print("🧩 Ghép thành video ngang 16:9 (nền mờ hai bên)...")
        cmd = [C.FFMPEG, "-y", "-hide_banner", "-loglevel", "error"]
        for c in clips:
            cmd += ["-i", str(c)]
        parts, cat = [], ""
        for i in range(len(clips)):
            parts.append(f"[{i}:v]split[a{i}][b{i}];[a{i}]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,"
                         f"boxblur=40:6[bg{i}];[b{i}]scale=-2:1080[fg{i}];[bg{i}][fg{i}]overlay=(W-w)/2:0,setsar=1,fps=30[v{i}]")
            parts.append(f"[{i}:a]aresample=44100,aformat=channel_layouts=stereo[s{i}]")
            cat += f"[v{i}][s{i}]"
        parts.append(f"{cat}concat=n={len(clips)}:v=1:a=1[v][a]")
        enc = render._encode_args(render._bps("6M"))
        cmd += ["-filter_complex", ";".join(parts), "-map", "[v]", "-map", "[a]"] + enc + \
               [str(out)]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0 or not out.exists():
            sys.exit("ffmpeg lỗi khi ghép video:\n" + r.stderr[-1200:])
        # mốc thời gian từng tập trong mô tả
        t, marks = 0.0, []
        for dur, ttl in zip(durs, titles):
            marks.append(f"{int(t // 60):02d}:{int(t % 60):02d} {ttl}")
            t += dur
        title = f"Tổng hợp {n} tập truyện hài {C.STICK_SERIES} | Hoạt hình vui nhất"
        desc = (f"{n} truyện hài ngắn của kênh {C.STICK_SERIES}. Bạn thích tập nào nhất? Bình luận cho mình biết nhé!\n\n"
                + "\n".join(marks))
        tags = [h.strip() for h in re.split(r"[,\s]+", str(C.STICK_HASHTAGS)) if h.strip()]
        when = parse_when(args.at) if args.at else None
        print(f"📺 Tải lên YouTube video thường ({t / 60:.1f} phút)")
        vid, body = yt.upload(out, title, yt.clean_description(desc, tags).replace(" #Shorts", ""),
                              yt.clean_tags(tags, ["hoạt hình", "truyện hài", C.STICK_SERIES]), when, C.YT_MADE_FOR_KIDS)
        store.set_meta("stick_gags", json.dumps((hist + picked)[-100:]))
        print(f"   ✅ https://youtube.com/watch?v={vid}")
    except yt.YTError as e:
        print(f"❌ {e}")
        print(f"   Video đã ghép còn ở {d / 'tonghop.mp4'}. Mai đăng lại bằng cách tải file này lên YouTube Studio.")
        return
    except BaseException:
        if not (d / "tonghop.mp4").exists():
            _discard_stick_dir(d)
        raise
    shutil.rmtree(d, ignore_errors=True)


def cmd_aibg(args):
    import aibg
    only = [x.strip() for x in args.only.split(",")] if args.only else None
    aibg.generate(only, args.variants, args.force, args.steps)


def cmd_series(args):
    """Xem tiến độ bộ truyện, hoặc đặt lại tập kế tiếp (--next N)."""
    import series
    tot = len(series.EPISODES)
    if args.next:
        store.set_meta("series_next", max(1, min(tot + 1, args.next)))
    n = int(store.get_meta("series_next") or 1)
    print(f"📺 {C.STICK_SERIES} {series.SEASON}: {tot} tập")
    for start, name in series.ARCS:
        end = next((s - 1 for s, _ in series.ARCS if s > start), tot)
        mark = "✅" if n > end else ("▶️ " if start <= n <= end else "  ")
        print(f"   {mark} Tập {start:2}-{end:2}: {name}")
    if n > tot:
        print("   Đã làm hết bộ truyện. Lệnh stickauto sẽ chuyển sang truyện lẻ viết sẵn.")
    else:
        print(f"   Tập kế tiếp: {n}. {series.EPISODES[n - 1]['title']}  (còn {tot - n + 1} tập)")
        print(f"   Mỗi ngày 2 tập thì còn khoảng {-(-(tot - n + 1) // 2)} ngày.")


def cmd_musiclist(args):
    import music
    tr = music.list_tracks()
    d = music.music_dir()
    print(f"🎵 Thư mục nhạc của bạn: {d}")
    print("   music/       nhạc KHÔNG lời: dùng cho mọi video (truyện có giọng kể, video nhảy)")
    print("   music/loi/   nhạc CÓ LỜI: chỉ dùng cho video nhảy (truyện có giọng kể sẽ bị chồng tiếng)")
    print("   Ghi nhịp và đoạn bắt đầu vào tên file, vd: ten_bai_128bpm_start52.mp3 (nhịp 128, bắt đầu từ giây 52)")
    if not tr:
        print("\n   (chưa có bài nào, chương trình tự tạo nhạc dance gốc)")
    for t in tr:
        print(f"   {'CÓ LỜI ' if t['vocal'] else 'không lời'}  {t['bpm']:>3} BPM  bắt đầu giây {t['start']:>3}  {t['path'].name}")
    print("\n   Nhạc phải CÓ GIẤY PHÉP dùng trên Facebook. Kho nhạc miễn phí của Meta (có bộ lọc 'Giọng' để tìm nhạc có lời):")
    print("   https://www.facebook.com/sound/collection/")


def cmd_music(args):
    import music
    d = stick_dir("nhac")
    mix, beats, kicks = music.synth(args.seconds, args.bpm, args.seed)
    out = music.write_wav(d / "nhac_dance.wav", mix)
    print(f"🎵 Đã tạo nhạc dance gốc {args.seconds}s, {args.bpm} BPM: {out}")
    print("   Nhạc do chương trình tự tạo bằng code nên không lấy từ bài nào. Dùng được cho video của bạn.")


# ---------- YouTube ----------
def yt_wanted(d):
    return C.YT_ENABLED and (d.get("youtube") or not C.YT_ONLY_STICK)


def yt_post(job_id):
    try:
        return json.loads(store.get_meta(f"yt_{job_id}") or "null")
    except ValueError:
        return None


def yt_publish(job_id, d, path, when=None):
    """Đăng lên YouTube. Trả về None nếu thành công (hoặc đã đăng trước đó), hoặc thông báo lỗi."""
    import youtube as yt
    if yt_post(job_id):
        print(f"   ↪️  [{job_id}] YouTube: đã đăng trước đó, bỏ qua")
        return None
    if C.YT_MADE_FOR_KIDS is None:
        return ("YouTube: chưa khai báo YT_MADE_FOR_KIDS trong .env. YouTube bắt buộc khai báo video có phải "
                "'dành cho trẻ em' không. Đặt YT_MADE_FOR_KIDS=false hoặc true rồi chạy lại approve.")
    title = d.get("title") or "Video"
    if title.strip() in _BAD_TITLES:
        title = ai._plain(d.get("hook", "")) or "Video"
    hook = ai._plain(d.get("hook", ""))
    links = "\n".join(ai.link_lines(d, None))
    desc = "\n\n".join(x for x in (hook, ai._plain(d.get("caption", "")), links) if x)
    tags = ai.merged_hashtags(d, None)
    try:
        label = f"hẹn công khai {when:%d/%m %H:%M}" if when and yt.publish_at_iso(when) else "công khai ngay"
        print(f"📺 [{job_id}] Tải lên YouTube Shorts ({label})")
        vid, body = yt.upload(path, title, yt.clean_description(desc, tags), yt.clean_tags(tags, ["hoạt hình", C.STICK_SERIES]),
                              when, C.YT_MADE_FOR_KIDS)
        at = body["status"].get("publishAt")
        store.set_meta(f"yt_{job_id}", json.dumps({"id": vid, "publish_at": at, "uploaded": time.time()}))
        state, msg = yt.video_state(vid)
        if state == "error":
            store.set_meta(f"yt_{job_id}", "null")
            return f"YouTube: video {vid} {msg}"
        print(f"   ✅ YouTube: https://youtube.com/shorts/{vid}  ({msg})")
        return None
    except yt.YTError as e:
        return str(e)
    except Exception as e:
        return f"YouTube: {e}"


# ---------- Báo cáo: video nào đã lên Page nào ----------
def _post_line(job_id):
    posts = store.posts_for(job_id)
    now = datetime.now()
    out = []
    for p in C.PAGES:
        r = posts.get(p["key"])
        if r is None:
            out.append(f"{p['name']}: ✖ chưa đăng")
            continue
        when = datetime.fromtimestamp(r["scheduled_at"]) if r["scheduled_at"] else None
        out.append(f"{p['name']}: ✅ " + (f"hẹn {when:%d/%m %H:%M}" if when and when > now else "đã đăng")
                   + f" (facebook.com/{r['fb_id']})")
    if C.YT_ENABLED and draft_path(job_id).exists() and yt_wanted(load_draft(job_id)):
        y = yt_post(job_id)
        out.append(f"YouTube: ✅ youtube.com/shorts/{y['id']}" + (" (hẹn giờ)" if y.get("publish_at") else "") if y
                   else "YouTube: ✖ chưa đăng")
    return " | ".join(out)


def report(limit=8, only=None):
    mains = [j for j in store.all_jobs(1_000_000) if j["kind"] == "main" and (only is None or j["id"] == only)][:limit]
    if not mains:
        print("Chưa có video nào.")
    for j in mains:
        dur = ""
        if draft_path(j["id"]).exists():
            dur = " · " + ai.hms(load_draft(j["id"]).get("_meta", {}).get("duration", 0))
        kids = store.children(j["id"])
        print(f"\n[{j['id']}] {Path(j['path']).name[:45]}{dur} · trạng thái: {j['status']}")
        print(f"   VIDEO CHÍNH : {_post_line(j['id'])}")
        if j["error"]:
            print(f"   ⚠️  Lỗi gần nhất: {j['error'].splitlines()[0][:250]}")
        for c in kids:
            name = {"clip": "Clip", "recap": "Tóm tắt"}.get(c["kind"], c["kind"])
            print(f"   {name:<12}: [{c['id']}] {_post_line(c['id'])}")
        if not store.posts_for(j["id"]) and any(store.posts_for(c["id"]) for c in kids):
            print("   ❗ Video chính CHƯA lên Page nhưng đã có clip được đăng/hẹn giờ.")
        if j["status"] in ("review", "partial", "failed"):
            print(f"   👉 Đăng video chính: python main.py approve {j['id']}   "
                  f"(hoặc hẹn giờ: --at \"YYYY-MM-DD HH:MM\")")


# ---------- Đăng tự động nối tiếp ----------
STUCK = {}  # job_id -> {"next": thời điểm thử lại, "tries": số lần, "reason": queue_full|error}


class QueueFull(PublishError):
    pass


def next_free_slot(lead_minutes=15):
    """Khung giờ trống kế tiếp, xếp SAU mọi bài đã hẹn (của cả các video khác) nên không bao giờ trùng giờ."""
    last = store.last_scheduled()
    t = next_slot(after=datetime.fromtimestamp(last) if last else None, min_lead_minutes=lead_minutes)
    limit = datetime.now() + timedelta(days=C.SCHEDULE_MAX_DAYS)
    return t if (t and t <= limit) else None


def _upload_files(job_id):
    """Các file còn phải upload cho video này (video chính + clip + tóm tắt chưa đăng)."""
    files = []
    for jid in [job_id] + [c["id"] for c in store.children(job_id)]:
        j = store.get(jid)
        if j["status"] not in ("review", "partial"):
            continue
        d = load_draft(jid) if draft_path(jid).exists() else {}
        p = Path(d.get("render_path") or j["path"])
        if p.exists():
            files.append(p)
    return files


def est_upload_minutes(job_id):
    """Ước lượng thời gian upload cả bộ (theo tốc độ upload lần trước) để chọn giờ hẹn đủ xa cho mọi bài kịp lên."""
    bps = float(store.get_meta("upload_bps") or C.UPLOAD_MB_PER_SEC * 1024 ** 2)
    total = sum(p.stat().st_size for p in _upload_files(job_id))
    pages = 1 if C.PARALLEL_PAGES else max(1, len(C.PAGES))
    return total * pages / max(bps, 1) * 1.5 / 60 + 20


def _note_speed(path, secs):
    """Nhớ tốc độ upload thực tế để lần sau ước lượng giờ hẹn chính xác hơn."""
    try:
        size = Path(path).stat().st_size
    except OSError:
        return
    if secs < 5 or size < 5 * 1024 ** 2:
        return
    old = float(store.get_meta("upload_bps") or 0)
    new = size / secs
    store.set_meta("upload_bps", new if not old else 0.5 * old + 0.5 * new)


def _family_slot(ids):
    """Nếu bộ này đã có bài hẹn giờ (lần đăng trước còn dở) thì dùng lại đúng giờ đó để cả bộ vẫn cùng giờ."""
    limit = time.time() + 12 * 60
    times = [r["scheduled_at"] for jid in ids for r in store.posts_for(jid).values()
             if r["scheduled_at"] and r["scheduled_at"] > limit]
    return datetime.fromtimestamp(min(times)) if times else None


def auto_publish(job_id):
    """Đăng video chính + clip + tóm tắt. Mặc định (POST_TOGETHER) cả bộ lên CÙNG MỘT GIỜ cho thống nhất."""
    ids = [job_id] + [c["id"] for c in store.children(job_id)]
    todo = [j for j in ids if store.get(j)["status"] in ("review", "partial")]
    if not todo:
        return
    full = QueueFull(f"Hàng đợi hẹn giờ đã kín tới {C.SCHEDULE_MAX_DAYS:.0f} ngày tới "
                     "(Facebook không cho hẹn xa hơn). Sẽ tự thử lại khi có chỗ.")
    shared = None
    if C.POST_TOGETHER:
        shared = _family_slot(ids) or next_free_slot(est_upload_minutes(job_id))
        if shared is None:
            raise full
        print(f"   🕒 Cả bộ (video chính + {len(todo) - 1} video ngắn) sẽ lên CÙNG LÚC: {shared:%d/%m/%Y %H:%M}")
    errors = []
    for jid in todo:
        if store.get(jid)["status"] not in ("review", "partial"):
            continue
        if C.POST_TOGETHER:
            if shared - datetime.now() < timedelta(minutes=11):  # upload lâu hơn dự kiến, giờ hẹn đã sát: Facebook sẽ từ chối
                new = next_free_slot(15)
                if new is None:
                    raise full
                print(f"   ⚠️  Upload lâu hơn dự kiến, giờ hẹn {shared:%H:%M} đã sát nên các video còn lại "
                      f"dời sang {new:%d/%m %H:%M}")
                shared = new
            t = shared
        else:
            t = next_free_slot()
            if t is None:
                raise full
        try:
            publish_job(jid, t)
        except QueueFull:
            raise
        except PublishError as e:
            errors.append(str(e))
            print(f"   ❌ {e}")
            if jid == job_id:  # video chính lỗi: giữ clip/tóm tắt lại vì chúng kêu gọi xem video đầy đủ
                print("   ⏸  Video chính chưa đăng được nên TẠM GIỮ các clip và video tóm tắt, "
                      "sẽ đăng sau khi video chính lên. Xem lỗi: python main.py report")
                break
    if errors:
        raise PublishError(f"{len(errors)} bài đăng lỗi")


def auto_publish_and_clean(job_id):
    """Đăng xong thì dọn file của video đó. Trả về: done | queue_full | error."""
    try:
        auto_publish(job_id)
    except QueueFull as e:
        print(f"   ⏳ {e}")
        return "queue_full"
    except PublishError as e:
        print(f"   ⚠️  Job {job_id} chưa đăng hết: {e}. File được giữ lại, sẽ thử lại.")
        return "error"
    if C.AUTO_CLEAN:
        clean_job(job_id)
    return "done"


def retry_stuck():
    """Thử lại các video chưa đăng xong. Trả về True nếu đang phải chờ hàng đợi hẹn giờ (khi đó không nhận video mới)."""
    now = time.time()
    for jid, s in list(STUCK.items()):
        if now < s["next"]:
            continue
        print(f"\n🔁 Thử đăng lại job {jid}...")
        res = auto_publish_and_clean(jid)
        if res == "done":
            del STUCK[jid]
        elif res == "queue_full":
            s["next"], s["reason"] = now + C.AUTO_RETRY_MINUTES * 60, "queue_full"
        else:
            s["tries"] += 1
            s["reason"] = "error"
            if s["tries"] >= 5:
                print(f"   ⏭️  Bỏ qua job {jid} sau 5 lần lỗi (file vẫn được giữ). "
                      f"Sửa nguyên nhân rồi chạy: python main.py approve {jid}")
                del STUCK[jid]
            else:
                s["next"] = now + 600
    return any(s["reason"] == "queue_full" for s in STUCK.values())


def redo_recap(job_id):
    """Chỉ làm lại video tóm tắt của 1 job, giữ nguyên mọi bước khác (nghe, xem, dịch, clip...)."""
    kids = [c for c in store.children(job_id) if c["kind"] == "recap"]
    if any(c["status"] in ("published", "publishing", "partial") for c in kids):
        sys.exit("Video tóm tắt của job này đã đăng (hoặc đang đăng) nên không làm lại được.")
    st = State(C.WORK / f"{job_id:04d}" / "state.json")
    if not st.d:
        sys.exit(f"Job {job_id} không còn tiến độ lưu (có thể đã dọn). Dùng: python main.py retry {job_id} --fresh")
    st.drop("recap_script", "recap_job")
    (C.RENDERS / f"{job_id:04d}" / "recap.mp4").unlink(missing_ok=True)
    shutil.rmtree(C.WORK / f"{job_id:04d}" / "recap", ignore_errors=True)
    print(f"Đã xoá lời dẫn và video tóm tắt cũ của job {job_id}, sẽ làm lại phần này.")


# ---------- Xử lý 1 video ----------
def analyze_job(job, fresh=False):
    job_id, path = job["id"], Path(job["path"])
    work = C.WORK / f"{job_id:04d}"
    out_dir = C.RENDERS / f"{job_id:04d}"
    if fresh:
        shutil.rmtree(work, ignore_errors=True)
    work.mkdir(exist_ok=True)
    out_dir.mkdir(exist_ok=True)
    st = State(work / "state.json")

    print(f"\n🎬 [{job_id}] Xử lý {path.name}" + (" (chạy tiếp từ lần trước)" if st.d else ""))
    store.update(job_id, status="analyzing", error=None)
    t_start = time.time()
    try:
        # 1. Thông tin video
        meta = st.get("meta") or st.set("meta", media.probe(path))
        dur = meta["duration"]
        ensure_disk(dur, st)
        is_reel = meta["vertical"] and 3 <= dur <= C.REELS_MAX_SECONDS
        fmt = "reel" if is_reel else "video"
        long_mode = dur > C.LONG_VIDEO_MINUTES * 60
        print(f"   📐 {meta['width']}x{meta['height']}, {ai.hms(dur)} -> {fmt}"
              + (" (chế độ video dài)" if long_mode else ""))
        if dur > C.FB_MAX_SECONDS:
            print("   ⚠️  Video dài hơn 4 giờ: Facebook sẽ không nhận video chính "
                  "(clip vẫn đăng được). Cần cắt đôi trước khi đăng bản full.")

        # 2. Nghe (hoặc dùng phụ đề có sẵn của video nếu có)
        if not _resumed(st, "segments", "Lời thoại"):
            segments, lang, speech_lang, src = [], "", "", ""
            ext = subsrc.find_best(path, work / "extsubs", dur) if getattr(C, "SUBS_SOURCE", "auto") == "auto" else None
            if ext:
                segments, lang, src = ext["segments"], ext["lang"], ext["source"]
                print(f"   📄 Dùng phụ đề có sẵn ({src}, tiếng {lang}, {len(segments)} dòng) thay vì để AI nghe đoán")
                if meta["has_audio"]:  # vẫn cần biết video NÓI tiếng gì để quyết định có lồng tiếng hay không
                    wav = media.extract_audio(path, work / "audio.wav")
                    speech_lang = ai.detect_language(wav, dur) or ""
                    (work / "audio.wav").unlink(missing_ok=True)
                speech_lang = speech_lang or lang
            elif meta["has_audio"]:
                print("   🎧 Bóc lời thoại (mlx-whisper)...")
                wav = media.extract_audio(path, work / "audio.wav")
                segments, lang = ai.transcribe(wav, dur)
                speech_lang = lang
                (work / "audio.wav").unlink(missing_ok=True)
            st.set("lang", lang)
            st.set("speech_lang", speech_lang)
            st.set("sub_source", src)
            st.set("segments", segments)
        segments, lang = st.get("segments"), st.get("lang", "")
        speech_lang = st.get("speech_lang", lang) or lang
        print(f"   🗣  Ngôn ngữ nói: {speech_lang or 'không rõ'}"
              + (f" · chữ dùng để dịch: {lang}" if lang and lang != speech_lang else "") + f", {len(segments)} câu")
        meta["language"] = speech_lang
        names = ai.load_names(path)  # tên riêng bạn tự ghi (names.txt) - chắc chắn đúng, ưu tiên hơn AI
        if names:
            fixed_n = ai.apply_aliases(segments, names)
            print(f"   📝 Dùng {len(names)} tên riêng từ names.txt" + (f", sửa {fixed_n} chỗ bị nghe nhầm" if fixed_n else ""))
        transcript = ai.as_lines(segments)
        foreign = bool(segments) and ai.needs_translation(speech_lang)   # video NÓI tiếng nước ngoài -> lồng tiếng, phụ đề
        translate = bool(segments) and ai.needs_translation(lang)        # chữ chưa phải ngôn ngữ đích -> cần dịch

        # 2b. Bảng tên riêng: cả video (dịch, tóm tắt, caption) gọi MỘT tên duy nhất cho mỗi nhân vật
        glossary = []
        if translate and (lang or "").split("-")[0] != "en":
            if not _resumed(st, "glossary", "Bảng tên riêng"):
                print("   📖 Lập bảng tên riêng để cả video gọi nhất quán...")
                st.set("glossary", ai.build_glossary(segments, lang, known={e["src"] for e in names}))
            glossary = [tuple(x) for x in st.get("glossary")]
            if glossary:
                print(f"   📖 {len(glossary)} tên do AI gợi ý: " + ", ".join(f"{s}={v}" for s, v in glossary[:6])
                      + (" ..." if len(glossary) > 6 else ""))
        ai.set_names(names, glossary)  # tên bạn ghi là BẮT BUỘC, tên AI lập chỉ là gợi ý

        # 3. Nhìn
        if not _resumed(st, "notes", "Mô tả hình ảnh"):
            if long_mode:
                n = max(C.MAX_FRAMES, min(C.LONG_MAX_FRAMES, int(dur / 60 * C.LONG_FRAMES_PER_MINUTE)))
            else:
                n = C.MAX_FRAMES
            print("   🖼  Cắt frame" + (" (lấy mẫu đều)..." if long_mode else " theo chuyển cảnh..."))
            frames = media.extract_frames(path, work / "frames", C.SCENE_THRESHOLD,
                                          C.MIN_FRAMES, n, dur, long_mode)
            print(f"   🧠 {C.MODEL} xem {len(frames)} frame...")
            st.set("notes", ai.describe_frames(frames, transcript))
            shutil.rmtree(work / "frames", ignore_errors=True)
        notes = [tuple(x) for x in st.get("notes")]

        # 4. Tóm tắt (video dài)
        chapters = []
        if long_mode:
            if not _resumed(st, "chapters", "Tóm tắt theo đoạn"):
                print(f"   📚 Tóm tắt theo đoạn {C.CHUNK_MINUTES:.0f} phút...")
                st.set("chapters", ai.summarize_chunks(notes, transcript, dur, lang))
            chapters = st.get("chapters")
            body = ai.long_body(chapters)
        else:
            body = ai.short_body(notes, transcript)

        # 5. Viết bài video chính
        if not _resumed(st, "post", "Caption video chính"):
            print("   ✍️  Viết caption video chính...")
            st.set("post", ai.write_post(body, meta, fmt))
        post = st.get("post")

        # 6. Chọn highlight
        if not _resumed(st, "moments", "Highlight"):
            moments = []
            if C.CLIPS_ENABLED and dur >= C.CLIPS_MIN_VIDEO_MINUTES * 60:
                print("   ✂️  Tìm khoảnh khắc hay để cắt Reels...")
                moments = ai.find_highlights(segments, notes, dur, lang)
            st.set("moments", moments)
        moments = st.get("moments")
        print(f"   ⭐ {len(moments)} clip")

        # 7. Phụ đề: dịch nếu là tiếng nước ngoài, giữ nguyên nếu đã đúng ngôn ngữ đích
        main_subs = C.SUBS_MAIN == "on" or (C.SUBS_MAIN == "auto" and foreign)
        need_dub = C.DUB_ENABLED and foreign
        if need_dub and C.TTS_ENGINE == "piper":
            recap.resolve_voice()  # báo/sửa tên giọng sai ngay bây giờ, không đợi tới lúc lồng tiếng
        if need_dub and st.has("sub_texts") and not st.get("subs_full"):
            st.drop("sub_texts")  # lồng tiếng cần dịch toàn bộ, lần trước mới dịch một phần
        if not _resumed(st, "sub_texts", "Phụ đề"):
            sub_texts = [s["text"] for s in segments]
            if translate:
                if main_subs or need_dub:
                    need = None  # dịch toàn bộ
                else:
                    need = ai.indices_in(segments, [(m["start"], m["end"]) for m in moments]) \
                        if (C.SUBS_CLIPS and moments) else set()
                if need is None or need:
                    print(f"   🌐 Dịch phụ đề {lang} -> {C.TARGET_LANG}...")
                    def ctx_for(t0, t1):  # tóm tắt nội dung quanh đoạn đang dịch, giúp dịch đúng ngữ cảnh
                        if chapters:
                            txt = " ".join(c["text"] for c in chapters if c["start"] < t1 and c["end"] > t0)
                        else:
                            txt = post.get("summary", "")
                        return txt[:700]
                    tr = ai.translate_segments(segments, lang, need, context=ctx_for)
                    sub_texts = [t if t is not None else s["text"] for t, s in zip(tr, segments)]
                st.set("subs_full", need is None)
            else:
                st.set("subs_full", True)  # chữ đã đúng ngôn ngữ đích (vd phụ đề tiếng Việt có sẵn), không cần dịch
            st.set("sub_texts", sub_texts)
        sub_texts = st.get("sub_texts")
        if segments:
            subs.write_srt(subs.build_cues(segments, sub_texts, 42),
                           out_dir / f"subtitles_{C.TARGET_LANG_CODE if translate else lang or 'orig'}.srt")
            if translate:
                subs.write_srt(subs.build_cues(segments, [s["text"] for s in segments], 42),
                               out_dir / f"subtitles_{lang}_goc.srt")

        # 7b. Lồng tiếng Việt (video tiếng nước ngoài)
        ai.unload_llm()  # giải phóng RAM cho TTS và ffmpeg
        dub_wav = None
        if need_dub and not st.get("dub_applied"):
            track = work / "dub_track.wav"
            if not (st.get("dub_track") and track.exists()):
                print(f"   🔊 Lồng tiếng {C.TARGET_LANG} cho {len(segments)} câu (giọng gốc vặn nhỏ làm nền)...")
                t0 = time.time()
                dub.build_track(segments, sub_texts, dur, work / "dub", track)
                st.set("dub_track", str(track))
                tlf = work / "dub" / "timeline.json"  # giờ thật của từng câu lồng tiếng, để phụ đề bám theo
                if tlf.exists():
                    st.set("dub_timeline", json.loads(tlf.read_text(encoding="utf-8")))
                print(f"   ✅ Lồng tiếng xong sau {ai.hms(time.time() - t0)}")
            dub_wav = str(track)
            if not st.get("dub_reset"):  # chỉ xoá kết quả render cũ (không giọng Việt) đúng 1 lần
                st.drop("render_path", "clips_done")
                st.set("dub_reset", True)

        tl_items = st.get("dub_timeline") if dub_wav else None

        def make_cues(max_chars, t0=0.0, t1=float("inf")):
            """Có lồng tiếng: phụ đề bám theo giờ của GIỌNG. Không có: theo giờ câu gốc."""
            if tl_items:
                return subs.build_cues_dub(tl_items, sub_texts, max_chars, t0, t1)
            return subs.build_cues(segments, sub_texts, max_chars, t0, t1)

        # 8. Render video chính (logo + watermark + phụ đề + giọng lồng tiếng)
        if not _resumed(st, "render_path", "Render video chính"):
            main_cues = make_cues(26 if meta["vertical"] else 42) if main_subs else []
            render_path = None
            if render.needs_main_render(bool(main_cues)) or dub_wav:
                print("   🎞  Render video chính (logo, watermark"
                      + (", phụ đề" if main_cues else "") + (", giọng Việt" if dub_wav else "")
                      + ")... việc này có thể lâu với video dài")
                t0 = time.time()
                render_path = str(render.render_main(path, out_dir / "main.mp4", meta, main_cues, dub_wav))
                print(f"   ✅ Render xong sau {ai.hms(time.time() - t0)}")
            st.set("render_path", render_path)
        render_path = st.get("render_path")

        save_draft(job_id, {
            "format": fmt,
            "title": post["title"],
            "hook": post["hook"],
            "caption": post["caption"],
            "hashtags": post["hashtags"],
            "chapters": post["chapters"] if long_mode else [],
            "render_path": render_path,
            "_summary": post["summary"],
            "_warnings": post["warnings"],
            "_meta": {**meta, "file": str(path)},
            "_frame_notes": [n for _, n in notes],
            "_chapter_summaries": ai.chapters_text(chapters) if chapters else "",
            "_transcript": ai.as_lines(segments, sub_texts),
            "_transcript_original": transcript,
        })

        # 9. Render từng clip Reels
        done_clips = st.get("clips_done", {})
        clip_ids = []
        for k, m in enumerate(moments, 1):
            clip_file = out_dir / f"clip_{k}.mp4"
            if str(k) in done_clips and clip_file.exists():
                clip_ids.append(done_clips[str(k)])
                continue
            print(f"   🎬 Render clip {k}/{len(moments)}: {ai.hms(m['start'])}–{ai.hms(m['end'])} "
                  f"| {m['title']}")
            cues = make_cues(26, m["start"], m["end"]) if C.SUBS_CLIPS else []
            render.render_clip(path, clip_file, m["start"], m["end"], meta, cues, m["title"], dub_wav)
            cid = store.add_child(clip_file, job_id)
            save_draft(cid, {
                "format": "reel",
                "title": m["title"],
                "hook": m["title"],
                "caption": m["caption"],
                "cta": C.CLIP_CTA,
                "hashtags": m["hashtags"],
                "render_path": str(clip_file),
                "_from": f"cắt từ job {job_id}, {ai.hms(m['start'])}–{ai.hms(m['end'])}",
                "_score": m["score"],
                "_meta": {"duration": m["end"] - m["start"], "file": str(clip_file)},
            })
            done_clips[str(k)] = cid
            st.set("clips_done", done_clips)
            clip_ids.append(cid)

        if dub_wav:  # đã render xong với giọng Việt -> dọn file âm thanh lớn
            st.set("dub_applied", True)
            shutil.rmtree(work / "dub", ignore_errors=True)
            (work / "dub_track.wav").unlink(missing_ok=True)

        # 10. Video tóm tắt có giọng đọc
        if C.RECAP_ENABLED and dur >= C.RECAP_MIN_VIDEO_MINUTES * 60:
            if not _resumed(st, "recap_script", "Lời dẫn tóm tắt"):
                print(f"   🎙  Viết lời dẫn tóm tắt bằng {C.TARGET_LANG}...")
                st.set("recap_script", recap.write_script(segments, notes, chapters, dur, lang))
            script = st.get("recap_script")
            recap_file = out_dir / "recap.mp4"
            if not (st.get("recap_job") and recap_file.exists()):
                ai.unload_llm()
                print(f"   🔊 Đọc lời dẫn và ghép {len(script['scenes'])} cảnh...")
                recap.build(path, recap_file, script, meta, work / "recap")
                rid = store.add_child(recap_file, job_id, kind="recap")
                rdur = recap._audio_seconds(recap_file)
                save_draft(rid, {
                    "format": "reel" if (meta["vertical"] and rdur <= C.REELS_MAX_SECONDS) else "video",
                    "title": script["title"],
                    "hook": script["hook"],
                    "caption": script["caption"],
                    "cta": C.CLIP_CTA,
                    "hashtags": post["hashtags"],
                    "render_path": str(recap_file),
                    "_from": f"tóm tắt job {job_id}, dài {ai.hms(rdur)}",
                    "_summary": script["caption"],
                    "_narration": [s["narration"] for s in script["scenes"]],
                    "_meta": {"duration": rdur, "file": str(recap_file)},
                })
                st.set("recap_job", rid)
                shutil.rmtree(work / "recap", ignore_errors=True)
            clip_ids.append(st.get("recap_job"))

        if len(C.PAGES) > 1:
            for jid in [job_id, *clip_ids]:
                try:
                    ensure_page_captions(jid)
                except Exception as e:  # thiếu caption thì lúc đăng sẽ viết bù
                    print(f"   ⚠️  Chưa viết được caption các Page cho job {jid}: {e}")

        store.update(job_id, status="review")
        print(f"\n   ✅ Xong job {job_id} sau {ai.hms(time.time() - t_start)}. "
              f"File render ở: {out_dir}")
        print_draft(job_id)
        for cid in clip_ids:
            print_draft(cid)

        if C.AUTO_PUBLISH:
            res = auto_publish_and_clean(job_id)
            if res != "done":
                STUCK[job_id] = {"next": time.time() + (C.AUTO_RETRY_MINUTES * 60 if res == "queue_full" else 600),
                                 "tries": 0, "reason": res}
    except Exception as e:
        store.update(job_id, status="failed", error=str(e)[:2000])
        print(f"   ❌ Lỗi: {e}")
        print(f"   💾 Tiến độ đã lưu. Sửa xong chạy: python main.py retry {job_id}  (sẽ chạy tiếp, không làm lại từ đầu)")
        traceback.print_exc()


def ensure_page_captions(job_id, force=False):
    """Đảm bảo bản nháp có caption riêng cho từng Page (Page chính dùng caption gốc,
    các Page khác được AI viết lại theo brand riêng). Hashtag dùng chung."""
    d = load_draft(job_id)
    pages = d.setdefault("pages", {})
    main_key = C.PAGES[0]["key"]
    if main_key not in pages:
        pages[main_key] = {k: d.get(k, "") for k in ("title", "hook", "caption")}
    changed = False
    for page in C.PAGES[1:]:
        if page["key"] in pages and not force:
            continue
        print(f"   ✍️  [{job_id}] Viết caption riêng cho Page {page['name']}...")
        pages[page["key"]] = ai.rewrite_for_page(d, page)
        changed = True
    save_draft(job_id, d)
    return changed


def print_draft(job_id):
    job = store.get(job_id)
    d = load_draft(job_id)
    kind = {"clip": "CLIP", "recap": "VIDEO TÓM TẮT"}.get(job["kind"] if job else "", "VIDEO CHÍNH")
    posted = store.posts_for(job_id)
    print("\n" + "═" * 64)
    print(f"[{job_id}] {kind} | {d['format'].upper()} | {d['title']}")
    if d.get("_from"):
        print(f"     {d['_from']}" + (f", điểm hay {d['_score']}/10" if d.get("_score") is not None else ""))
    for page in C.PAGES:
        if len(C.PAGES) > 1 or page["key"] in (d.get("pages") or {}):
            mark = "✅ đã đăng" if page["key"] in posted else "chưa đăng"
            print(f"── Page: {page['name']} ({page['key']}) · {mark} " + "─" * 10)
        print(ai.compose_caption(d, page["key"]))
    if d.get("_warnings"):
        print("\n⚠️  Cần kiểm tra:", "; ".join(d["_warnings"]))
    print("─" * 64)
    print(f"Sửa: {draft_path(job_id)}  |  File: {d.get('render_path') or d['_meta'].get('file')}")


# ---------- Link sản phẩm ----------
def _post_link_comment(job_id, page, fb_id, d, state):
    """Bình luận link vào video (nếu LINK_MODE là comment/both). Lỗi thì chỉ cảnh báo, không làm hỏng bài đăng."""
    if C.LINK_MODE not in ("comment", "both"):
        return
    line = "\n".join(ai.link_lines(d, page["key"]))
    if not line:
        return
    if state != "ready":
        print(f"   💬 Video chưa lên xong nên chưa bình luận link. Khi video lên rồi, chạy: "
              f"python main.py comment {job_id}")
        return
    try:
        fb.post_comment(fb_id, line, page)
        store.mark_commented(job_id, page["key"])
        print("   💬 Đã bình luận link vào video")
    except Exception as e:
        print(f"   ⚠️  Chưa bình luận được link: {e}\n"
              f"      Chạy lại sau: python main.py comment {job_id}  (hoặc dán tay vào bình luận đầu tiên)")


_BAD_TITLES = {"_RecapPost", "RecapPost", "PostDraft", "PageCaption", "_Moment", "_Picks", "_Scenes", "_Lines"}


# ---------- Đăng ----------
def publish_job(job_id, when=None, only=None):
    """Đăng 1 job lên các Page (mặc định tất cả). Page nào đã đăng rồi thì bỏ qua."""
    job = store.get(job_id)
    if not job:
        raise PublishError(f"Không có job {job_id}")
    if job["status"] not in ("review", "failed", "partial"):
        raise PublishError(f"Job {job_id} đang ở trạng thái '{job['status']}'")
    if not draft_path(job_id).exists():
        raise PublishError(f"Job {job_id} chưa có bản nháp, chạy: python main.py retry {job_id}")

    d = load_draft(job_id)
    path = Path(d.get("render_path") or job["path"])
    if not path.exists():
        raise PublishError(f"Không thấy file {path}")
    if d.get("_meta", {}).get("duration", 0) > C.FB_MAX_SECONDS:
        src = job["path"]
        raise PublishError(
            "Video dài hơn 4 giờ, Facebook không nhận. Cắt đôi rồi thả lại vào inbox/:\n"
            f'  ffmpeg -i "{src}" -t 03:59:00 -c copy part1.mp4\n'
            f'  ffmpeg -ss 03:59:00 -i "{src}" -c copy part2.mp4')

    targets = [C.page_by_key(k) for k in only] if only else C.PAGES
    if len(C.PAGES) > 1:
        ensure_page_captions(job_id)  # bổ sung caption cho Page nào còn thiếu
        d = load_draft(job_id)  # đọc lại file, giữ các chỉnh sửa tay của bạn

    ts = when.timestamp() if when else None
    label = f"hẹn {when:%d/%m %H:%M}" if when else "đăng ngay"
    store.update(job_id, status="publishing", error=None)
    todo = []
    for page in targets:
        if page["key"] in store.posts_for(job_id):
            print(f"   ↪️  [{job_id}] Page {page['name']}: đã đăng trước đó, bỏ qua")
        else:
            todo.append(page)
    parallel = C.PARALLEL_PAGES and len(todo) > 1

    def upload_one(page):
        """Đăng lên 1 Page. Trả về None nếu thành công, hoặc thông báo lỗi."""
        caption = ai.compose_caption(d, page["key"])
        own = (d.get("pages") or {}).get(page["key"]) or d
        title = own.get("title", d["title"])
        if title.strip() in _BAD_TITLES:  # tiêu đề hỏng (tên nội bộ của code): dùng câu mở đầu thay thế
            title = (ai._plain(own.get("hook", "")) or "Video")[:80]
        hooks = {"load": lambda: store.get_upload(job_id, page["key"]),
                 "save": lambda data: store.set_upload(job_id, page["key"], data),
                 "clear": lambda: store.clear_upload(job_id, page["key"])}
        try:
            info = fb.page_info(page)  # kiểm tra trước khi upload: tránh upload video nặng rồi mới biết lỗi
            print(f"📤 [{job_id}] Đăng lên Page \"{info.get('name')}\" (id {info.get('id')}) · "
                  f"{d['format']} {path.name} ({label})")
            print(f"     Mở Page: {info.get('link') or 'https://www.facebook.com/' + str(info.get('id'))}")
            t_up = time.time()
            if d["format"] == "reel":
                fb_id = fb.publish_reel(path, caption, page, ts)
            else:
                fb_id = fb.publish_video(path, title, caption, page, ts, tag=page["name"] if parallel else None,
                                         hooks=hooks)
            _note_speed(path, time.time() - t_up)
            store.add_post(job_id, page["key"], fb_id, ts)
            print(f"   ⬆️  {page['name']}: upload xong, video id {fb_id}. Hỏi Facebook xem đã lên chưa...")
            state, msg = fb.wait_status(fb_id, page, C.FB_VERIFY_SECONDS if not ts else 0)
            icon = {"ready": "✅", "processing": "⏳", "scheduled": "🕒", "hidden": "⚠️", "error": "❌"}[state]
            if state != "error":  # lỗi sẽ được in ở khối except bên dưới
                print(f"   {icon} {page['name']}: {msg}")
            if state == "error":
                store.remove_post(job_id, page["key"])  # video bị Facebook từ chối -> không tính là đã đăng
                raise fb.FBError(msg)
            _post_link_comment(job_id, page, fb_id, d, state)
            if state == "ready":
                print("     Nếu vẫn không thấy trên Page: xem mục 'App ở chế độ Development' trong hướng dẫn "
                      "(mở link trên bằng cửa sổ ẩn danh để kiểm tra người khác có thấy không).")
            return None
        except Exception as e:
            print(f"   ❌ {page['name']}: {e}")
            return f"{page['name']}: {e}"

    try:
        if parallel:
            print(f"   🚀 [{job_id}] Upload song song lên {len(todo)} Page")
            results = {}
            threads = [threading.Thread(target=lambda p=p: results.__setitem__(p["key"], upload_one(p)), daemon=True)
                       for p in todo]
            for t in threads:
                t.start()
            for t in threads:  # daemon + join: Ctrl+C vẫn dừng được ngay
                t.join()
            errors = [v for v in results.values() if v]
        else:
            errors = [e for e in (upload_one(p) for p in todo) if e]
    except KeyboardInterrupt:
        # Dừng giữa lúc upload: trả job về trạng thái chờ đăng để lần chạy sau tự đăng tiếp (upload dở được nối tiếp)
        store.update(job_id, status="partial" if store.posts_for(job_id) else "review")
        print(f"\n⏸  Đã dừng. Phần upload dở của job {job_id} đã được lưu, chạy lại sẽ upload tiếp từ chỗ dừng.")
        raise

    if yt_wanted(d):  # YouTube đăng sau Facebook, trước khi file video bị dọn
        try:
            err = yt_publish(job_id, d, path, when)
        except KeyboardInterrupt:
            store.update(job_id, status="partial" if store.posts_for(job_id) else "review")
            raise
        if err:
            print(f"   ❌ {err}")
            errors.append(err)
    done = set(store.posts_for(job_id))
    all_done = all(p["key"] in done for p in C.PAGES) and (not yt_wanted(d) or bool(yt_post(job_id)))
    store.update(job_id, status="published" if all_done else ("partial" if done else "review"),
                 error="\n".join(errors)[:2000] or None)
    src = Path(job["path"])
    if all_done and C.AUTO_CLEAN:
        _delete_after_post(job_id, job, path)
    elif all_done and job["kind"] == "main" and src.exists() and src.parent == C.INBOX:
        shutil.move(str(src), C.DONE / src.name)
        store.update(job_id, path=str(C.DONE / src.name))
    if errors:
        raise PublishError(f"Có nơi đăng lỗi, sửa xong chạy lại approve {job_id} "
                           "(Page/YouTube đã đăng thành công sẽ được bỏ qua)")


def publish_with_clips(job_id, when=None, only=None):
    if store.get(job_id)["status"] in ("review", "partial", "failed"):  # video chính chưa đăng xong
        try:
            publish_job(job_id, when, only)
        except PublishError as e:
            print(f"   ❌ {e}")
            print("   ⏸  Video chính chưa đăng xong nên chưa đăng các clip. Sửa lỗi rồi chạy lại lệnh này.")
            return
    t = when or datetime.now()
    for c in store.children(job_id):
        if c["status"] not in ("review", "partial"):
            continue
        if C.POST_TOGETHER:
            tt = when  # cùng giờ với video chính (None = đăng ngay)
        else:
            t = next_slot(after=t)
            tt = t
        try:
            publish_job(c["id"], tt, only)
        except PublishError as e:
            print(f"   ❌ {e}")


# ---------- Watcher ----------
def scan_inbox(sizes):
    known = store.known_paths()
    for f in sorted(C.INBOX.iterdir()):
        if f.suffix.lower() not in C.VIDEO_EXT or str(f) in known:
            continue
        size = f.stat().st_size
        if sizes.get(f) == size and size > 0:  # kích thước ổn định = copy xong
            store.add(f)
            sizes.pop(f, None)
            print(f"📥 Video mới: {f.name}")
        else:
            sizes[f] = size


def run_loop():
    print(f"👀 Theo dõi {C.INBOX}")
    print(f"   RAM: {C.RAM_GB:.0f}GB{' (chế độ tiết kiệm)' if C.LOW_MEMORY else ''} | "
          f"model: {C.MODEL} | ngôn ngữ đích: {C.TARGET_LANG} | "
          f"logo: {C.logo_file() or 'không'} | auto_publish: {C.AUTO_PUBLISH}")
    if C.AUTO_CLEAN:
        print("   🧹 Đăng xong video nào sẽ XOÁ video đó"
              + (" (kể cả video gốc, không lấy lại được)" if C.CLEAN_ORIGINALS else " (giữ video gốc trong done/)")
              + ". Tắt: AUTO_CLEAN=false trong .env")
    print("   Thả video vào thư mục inbox/. Ctrl+C để dừng.")
    housekeeping()
    sizes = {}
    paused = False
    disk_waiting = set()  # các video đang chờ ổ đĩa (để chỉ báo 1 lần)
    for j in store.by_status("analyzing"):  # job dở dang do tắt máy
        store.update(j["id"], status="new")
    for j in store.all_jobs(1_000_000):  # đang upload thì bị dừng/tắt máy: đưa về chờ đăng, tự đăng tiếp
        if j["status"] == "publishing":
            store.update(j["id"], status="partial" if store.posts_for(j["id"]) else "review")
            root = j["id"] if j["kind"] == "main" else j["parent_id"]
            if C.AUTO_PUBLISH and root:
                STUCK[root] = {"next": time.time(), "tries": 0, "reason": "error"}
                print(f"↩️  Video {root} đang đăng dở lần trước, sẽ tự đăng tiếp (phần upload dở được nối tiếp).")
    while True:
        try:
            scan_inbox(sizes)
            blocked = retry_stuck() if C.AUTO_PUBLISH else False
            for job in store.by_status("new"):
                if blocked:
                    if not paused:
                        print("⏸  Hàng đợi hẹn giờ đã đầy: tạm chưa nhận video mới (để khỏi đầy ổ đĩa), "
                              "sẽ tự tiếp tục khi có chỗ.")
                        paused = True
                    break
                paused = False
                ok, need, free = disk_check(_job_duration(job["path"]), _job_state(job["id"]))
                if not ok:  # chưa đủ ổ đĩa: bỏ qua video này, các video nhỏ hơn phía sau vẫn được làm
                    if job["id"] not in disk_waiting:
                        disk_waiting.add(job["id"])
                        print(f"\n⏳ Chưa đủ ổ đĩa cho {Path(job['path']).name}: cần khoảng {_gb(need)}, "
                              f"còn trống {_gb(free)}.\n"
                              "   Video này tạm chờ, các video khác vẫn được làm. Khi bạn giải phóng ổ đĩa "
                              "(python main.py disk / clean, xoá thùng rác, cắm ổ ngoài) nó sẽ tự chạy tiếp.")
                    continue
                disk_waiting.discard(job["id"])
                analyze_job(job)
                if C.AUTO_PUBLISH:
                    blocked = retry_stuck()
            if not blocked:
                paused = False
            time.sleep(C.POLL_SECONDS)
        except KeyboardInterrupt:
            print("\nĐã dừng.")
            break


# ---------- CLI ----------
# Mỗi file cần có những hàm/biến này. Thiếu = file đó là bản cũ (thường do chép đè thiếu file).
REQUIRED = {
    "facebook": ["publish_reel", "publish_video", "page_info", "video_status", "describe_status",
                 "wait_status", "post_comment"],
    "ai": ["transcribe", "unload_llm", "_json_chat", "write_post", "rewrite_for_page", "compose_caption",
           "link_lines", "read_brand", "brand_text", "find_highlights", "summarize_chunks",
           "strip_foreign", "name_rule", "detect_language", "build_glossary", "set_glossary",
           "load_names", "set_names", "apply_aliases", "spoken", "is_nmt"],
    "subsrc": ["find_best", "parse_srt", "guess_lang"],
    "textfix": ["has_cjk", "romanize", "safe", "needs_latin"],
    "store": ["add_child", "children", "add_post", "posts_for", "remove_post", "last_scheduled",
              "mark_commented", "get_meta", "set_meta"],
    "config": ["PAGES", "page_by_key", "FFMPEG", "LINK_MODE", "AUTO_CLEAN", "CLEAN_ORIGINALS",
               "SCHEDULE_MAX_DAYS", "AUTO_RETRY_MINUTES", "FB_VERIFY_SECONDS", "CAPTION_CHAPTERS",
               "RECAP_ENABLED", "DUB_ENABLED", "PARALLEL_PAGES", "POST_TOGETHER", "TRANSLATE_MODEL", "NAMES_FILE"],
    "render": ["render_main", "render_clip", "_logo_chain", "_bps"],
    "media": ["probe", "extract_audio", "extract_frames"],
    "recap": ["write_script", "build", "tts", "_audio_seconds", "resolve_voice"],
    "dub": ["build_track"],
    "subs": ["write_ass", "write_srt", "build_cues", "build_cues_dub", "split_cue"],
}


def check_install():
    """Báo rõ file nào là bản cũ để chép đè, thay vì để chương trình chết bằng AttributeError khó hiểu."""
    import importlib
    import inspect
    missing = {}
    for mod, names in REQUIRED.items():
        m = importlib.import_module(mod)
        for n in names:
            if not hasattr(m, n):
                missing.setdefault(mod, []).append(n)
    if "dub_wav" not in inspect.signature(render.render_main).parameters:
        missing.setdefault("render", []).append("render_main(dub_wav)")
    if missing:
        import re
        print("❌ Các file trong thư mục dự án KHÔNG cùng phiên bản (thường do chép đè thiếu file).")
        print("   Hãy tải và chép đè lại các file sau, rồi chạy lại:\n")
        for mod, names in missing.items():
            f = Path(sys.modules[mod].__file__).resolve()
            when = datetime.fromtimestamp(f.stat().st_mtime).strftime("%d/%m %H:%M")
            print(f"     • {mod}.py   (thiếu: {', '.join(names)})")
            print(f"         đang được nạp từ: {f}   (sửa lần cuối {when})")
            if f.parent != C.ROOT.resolve():
                print("         ⚠️  File này KHÔNG nằm trong thư mục dự án: có file trùng tên ở nơi khác đang che mất.")
        dups = sorted(x.name for x in C.ROOT.glob("*.py") if re.search(r" \(\d+\)\.py$", x.name))
        if dups:
            print(f"\n   ⚠️  Có file bị trình duyệt tự đổi tên: {', '.join(dups)}")
            print("      Hãy xoá file cũ cùng tên rồi đổi tên file này lại cho đúng (bỏ phần ' (1)').")
        print("\n   Nếu bạn chắc đã chép đè rồi, kiểm tra 3 điều:")
        print("   1. Đường dẫn 'đang được nạp từ' ở trên có đúng là thư mục bạn vừa chép file vào không?")
        print("   2. Giờ 'sửa lần cuối' có phải lúc bạn vừa chép đè không? Nếu cũ hơn nhiều là chưa ghi đè được.")
        print("   3. Đã Ctrl+C dừng chương trình đang chạy rồi chạy lại chưa? (chương trình đang chạy vẫn dùng code cũ)")
        sys.exit(1)


def main():
    if quiet:
        quiet.hide_macos_malloc_noise()
    check_install()
    p = argparse.ArgumentParser(description="AI local phân tích, dịch, cắt clip và đăng video Facebook")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("run")
    sub.add_parser("analyze").add_argument("file")
    sub.add_parser("list")
    for name in ("show", "reject", "status", "reset"):
        sub.add_parser(name).add_argument("id", type=int)
    rp = sub.add_parser("retry")
    rp.add_argument("id", type=int)
    rp.add_argument("--fresh", action="store_true", help="xoá tiến độ đã lưu, làm lại từ đầu")
    rp.add_argument("--recap", action="store_true", help="chỉ làm lại video tóm tắt, giữ nguyên các bước khác")
    ap = sub.add_parser("approve")
    ap.add_argument("id", type=int)
    ap.add_argument("--at", help='"next" hoặc "YYYY-MM-DD HH:MM"')
    ap.add_argument("--with-clips", action="store_true", help="đăng kèm các clip, rải vào các khung giờ sau")
    ap.add_argument("--page", action="append",
                    help="chỉ đăng lên Page này (key trong pages.json), dùng nhiều lần được")
    sub.add_parser("recaption").add_argument("id", type=int)
    sub.add_parser("comment").add_argument("id", type=int)
    lp = sub.add_parser("link")
    lp.add_argument("id", type=int)
    lp.add_argument("url", help='link Shopee, hoặc "off" để tắt link cho video này')
    lp.add_argument("--only", action="store_true", help="chỉ video này, không áp dụng cho các clip/tóm tắt con")
    sub.add_parser("pages")
    sub.add_parser("disk")
    sd = sub.add_parser("stickdance")
    sd.add_argument("--seconds", type=int, default=30, help="độ dài video (mặc định 30 giây)")
    sd.add_argument("--bpm", type=int, default=124, help="nhịp nhạc (mặc định 124)")
    sd.add_argument("--seed", type=int, help="số ngẫu nhiên: cùng số cho ra cùng điệu nhảy và cùng bài nhạc")
    sbt = sub.add_parser("stickbattle")
    sbt.add_argument("--bpm", type=int, default=124)
    sbt.add_argument("--seed", type=int)
    ss = sub.add_parser("stickstory")
    ss.add_argument("topic", nargs="?", help="chủ đề để AI viết kịch bản")
    ss.add_argument("--script", help="file kịch bản tự viết (mỗi dòng một cảnh) thay cho AI")
    ss.add_argument("--scenes", type=int, default=5, help="số cảnh khi AI viết (mặc định 5; video ngắn dễ được xem hết hơn)")
    ss.add_argument("--no-voice", action="store_true", help="không có giọng kể, chỉ phụ đề và nhạc")
    ss.add_argument("--seed", type=int)
    sa = sub.add_parser("stickauto")
    sa.add_argument("--kind", choices=["story", "dance", "battle", "mix"], default="story",
                    help="story = truyện, battle = đại chiến vũ đạo, dance = nhảy, mix = cứ 2 truyện 1 đại chiến vũ đạo")
    sa.add_argument("--source", choices=["series", "library", "ai", "mix"],
                    help="nguồn truyện: library = viết sẵn (mặc định, câu chữ chắc chắn đúng), ai = AI tự viết, mix = xen kẽ")
    sa.add_argument("--topic", help="chủ đề cố định (AI viết theo chủ đề này); bỏ trống thì dùng nguồn truyện ở trên")
    sa.add_argument("--count", type=int, default=1, help="số video mỗi lượt")
    sa.add_argument("--at", help='"now" đăng ngay, "next" hẹn khung giờ kế tiếp, hoặc "YYYY-MM-DD HH:MM". '
                                 "Mặc định: 1 video thì đăng ngay, nhiều video thì xếp vào các khung giờ")
    sa.add_argument("--every", type=float, help="lặp lại mỗi N giờ (bấm Ctrl+C để dừng)")
    sa.add_argument("--scenes", type=int, default=5)
    sa.add_argument("--seconds", type=int, default=30, help="độ dài video nhảy")
    sa.add_argument("--bpm", type=int, default=124)
    sa.add_argument("--no-voice", action="store_true")
    sa.add_argument("--no-post", action="store_true", help="chỉ tạo bản nháp để bạn duyệt, không đăng")
    sub.add_parser("musiclist")
    sub.add_parser("ytlogin")
    ab = sub.add_parser("aibg")
    ab.add_argument("--only", help="chỉ vẽ một số cảnh, vd park,rain (các cảnh: park street indoor night beach winter rain)")
    ab.add_argument("--variants", type=int, help="mỗi cảnh mấy tấm (mặc định 2)")
    ab.add_argument("--steps", type=int, help="số bước vẽ (mặc định 22; nhiều hơn thì chi tiết hơn nhưng chậm hơn)")
    ab.add_argument("--force", action="store_true", help="vẽ lại cả những tấm đã có")
    yu = sub.add_parser("ytupload")
    yu.add_argument("id", type=int, nargs="?")
    yu.add_argument("--pending", action="store_true", help="đăng bù mọi video đã lên Facebook mà còn thiếu YouTube")
    yu.add_argument("--at", help="hẹn giờ công khai, vd \"2026-12-05 11:30\" hoặc next")
    yl = sub.add_parser("ytlong")
    yl.add_argument("--count", type=int, default=8, help="ghép bao nhiêu tập (mặc định 8, khoảng 5 phút)")
    yl.add_argument("--at", help="hẹn giờ công khai, vd \"2026-12-08 19:00\" hoặc next")
    se = sub.add_parser("series")
    se.add_argument("--next", type=int, help="đặt lại tập kế tiếp (vd làm lại tập 5: --next 5)")
    mu = sub.add_parser("music")
    mu.add_argument("--seconds", type=int, default=60)
    mu.add_argument("--bpm", type=int, default=124)
    mu.add_argument("--seed", type=int)
    vc = sub.add_parser("voicecheck")
    vc.add_argument("--no-play", action="store_true")
    vt = sub.add_parser("voicetest")
    vt.add_argument("--text", help="câu muốn nghe thử (mặc định là một câu mẫu)")
    vt.add_argument("--no-play", action="store_true", help="chỉ tạo file, không tự phát")
    vt.add_argument("--speakers", metavar="GIỌNG", nargs="?", const="vi_VN-vivos-x_low",
                    help="nghe thử từng người nói của một giọng nhiều người (mặc định vi_VN-vivos-x_low)")
    vt.add_argument("--count", type=int, default=16, help="số người nói nghe thử (mặc định 16)")
    rpt = sub.add_parser("report")
    rpt.add_argument("id", type=int, nargs="?", help="chỉ xem video này; bỏ trống = 8 video gần nhất")
    cp = sub.add_parser("clean")
    cp.add_argument("--yes", action="store_true", help="không hỏi lại")
    cp.add_argument("--originals", action="store_true", help="xoá luôn video gốc trong done/ của các job này")
    cp.add_argument("--deep", action="store_true",
                    help="dọn thêm: video người que dựng dở, file nghe thử giọng, thư mục mồ côi, bộ nhớ đệm Python")
    args = p.parse_args()

    if args.cmd == "run":
        run_loop()
    elif args.cmd == "analyze":
        f = Path(args.file).expanduser().resolve()
        if not f.exists():
            sys.exit(f"Không thấy file {f}")
        store.add(f)
        analyze_job(store.get_by_path(f))
    elif args.cmd == "list":
        icons = {"new": "🆕", "analyzing": "⏳", "review": "📝", "publishing": "📤",
                 "published": "✅", "partial": "🟡", "failed": "❌", "rejected": "🚫"}
        for j in reversed(store.all_jobs()):
            indent = {"clip": "   └─ clip ", "recap": "   └─ tóm tắt "}.get(j["kind"], "")
            print(f"{icons.get(j['status'], '?')} {indent}[{j['id']}] {j['status']:<10} {Path(j['path']).name}"
                  + (f"  ⚠ {j['error'][:80]}" if j["error"] else ""))
    elif args.cmd == "show":
        print_draft(args.id)
    elif args.cmd == "approve":
        when = parse_when(args.at)
        if args.with_clips:
            publish_with_clips(args.id, when, args.page)
        else:
            try:
                publish_job(args.id, when, args.page)
            except PublishError as e:
                sys.exit(f"❌ {e}")
    elif args.cmd == "link":
        job = store.get(args.id)
        if not job or not draft_path(args.id).exists():
            sys.exit(f"Job {args.id} chưa có bản nháp")
        ids = [args.id] + ([] if args.only else [c["id"] for c in store.children(args.id)])
        url = "" if args.url.lower() in ("off", "none", "tat") else args.url.strip()
        for jid in ids:
            if draft_path(jid).exists():
                d = load_draft(jid)
                d["link_url"] = url
                save_draft(jid, d)
        print(f"{'Đã tắt link' if not url else 'Đã gắn link ' + url} cho {len(ids)} video (job {', '.join(map(str, ids))})")
        print_draft(args.id)
    elif args.cmd == "comment":
        ids = [args.id] + [c["id"] for c in store.children(args.id)]
        done = 0
        for jid in ids:
            if not draft_path(jid).exists():
                continue
            d = load_draft(jid)
            for key, row in store.posts_for(jid).items():
                line = "\n".join(ai.link_lines(d, key))
                if row["commented"] or not line:
                    continue
                page = C.page_by_key(key)
                try:
                    state, msg = fb.describe_status(fb.video_status(row["fb_id"], page))
                    if state != "ready":
                        print(f"[{jid}] {page['name']}: video chưa lên xong ({msg.splitlines()[0]})")
                        continue
                    fb.post_comment(row["fb_id"], line, page)
                    store.mark_commented(jid, key)
                    done += 1
                    print(f"[{jid}] {page['name']}: ✅ đã bình luận link")
                except Exception as e:
                    print(f"[{jid}] {page['name']}: ❌ {e}")
        if not done:
            print("Không có video nào cần bình luận link (đã bình luận rồi, chưa đăng, hoặc chưa gắn link).")
    elif args.cmd == "recaption":
        ensure_page_captions(args.id, force=True)
        print_draft(args.id)
    elif args.cmd == "report":
        report(only=args.id)
    elif args.cmd == "stickdance":
        cmd_stickdance(args)
    elif args.cmd == "stickbattle":
        cmd_stickbattle(args)
    elif args.cmd == "stickstory":
        cmd_stickstory(args)
    elif args.cmd == "stickauto":
        cmd_stickauto(args)
    elif args.cmd == "aibg":
        cmd_aibg(args)
    elif args.cmd == "ytlogin":
        cmd_ytlogin(args)
    elif args.cmd == "ytupload":
        cmd_ytupload(args)
    elif args.cmd == "ytlong":
        cmd_ytlong(args)
    elif args.cmd == "series":
        cmd_series(args)
    elif args.cmd == "musiclist":
        cmd_musiclist(args)
    elif args.cmd == "music":
        cmd_music(args)
    elif args.cmd == "voicecheck":
        voice_check(not args.no_play)
    elif args.cmd == "voicetest":
        if args.speakers:
            speaker_test(args.speakers, args.text, not args.no_play, args.count)
        else:
            voice_test(args.text, not args.no_play)
    elif args.cmd == "disk":
        total, used, free = shutil.disk_usage(C.ROOT)
        print(f"Ổ đĩa: còn trống {_gb(free)} / tổng {_gb(total)}\n")
        home = Path.home()
        places = [("inbox/   video chờ xử lý", C.INBOX), ("done/    video gốc đã đăng", C.DONE),
                  ("renders/ video đã render + clip", C.RENDERS), ("work/    file tạm", C.WORK),
                  ("voices/  giọng đọc", C.ROOT / "voices"),
                  ("~/.ollama  model AI (Qwen)", home / ".ollama"),
                  ("~/.cache/huggingface  model Whisper", home / ".cache" / "huggingface")]
        for label, p in places:
            if p.exists():
                print(f"  {_gb(_dir_size(p)):>8}  {label}")
        hub = home / ".cache" / "huggingface" / "hub"
        if hub.exists():
            using = "models--" + C.WHISPER_MODEL.replace("/", "--")
            models = sorted(((_dir_size(p), p) for p in hub.glob("models--*")), key=lambda x: -x[0])
            if models:
                print("\nModel trong cache Hugging Face (Whisper và các model khác):")
                for n, p in models[:8]:
                    mark = "ĐANG DÙNG" if p.name == using else "không dùng, có thể xoá"
                    print(f"  {_gb(n):>8}  {p.name}   [{mark}]")
                print(f"  Xoá model không dùng: rm -rf \"{hub}/<tên thư mục ở trên>\"")
        sizes = []
        for j in store.all_jobs(1_000_000):
            if j["kind"] == "main":
                n = _dir_size(C.RENDERS / f"{j['id']:04d}") + _dir_size(C.WORK / f"{j['id']:04d}")
                if n:
                    sizes.append((n, j))
        if sizes:
            print("\nCác video chiếm nhiều chỗ nhất trong renders/ + work/:")
            for n, j in sorted(sizes, key=lambda x: -x[0])[:8]:
                print(f"  {_gb(n):>8}  job {j['id']:<3} {j['status']:<10} {Path(j['path']).name[:40]}")
        ok = _cleanable_jobs()
        if ok:
            print(f"\nCó {len(ok)} video đã đăng xong, dọn được bằng: python main.py clean")
    elif args.cmd == "clean":
        jobs = _cleanable_jobs()
        todo = []
        for j in jobs:
            for p in (C.RENDERS / f"{j['id']:04d}", C.WORK / f"{j['id']:04d}"):
                if p.exists():
                    todo.append((p, _dir_size(p)))
            if args.originals and Path(j["path"]).parent == C.DONE and Path(j["path"]).exists():
                todo.append((Path(j["path"]), Path(j["path"]).stat().st_size))
            sp = Path(j["path"]).parent
            if C.STICK_DIR in sp.parents and sp.exists():
                todo.append((sp, _dir_size(sp)))
        reasons = {}
        if args.deep:
            for p, s, why in _leftovers(0.25, deep=True):  # bỏ qua thứ vừa được ghi trong 15 phút gần đây
                if p not in {x for x, _ in todo}:
                    todo.append((p, s))
                reasons[p] = why
        if not todo:
            print("Không có gì để dọn. (Chỉ dọn video đã đăng/bỏ xong và các clip con cũng đã đăng/bỏ.)")
        else:
            total = sum(s for _, s in todo)
            print(f"Sẽ xoá {len(todo)} thư mục/file" + (f" (gồm file của {len(jobs)} video đã đăng xong)" if jobs else "")
                  + f", giải phóng {_gb(total)}:")
            for p, s in todo[:15]:
                print(f"  {_gb(s):>8}  {p}" + (f"   ({reasons[p]})" if p in reasons else ""))
            if len(todo) > 15:
                print(f"  ... và {len(todo) - 15} mục khác")
            print("Bản nháp caption (drafts/) và danh sách job được giữ nguyên." +
                  ("" if args.originals else " Video gốc trong done/ cũng được giữ (thêm --originals để xoá)."))
            if args.yes or input("Xoá? (gõ y để đồng ý): ").strip().lower() == "y":
                for p, _ in todo:
                    shutil.rmtree(p, ignore_errors=True) if p.is_dir() else p.unlink(missing_ok=True)
                print(f"✅ Đã giải phóng {_gb(total)}. Ổ đĩa còn trống {_gb(shutil.disk_usage(C.ROOT).free)}")
            else:
                print("Đã huỷ, không xoá gì.")
    elif args.cmd == "pages":
        for i, p in enumerate(C.PAGES):
            print(f"{'⭐' if i == 0 else '  '} {p['key']:<12} {p['name']:<25} id={p['page_id']} "
                  f"token={'có' if p['token'] else 'THIẾU'} brand={p['brand'].name}"
                  + ("" if p["brand"].exists() else " (CHƯA CÓ FILE)"))
    elif args.cmd == "reject":
        store.update(args.id, status="rejected")
        print(f"Đã bỏ job {args.id}")
    elif args.cmd == "retry":
        job = store.get(args.id)
        if not job or job["kind"] != "main":
            sys.exit("Chỉ retry được video chính.")
        if args.recap and not args.fresh:
            redo_recap(args.id)
        store.update(args.id, status="new", error=None)
        analyze_job(store.get(args.id), fresh=args.fresh)
    elif args.cmd == "reset":
        j = store.get(args.id)
        if not j:
            sys.exit(f"Không có job {args.id}")
        if j["status"] == "publishing":
            store.update(args.id, status="partial" if store.posts_for(args.id) else "review", error=None)
            print(f"Job {args.id} về 'review'. Vào Page kiểm tra, nếu video chưa lên thì approve lại.")
        elif j["status"] in ("analyzing", "failed") and j["kind"] == "main":
            store.update(args.id, status="new", error=None)
            print(f"Job {args.id} về 'new', sẽ được xử lý lại khi chạy: python main.py run")
        else:
            print(f"Job {args.id} đang '{j['status']}', không cần reset.")
    elif args.cmd == "status":
        posted = store.posts_for(args.id)
        if not posted:
            sys.exit("Job chưa được đăng lên Page nào.")
        for key, row in posted.items():
            page = C.page_by_key(key)
            try:
                info = fb.page_info(page)
                print(f"== Page \"{info.get('name')}\" · {info.get('link') or info.get('id')}")
                state, msg = fb.describe_status(fb.video_status(row["fb_id"], page))
                print(f"   video id {row['fb_id']}: {msg}")
            except Exception as e:
                print(f"== {page['name']}: không hỏi được Facebook: {e}")

if __name__ == "__main__":
    main()
