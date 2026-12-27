"""Lấy Page token dài hạn (không hết hạn) và kiểm tra token.

Cách dùng:
  1. Vào Graph API Explorer, chọn app, xin quyền:
     pages_show_list, pages_read_engagement, pages_manage_posts
  2. Bấm Generate Access Token, copy token đó.
  3. python get_page_token.py <USER_TOKEN>      # đổi sang Page token không hết hạn
     python get_page_token.py --check           # kiểm tra FB_PAGE_TOKEN trong .env
"""
import json
import re
import sys
from datetime import datetime
import requests
import config as C

REQUIRED = ["pages_show_list", "pages_read_engagement", "pages_manage_posts"]
G = f"https://graph.facebook.com/{C.FB_GRAPH_VERSION}"


def need_app():
    if not C.FB_APP_ID or not C.FB_APP_SECRET:
        sys.exit("Cần điền FB_APP_ID và FB_APP_SECRET trong .env")


def describe(token):
    """Hỏi Facebook token này thuộc loại gì, hết hạn khi nào."""
    d = requests.get(f"{G}/debug_token", params={
        "input_token": token, "access_token": f"{C.FB_APP_ID}|{C.FB_APP_SECRET}"},
        timeout=30).json().get("data", {})
    if not d:
        return "không kiểm tra được"
    if not d.get("is_valid"):
        return "❌ KHÔNG hợp lệ / đã hết hạn"
    exp = d.get("expires_at", 0)
    kind = d.get("type", "?")
    scopes = d.get("scopes", [])
    when = "✅ không hết hạn" if exp == 0 else f"⚠️  hết hạn lúc {datetime.fromtimestamp(exp):%d/%m/%Y %H:%M}"
    text = f"{kind}, {when}, quyền: {', '.join(scopes)}"
    missing = [x for x in REQUIRED if x not in scopes]
    if missing:
        text += (f"\n  ❌ THIẾU QUYỀN: {', '.join(missing)} -> token này KHÔNG đăng bài được."
                 "\n     Vào Graph API Explorer, thêm quyền còn thiếu, Generate Access Token lại rồi chạy lại lệnh này.")
    else:
        text += "\n  ✅ Đủ quyền đăng bài"
    return text


if len(sys.argv) != 2:
    sys.exit(__doc__)
need_app()

if sys.argv[1] == "--check":
    for p in C.PAGES:
        if not p["token"]:
            print(f"{p['name']} ({p['key']}): ❌ chưa có token")
        else:
            print(f"{p['name']} ({p['key']}): {describe(p['token'])}")
    sys.exit(0)

# 1. User token ngắn hạn -> dài hạn (60 ngày)
r = requests.get(f"{G}/oauth/access_token", params={
    "grant_type": "fb_exchange_token", "client_id": C.FB_APP_ID,
    "client_secret": C.FB_APP_SECRET, "fb_exchange_token": sys.argv[1]}, timeout=30).json()
if "access_token" not in r:
    sys.exit(f"Lỗi đổi token (token copy sai hoặc đã hết hạn?): {r}")

# 2. Từ User token dài hạn lấy Page token (không hết hạn)
pages = requests.get(f"{G}/me/accounts", params={
    "access_token": r["access_token"], "fields": "id,name,access_token"}, timeout=30).json()
if not pages.get("data"):
    sys.exit(f"Không thấy Page nào. Bạn có phải admin Page và đã cấp quyền pages_show_list chưa? {pages}")

def slug(name):
    import unicodedata
    t = unicodedata.normalize("NFD", name).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "_", t).strip("_")[:20] or "page"


snippet = []
for p in pages["data"]:
    key = slug(p["name"])
    print(f"\nPage: {p['name']}  ->  {describe(p['access_token'])}")
    print("  # Dùng 1 Page: dán vào .env")
    print(f"  FB_PAGE_ID={p['id']}")
    print(f"  FB_PAGE_TOKEN={p['access_token']}")
    print("  # Dùng nhiều Page: dán vào .env")
    print(f"  FB_TOKEN_{key.upper()}={p['access_token']}")
    snippet.append({"key": key, "name": p["name"], "page_id": p["id"], "brand": f"brand_{key}.md"})

print("\n# Dùng nhiều Page: nội dung mẫu cho file pages.json (xoá Page không dùng, Page đầu là Page chính):")
print(json.dumps(snippet, ensure_ascii=False, indent=2))
print("\nKhông gửi token cho ai (kể cả chụp màn hình hay dán vào chat), ai có token là đăng được lên Page của bạn.")
