"""Đăng video lên Facebook Page qua Graph API."""
import os
import time
import requests
import config as C

GRAPH = f"https://graph.facebook.com/{C.FB_GRAPH_VERSION}"


class FBError(RuntimeError):
    def __init__(self, msg, data=None):
        super().__init__(msg)
        self.data = data or {}  # phần "error" Facebook trả về (có thể chứa error_data với vị trí đúng cần gửi tiếp)


class _StaleSession(Exception):
    """Phiên upload đã lưu không dùng được nữa (hết hạn/khác file): phải upload lại từ đầu."""


def _check(r):
    try:
        data = r.json()
    except ValueError:
        r.raise_for_status()
        return {}
    if r.status_code >= 400 or (isinstance(data, dict) and "error" in data):
        err = data.get("error", data) if isinstance(data, dict) else data
        if isinstance(err, dict) and err.get("code") == 190:
            raise FBError(
                "Token Facebook đã hết hạn hoặc không hợp lệ.\n"
                "   Token lấy thẳng từ Graph API Explorer chỉ sống khoảng 1-2 giờ.\n"
                "   Cách sửa: lấy token mới từ Graph API Explorer, rồi chạy\n"
                "     python get_page_token.py <TOKEN_MOI>\n"
                "   và dán token in ra vào .env (token này không hết hạn).\n"
                "   Kiểm tra token hiện tại: python get_page_token.py --check")
        raise FBError(f"Facebook API lỗi ({r.status_code}): {err}", err if isinstance(err, dict) else {})
    return data


def _require(page):
    if not page.get("page_id") or not page.get("token"):
        raise FBError(f"Page '{page['key']}' thiếu page_id hoặc token "
                      f"(kiểm tra pages.json và dòng FB_TOKEN_{page['key'].upper()} trong .env)")


def publish_reel(path, description, page, schedule_ts=None):
    """Reels: 3 bước start -> upload -> finish."""
    _require(page)
    token = page["token"]
    url = f"{GRAPH}/{page['page_id']}/video_reels"
    start = _check(requests.post(url, data={
        "upload_phase": "start", "access_token": token}, timeout=60))
    video_id = start["video_id"]
    upload_url = start.get("upload_url") or \
        f"https://rupload.facebook.com/video-upload/{C.FB_GRAPH_VERSION}/{video_id}"

    size = os.path.getsize(path)
    with open(path, "rb") as f:
        _check(requests.post(upload_url, data=f, timeout=1800, headers={
            "Authorization": f"OAuth {token}",
            "offset": "0", "file_size": str(size)}))

    finish = {"upload_phase": "finish", "video_id": video_id,
              "description": description, "access_token": token}
    if schedule_ts:
        finish.update(video_state="SCHEDULED", scheduled_publish_time=str(int(schedule_ts)))
    else:
        finish["video_state"] = "PUBLISHED"
    res = _check(requests.post(url, data=finish, timeout=120))
    if isinstance(res, dict) and res.get("success") is False:
        raise FBError(f"Facebook từ chối bước hoàn tất Reel: {res}")
    return video_id


def publish_video(path, title, description, page, schedule_ts=None, tag=None, hooks=None):
    """Video thường, upload theo từng phần: chịu được file nhiều GB, mạng lỗi chỉ gửi lại phần bị lỗi.
    hooks = {"load": ..., "save": ..., "clear": ...} giúp NHỚ phiên upload: bấm Ctrl+C, tắt máy hay lỗi mạng rồi
    chạy lại thì upload tiếp từ chỗ dở, không về 0%. Phiên cũ hết hạn thì tự upload lại từ đầu."""
    try:
        return _publish_video(path, title, description, page, schedule_ts, tag, hooks, allow_resume=True)
    except _StaleSession:
        if hooks:
            hooks["clear"]()
        print(f"   ↩️  {'[' + tag + '] ' if tag else ''}Phiên upload cũ không dùng được nữa, upload lại từ đầu")
        return _publish_video(path, title, description, page, schedule_ts, tag, hooks, allow_resume=False)


def _publish_video(path, title, description, page, schedule_ts, tag, hooks, allow_resume):
    _require(page)
    token = page["token"]
    size = os.path.getsize(path)
    mtime = int(os.path.getmtime(path))
    if size > C.FB_MAX_BYTES:
        raise FBError(f"File {size / 1024**3:.1f}GB vượt giới hạn 10GB của Facebook.")
    url = f"https://graph-video.facebook.com/{C.FB_GRAPH_VERSION}/{page['page_id']}/videos"
    tok = {"access_token": token}
    prefix = f"[{tag}] " if tag else ""

    info = hooks["load"]() if (hooks and allow_resume) else None
    resumed = bool(info and info.get("size") == size and info.get("mtime") == mtime
                   and info.get("page_id") == page["page_id"] and int(info.get("start", 0)) <= size)
    if resumed:
        session, video_id = info["session"], info["video_id"]
        start, end = int(info["start"]), int(info["end"])
        print(f"   ↪️  {prefix}Tiếp tục upload dở từ {start / max(size, 1) * 100:.0f}% (không phải làm lại từ đầu)")
    else:
        st = _check(requests.post(url, data={**tok, "upload_phase": "start", "file_size": str(size)}, timeout=60))
        session, video_id = st["upload_session_id"], st["video_id"]
        start, end = int(st["start_offset"]), int(st["end_offset"])
        print(f"   📦 {prefix}File {size / 1024**3:.2f}GB, upload theo từng phần (Facebook quy định kích thước mỗi phần)")

    def remember():
        if hooks:
            hooks["save"]({"session": session, "video_id": video_id, "start": start, "end": end,
                           "size": size, "mtime": mtime, "page_id": page["page_id"]})

    remember()
    start0, t0 = start, time.time()
    sess = requests.Session()  # mỗi lần upload một kết nối riêng, dùng lại cho các phần (an toàn khi chạy song song)
    next_mark = (int(start / max(size, 1) * 100 // 5) + 1) * 5
    progressed, resyncs = False, 0
    retries = max(1, C.FB_CHUNK_RETRIES)

    with open(path, "rb") as fh:
        while start < end:
            fh.seek(start)
            chunk = fh.read(end - start)
            t_chunk = time.time()
            # Mỗi phần chỉ vài MB: nếu im lặng quá lâu thì là đứt kết nối, thử lại ngay thay vì chờ 10 phút
            timeout = (15, max(60, len(chunk) / 100_000))
            res, moved = None, False
            for attempt in range(1, retries + 1):
                try:
                    res = _check(sess.post(url, timeout=timeout, data={
                        **tok, "upload_phase": "transfer", "upload_session_id": session,
                        "start_offset": str(start)},
                        files={"video_file_chunk": ("chunk", chunk, "application/octet-stream")}))
                    break
                except (requests.RequestException, FBError) as e:
                    if isinstance(e, FBError):
                        ed = (e.data or {}).get("error_data") or {}
                        if "start_offset" in ed and "end_offset" in ed and resyncs < 20:
                            # Facebook báo vị trí đúng cần gửi tiếp (vd phần trước đã nhận nhưng ta chưa nhận được phản hồi)
                            start, end = int(ed["start_offset"]), int(ed["end_offset"])
                            resyncs += 1
                            moved = True
                            break
                        if resumed and not progressed:
                            raise _StaleSession() from e
                    if attempt == retries:
                        raise
                    wait = min(60, 5 * attempt)
                    print(f"   ⚠️  {prefix}lỗi phần {start}: {str(e)[:150]}. Thử lại sau {wait}s...")
                    time.sleep(wait)
            if moved:
                remember()
                continue
            progressed = True
            start, end = int(res["start_offset"]), int(res["end_offset"])
            remember()
            pct = start / size * 100 if size else 100
            now_bps = len(chunk) / max(time.time() - t_chunk, 0.001)           # tốc độ của phần vừa gửi
            avg_bps = (start - start0) / max(time.time() - t0, 1)             # tốc độ trung bình của lần chạy này
            eta = (size - start) / max(avg_bps, 1)
            eta_txt = f"{int(eta // 3600)}g{int(eta % 3600 // 60):02d}p" if eta >= 3600 else f"{int(eta // 60)} phút"
            line = (f"{pct:5.1f}%  phần {len(chunk) / 1024**2:.0f}MB · hiện {now_bps / 1024**2:.1f} MB/s · "
                    f"trung bình {avg_bps / 1024**2:.1f} MB/s · còn khoảng {eta_txt}")
            if tag:  # chạy song song: in từng dòng mỗi 5% để 2 tiến độ không đè lên nhau
                if pct >= next_mark:
                    print(f"   ⬆️  {prefix}{line}", flush=True)
                    next_mark = (int(pct // 5) + 1) * 5
            else:
                print(f"\r   ⬆️  {line}   ", end="", flush=True)
    if not tag:
        print()

    fin = {**tok, "upload_phase": "finish", "upload_session_id": session,
           "title": title, "description": description}
    if schedule_ts:
        fin.update(published="false", scheduled_publish_time=str(int(schedule_ts)))
    for attempt in range(1, 4):  # upload mất hàng giờ rồi, đừng bỏ phí chỉ vì đứt mạng đúng bước cuối
        try:
            res = _check(requests.post(url, data=fin, timeout=300))
            break
        except requests.RequestException as e:
            if attempt == 3:
                raise
            print(f"   ⚠️  {prefix}lỗi bước hoàn tất: {str(e)[:150]}. Thử lại sau {10 * attempt}s...")
            time.sleep(10 * attempt)
        except FBError as e:
            if resumed and not progressed:
                raise _StaleSession() from e
            raise
    if isinstance(res, dict) and res.get("success") is False:
        raise FBError(f"Facebook từ chối bước hoàn tất video: {res}")
    if hooks:
        hooks["clear"]()
    return video_id


def post_comment(video_id, text, page):
    """Bình luận dưới video bằng danh nghĩa Page (cần quyền pages_manage_engagement)."""
    _require(page)
    res = _check(requests.post(f"{GRAPH}/{video_id}/comments", timeout=60, data={
        "message": text, "access_token": page["token"]}))
    return res.get("id")


def page_info(page):
    """Kiểm tra token có truy cập được Page không và cho biết Page thật sự là Page nào."""
    _require(page)
    return _check(requests.get(f"{GRAPH}/{page['page_id']}", params={
        "fields": "id,name,link", "access_token": page["token"]}, timeout=30))


def video_status(video_id, page):
    params = {"access_token": page["token"]}
    try:
        return _check(requests.get(f"{GRAPH}/{video_id}", timeout=30, params={
            **params, "fields": "status,permalink_url,published,scheduled_publish_time"}))
    except FBError:  # một số loại video không có đủ các trường trên
        return _check(requests.get(f"{GRAPH}/{video_id}", timeout=30, params={
            **params, "fields": "status,permalink_url"}))


def _errors(st):
    out = []
    for key in ("uploading_phase", "processing_phase", "publishing_phase"):
        ph = st.get(key)
        if isinstance(ph, dict):
            for e in ph.get("errors") or []:
                out.append(f"{key}: {e.get('message') or e}")
    return out


def describe_status(info):
    """Chuyển trạng thái Facebook trả về thành (state, thông báo tiếng Việt).
    state: ready | processing | scheduled | hidden | error"""
    st = info.get("status") or {}
    vs = st.get("video_status", "")
    link = info.get("permalink_url")
    link = f"https://www.facebook.com{link}" if link and link.startswith("/") else link
    errs = _errors(st)
    if vs == "error" or errs:
        return "error", "Facebook xử lý video bị LỖI: " + ("; ".join(errs) or "không rõ lý do") + \
            "\n     Hay gặp: định dạng video không hợp lệ, hoặc vướng bản quyền (nhạc/phim của người khác)."
    sched = info.get("scheduled_publish_time")
    if sched:
        try:
            from datetime import datetime
            if float(sched) > time.time():
                return "scheduled", f"Đã HẸN GIỜ, chưa hiện công khai. Sẽ đăng lúc {datetime.fromtimestamp(float(sched)):%d/%m/%Y %H:%M}." \
                    "\n     Xem trong: Meta Business Suite > Nội dung > Bài viết đã lên lịch."
        except (TypeError, ValueError):
            pass
    if vs == "ready":
        if info.get("published") is False:
            return "hidden", "Video đã xử lý xong nhưng ĐANG Ở TRẠNG THÁI CHƯA CÔNG KHAI (nháp)."
        return "ready", f"Đã xử lý xong và đã đăng. {link or ''}".strip()
    prog = st.get("processing_progress")
    pct = f" ({prog}%)" if isinstance(prog, (int, float)) else ""
    return "processing", f"Facebook ĐANG XỬ LÝ video{pct}, chưa hiện trên Page. " \
        "Video dài có thể mất 30-60 phút hoặc hơn." + (f"\n     Link: {link}" if link else "")


def wait_status(video_id, page, seconds):
    """Hỏi Facebook vài lần sau khi upload. Trả về (state, message). Không bao giờ ném lỗi."""
    deadline = time.time() + max(0, seconds)
    state, msg = "processing", "chưa kiểm tra được trạng thái"
    while True:
        try:
            state, msg = describe_status(video_status(video_id, page))
        except Exception as e:
            state, msg = "processing", f"chưa hỏi được trạng thái ({e})"
        if state != "processing" or time.time() >= deadline:
            return state, msg
        time.sleep(10)
