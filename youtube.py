"""Đăng video lên YouTube (Shorts) bằng YouTube Data API v3.

Cài đặt một lần (xem README, mục "Đăng lên YouTube"):
  1. Tạo dự án trên Google Cloud, bật "YouTube Data API v3", tạo OAuth client loại "Desktop app",
     tải file JSON về, đổi tên thành client_secret.json, bỏ vào thư mục dự án.
  2. Trong .env: YT_ENABLED=true và YT_MADE_FOR_KIDS=false (hoặc true, tuỳ nội dung của bạn).
  3. Chạy: python main.py ytlogin  (mở trình duyệt để đăng nhập kênh YouTube, chỉ làm một lần).

Video dọc dưới 3 phút được YouTube tự xếp vào Shorts. Video hẹn giờ được tải lên ở chế độ riêng tư kèm giờ công khai
(publishAt): đến giờ YouTube tự công khai, máy không cần bật."""
import json
import random
import re
import socket
import time
from datetime import datetime, timezone
from pathlib import Path

import config as C

SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.readonly"]
RETRY_STATUS = (500, 502, 503, 504)


class YTError(Exception):
    pass


def _libs():
    import importlib.util
    for mod in ("googleapiclient", "google_auth_oauthlib", "google.oauth2"):
        try:
            ok = importlib.util.find_spec(mod) is not None
        except ModuleNotFoundError:
            ok = False
        if not ok:
            raise YTError("Chưa cài thư viện YouTube. Chạy: pip install -r requirements.txt")


def secret_path():
    return Path(C.YT_CLIENT_SECRET).expanduser() if Path(C.YT_CLIENT_SECRET).is_absolute() else C.ROOT / C.YT_CLIENT_SECRET


def token_path():
    return Path(C.YT_TOKEN).expanduser() if Path(C.YT_TOKEN).is_absolute() else C.ROOT / C.YT_TOKEN


def credentials(interactive=False):
    """Lấy quyền đăng video. interactive=True mở trình duyệt để đăng nhập (lệnh ytlogin)."""
    _libs()
    from google.auth.exceptions import RefreshError
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    tok = token_path()
    creds = None
    if tok.exists() and not interactive:
        creds = Credentials.from_authorized_user_file(str(tok), SCOPES)
        if creds.valid:
            return creds
        if creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
                tok.write_text(creds.to_json(), encoding="utf-8")
                return creds
            except RefreshError:
                raise YTError("Phiên đăng nhập YouTube đã hết hạn hoặc bị thu hồi. Chạy lại: python main.py ytlogin\n"
                              "   (Nếu bị hết hạn sau đúng 7 ngày: vào Google Cloud > Google Auth Platform > Audience, "
                              "bấm 'Publish app' để chuyển sang In production.)")
    if not interactive:
        raise YTError("Chưa đăng nhập YouTube. Chạy: python main.py ytlogin")
    sec = secret_path()
    if not sec.exists():
        raise YTError(f"Không thấy file {sec}. Tải OAuth client (Desktop app) từ Google Cloud, "
                      "đổi tên thành client_secret.json và bỏ vào thư mục dự án.")
    flow = InstalledAppFlow.from_client_secrets_file(str(sec), SCOPES)
    creds = flow.run_local_server(port=0, prompt="consent", open_browser=True,
                                  authorization_prompt_message="🌐 Đang mở trình duyệt để đăng nhập YouTube...\n"
                                                               "   Nếu không tự mở, copy link này vào trình duyệt: {url}",
                                  success_message="Đã đăng nhập xong. Bạn có thể đóng tab này và quay lại Terminal.")
    tok.write_text(creds.to_json(), encoding="utf-8")
    return creds


def _service(creds=None):
    _libs()
    from googleapiclient.discovery import build
    return build("youtube", "v3", credentials=creds or credentials(), cache_discovery=False)


def channel_info(yt=None):
    yt = yt or _service()
    items = yt.channels().list(part="snippet,statistics", mine=True).execute().get("items", [])
    if not items:
        raise YTError("Tài khoản Google này chưa có kênh YouTube. Mở youtube.com, tạo kênh rồi chạy lại ytlogin.")
    it = items[0]
    return {"id": it["id"], "title": it["snippet"]["title"],
            "subs": it.get("statistics", {}).get("subscriberCount"), "url": f"https://www.youtube.com/channel/{it['id']}"}


def login():
    creds = credentials(interactive=True)
    info = channel_info(_service(creds))
    print(f"✅ Đã đăng nhập kênh YouTube: \"{info['title']}\"  ({info['url']})")
    print(f"   Đã lưu quyền đăng vào {token_path().name}. Không cần đăng nhập lại.")
    return info


# ---------- chuẩn bị nội dung ----------
def clean_title(t):
    """YouTube: tiêu đề tối đa 100 ký tự, không có dấu < >."""
    t = re.sub(r"[<>]", "", re.sub(r"\s+", " ", t or "")).strip() or "Video"
    return t if len(t) <= 100 else t[:99].rstrip() + "…"


def clean_description(text, hashtags=()):
    text = re.sub(r"[<>]", "", text or "").strip()
    tags = " ".join(dict.fromkeys(h if h.startswith("#") else "#" + h for h in hashtags if h))
    if "#shorts" not in tags.lower():
        tags = (tags + " #Shorts").strip()
    out = f"{text}\n\n{tags}".strip()
    while len(out.encode("utf-8")) > 4900:  # giới hạn 5000 byte
        out = out[:-50]
    return out


def clean_tags(hashtags=(), extra=()):
    out, total = [], 0
    for h in list(hashtags) + list(extra):
        t = re.sub(r"[<>,]", "", h.lstrip("#")).strip()
        if t and t not in out and total + len(t) + 1 <= 480:
            out.append(t)
            total += len(t) + 1
    return out


def publish_at_iso(when):
    """Giờ công khai theo chuẩn YouTube (UTC). None nếu đăng ngay hoặc giờ đã qua."""
    if not when:
        return None
    w = when if isinstance(when, datetime) else datetime.fromtimestamp(when)
    if w.timestamp() < time.time() + 120:
        return None
    return w.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def build_body(title, description, tags, when=None, made_for_kids=False, category=None):
    pub = publish_at_iso(when)
    status = {"privacyStatus": "private" if pub else "public", "selfDeclaredMadeForKids": bool(made_for_kids),
              "embeddable": True}
    if pub:
        status["publishAt"] = pub
    return {"snippet": {"title": clean_title(title), "description": description, "tags": tags,
                        "categoryId": str(category or C.YT_CATEGORY), "defaultLanguage": "vi", "defaultAudioLanguage": "vi"},
            "status": status}


def _explain(e):
    """Đổi lỗi của YouTube thành lời giải thích dễ hiểu."""
    try:
        data = json.loads(e.content.decode("utf-8"))
        err = data.get("error", {})
        reason = (err.get("errors") or [{}])[0].get("reason", "")
        msg = err.get("message", "")
    except Exception:
        reason, msg = "", str(e)
    code = getattr(getattr(e, "resp", None), "status", 0)
    hints = {
        "quotaExceeded": "Hết hạn mức API hôm nay (hạn mức mới có lúc 0 giờ theo giờ California, tức khoảng 14 đến 15 giờ chiều ở Việt Nam). "
                         "Chạy lại approve sau giờ đó.",
        "uploadLimitExceeded": "Kênh đã đăng quá số video YouTube cho phép trong ngày. Để mai đăng tiếp.",
        "youtubeSignupRequired": "Tài khoản Google này chưa có kênh YouTube. Tạo kênh trên youtube.com rồi chạy ytlogin.",
        "forbidden": "Tài khoản không có quyền đăng lên kênh này. Chạy lại ytlogin và chọn đúng kênh.",
        "invalidPublishAt": "Giờ hẹn không hợp lệ (phải ở tương lai).",
        "accessNotConfigured": "Dự án Google Cloud chưa bật 'YouTube Data API v3'.",
    }
    hint = hints.get(reason) or ("Phiên đăng nhập hết hạn, chạy lại: python main.py ytlogin" if code == 401 else "")
    return f"YouTube báo lỗi {code} {reason}: {msg}" + (f"\n   👉 {hint}" if hint else "")


def upload(path, title, description, tags, when=None, made_for_kids=False, notify=None, log=print):
    """Tải video lên kênh. Trả về video id. Upload theo từng phần, mạng chập chờn thì tự thử lại."""
    from googleapiclient.errors import HttpError
    from googleapiclient.http import MediaFileUpload
    path = Path(path)
    yt = _service()
    body = build_body(title, description, tags, when, made_for_kids)
    media = MediaFileUpload(str(path), mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True)
    req = yt.videos().insert(part="snippet,status", body=body, media_body=media,
                             notifySubscribers=C.YT_NOTIFY if notify is None else notify)
    resp, tries, last = None, 0, -1
    while resp is None:
        try:
            st, resp = req.next_chunk()
            if st:
                pct = int(st.progress() * 100)
                if pct // 25 != last // 25:
                    log(f"     YouTube {pct}%")
                last = pct
        except HttpError as e:
            if e.resp.status in RETRY_STATUS and tries < 8:
                tries += 1
                time.sleep(min(60, 2 ** tries + random.random()))
                continue
            raise YTError(_explain(e))
        except (OSError, socket.timeout, ConnectionError) as e:
            if tries < 8:
                tries += 1
                log(f"     mạng chập chờn ({e}), thử lại lần {tries}...")
                time.sleep(min(60, 2 ** tries + random.random()))
                continue
            raise YTError(f"Mất mạng khi tải lên YouTube: {e}")
    vid = resp.get("id")
    if not vid:
        raise YTError(f"YouTube không trả về video id: {resp}")
    return vid, body


def video_state(vid):
    """Hỏi YouTube video đã xử lý xong chưa, có bị từ chối không."""
    try:
        items = _service().videos().list(part="status,processingDetails", id=vid).execute().get("items", [])
    except Exception as e:
        return "unknown", f"chưa hỏi được trạng thái ({e})"
    if not items:
        return "unknown", "YouTube chưa thấy video (đang xử lý)"
    s = items[0]["status"]
    if s.get("uploadStatus") in ("rejected", "failed"):
        return "error", f"bị từ chối: {s.get('rejectionReason') or s.get('failureReason')}"
    if s.get("publishAt"):
        return "scheduled", f"đã hẹn công khai lúc {s['publishAt']} (UTC)"
    return "ok", f"trạng thái {s.get('privacyStatus')}, {s.get('uploadStatus')}"
