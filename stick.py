"""Dựng video hoạt hình NGƯỜI QUE hoàn toàn bằng code (không cần AI hình ảnh, không có bản quyền hình).
- Nhảy dance: 3 người que nhảy theo nhịp nhạc, nhạc dance gốc do chương trình tự tạo (music.py).
- Kể chuyện: AI viết kịch bản (hoặc bạn tự viết), người que diễn theo từng cảnh, giọng kể + nhạc nền + phụ đề."""
import json
import math
import random
import re
import subprocess
import time
import wave
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
import numpy as np

import config as C
import gags
import music
import recap
import render
import subs

W, H = 1080, 1920
STORY_GROUND = 1230   # chân nhân vật: nhân vật to (cao ~650px) nằm giữa khung, tên ở ngay dưới, phụ đề nằm thấp hơn nữa
FPS = int(getattr(C, "STICK_FPS", 30))
PALETTE = {"red": (255, 85, 85), "blue": (70, 165, 245), "green": (95, 195, 110), "orange": (255, 170, 40),
           "purple": (175, 80, 195), "pink": (245, 105, 150), "yellow": (255, 235, 80), "white": (250, 250, 250),
           "cyan": (60, 220, 230), "rust": (226, 112, 48), "gold": (250, 190, 50), "black": (35, 35, 40), "brown": (165, 110, 62), "gray": (150, 155, 165)}
ACTIONS = ["idle", "walk", "run", "wave", "jump", "dance", "think", "talk", "cry", "laugh", "fall", "point",
           "surprise", "sit", "clap"]
BACKGROUNDS = ["park", "street", "indoor", "night", "beach", "winter", "rain"]
SIDES = {"left": 0.27, "center": 0.5, "right": 0.73}
SIDES3 = {"left": 0.245, "center": 0.5, "right": 0.755}   # ba nhân vật: giãn ra một chút cho khỏi chồng nhau

# ---- kích thước cơ thể (đơn vị s) ----
HEADR, NECK, TORSO, UARM, LARM, THIGH, SHIN = 1.12, 0.3, 1.85, 1.15, 1.05, 1.25, 1.25   # đầu to, thân ngắn kiểu chibi


# ============================================================ tiện ích
def mix(a, b, k):
    return tuple(int(a[i] * (1 - k) + b[i] * k) for i in range(3))


def smooth(p):
    p = max(0.0, min(1.0, p))
    return p * p * (3 - 2 * p)


_fonts = {}


def font(size):
    """Phông có tiếng Việt: thử phông của macOS rồi tới phông của Linux. Không có thì trả None (bỏ qua bóng thoại)."""
    if size in _fonts:
        return _fonts[size]
    cands = [getattr(C, "STICK_FONT", ""), "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
             "/System/Library/Fonts/Supplemental/Arial.ttf", "/Library/Fonts/Arial.ttf",
             "/System/Library/Fonts/Helvetica.ttc", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
             "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    f = None
    for p in cands:
        if p and Path(p).exists():
            try:
                f = ImageFont.truetype(p, size)
                break
            except OSError:
                continue
    _fonts[size] = f
    return f


def gradient(top, bottom, h=H, w=W):
    arr = np.linspace(0, 1, h)[:, None, None]
    img = (np.array(top)[None, None, :] * (1 - arr) + np.array(bottom)[None, None, :] * arr)
    return Image.fromarray(np.repeat(img, w, axis=1).astype("uint8"), "RGB")


def wrap(dr, text, f, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if dr.textlength(t, font=f) <= width or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    return lines + ([cur] if cur else [])


def text_outline(dr, xy, text, f, fill=(255, 255, 255), outline=(20, 20, 30), width=5, anchor="mm"):
    if f is None:
        return
    dr.text(xy, text, font=f, fill=fill, anchor=anchor, stroke_width=width, stroke_fill=outline)


# ============================================================ người que
def base():
    return dict(torso=0, neck=0, lu=-8, ll=-8, ru=8, rl=8, lt=-4, ls=-4, rt=4, rs=4, dy=0.0, dx=0.0, rot=0.0)


def P(**kw):
    p = base()
    p.update(kw)
    return p


def dirv(a):
    r = math.radians(a)
    return math.sin(r), math.cos(r)


def build(pose, x, ground, s, facing=1):
    """Tính toạ độ các khớp. Góc tính theo kim đồng hồ từ hướng xuống (0 = xuống, 90 = sang phải, 180 = lên).
    Chân luôn chạm đất: hông tự hạ xuống khi gập gối."""
    F = facing

    def d(a):
        return dirv(a * F)

    def leg(a1, a2):
        k = (d(a1)[0] * THIGH, d(a1)[1] * THIGH)
        return k, (k[0] + d(a2)[0] * SHIN, k[1] + d(a2)[1] * SHIN)

    lk, lf = leg(pose["lt"], pose["ls"])
    rk, rf = leg(pose["rt"], pose["rs"])
    low = max(lf[1], rf[1])
    hip = (x + pose["dx"] * s, ground - low * s + pose["dy"] * s)

    def at(v, o=hip):
        return (o[0] + v[0] * s, o[1] + v[1] * s)

    td = dirv((180 - pose["torso"]) * F)
    sh = (hip[0] + td[0] * TORSO * s, hip[1] + td[1] * TORSO * s)
    nd = dirv((180 - pose["torso"] - pose["neck"]) * F)
    head = (sh[0] + nd[0] * (NECK + HEADR) * s, sh[1] + nd[1] * (NECK + HEADR) * s)

    def arm(a1, a2):
        e = (sh[0] + d(a1)[0] * UARM * s, sh[1] + d(a1)[1] * UARM * s)
        return e, (e[0] + d(a2)[0] * LARM * s, e[1] + d(a2)[1] * LARM * s)

    le, lh = arm(pose["lu"], pose["ll"])
    re_, rh = arm(pose["ru"], pose["rl"])
    pts = dict(hip=hip, sh=sh, head=head, lk=at(lk), lf=at(lf), rk=at(rk), rf=at(rf), le=le, lh=lh, re=re_, rh=rh)
    if pose["rot"]:  # ngã: xoay cả người quanh bàn chân
        th = math.radians(pose["rot"] * F)
        px, py = x, ground
        c, sn = math.cos(th), math.sin(th)
        for k, (a, b) in list(pts.items()):
            a, b = a - px, b - py
            pts[k] = (px + a * c - b * sn, py + a * sn + b * c)
    return pts


SKIN_TONES = [(255, 218, 182), (244, 196, 156), (226, 170, 126), (196, 140, 98)]
_HAIRS = ["spiky", "pony", "bob", "bun", "cap", "tuft", "curly"]
LOOKS = {
    "tí tếu": dict(hair="spiky", hc=(45, 35, 40), skin=0, pants=(50, 65, 120)),
    "mít ướt": dict(hair="pony", hc=(105, 58, 35), skin=1, pants=(70, 60, 85), bow=True),
    "bé na": dict(hair="bob", hc=(25, 25, 32), skin=0, pants=(235, 195, 60), bow=True),
    "bác bảo vệ": dict(hair="cap", hc=(55, 65, 100), skin=2, pants=(50, 55, 70), mustache=True),
    "cô giáo hoa": dict(hair="bun", hc=(120, 65, 45), skin=1, pants=(80, 60, 110), glasses=True),
    "ông nội": dict(hair="bald", hc=(238, 238, 238), skin=1, pants=(95, 80, 65), glasses=True, mustache=True),
}


def look_for(name, idx=0):
    """Kiểu tóc, màu da, quần áo của từng nhân vật: tên quen thì có kiểu riêng, tên lạ thì chọn theo tên để luôn giống nhau."""
    n = str(name).lower()
    for key, lk in LOOKS.items():
        if key in n:
            return lk
    h = sum(map(ord, n)) + int(idx)
    return dict(hair=_HAIRS[h % len(_HAIRS)], hc=[(45, 35, 40), (110, 65, 35), (30, 30, 35), (205, 145, 60)][(h // 7) % 4],
                skin=(h // 3) % 4, pants=[(50, 65, 120), (70, 70, 80), (95, 65, 50), (50, 90, 80)][(h // 5) % 4])


def _seg(dr, a, b, wd, fill):
    dr.line([a, b], fill=fill, width=max(1, int(wd)))
    for p in (a, b):
        dr.ellipse([p[0] - wd / 2, p[1] - wd / 2, p[0] + wd / 2, p[1] + wd / 2], fill=fill)


def draw_person(dr, pts, color, s, face="smile", mouth=0.0, facing=1, tears=False, t=0.0, look=None):
    """Bé hoạt hình: đầu to, tóc, áo màu của nhân vật, quần, giày, tay chân có viền. Khung xương và các động tác giữ nguyên."""
    look = look or look_for("", sum(color))
    ink = (25, 25, 35)
    ow = max(4, int(0.09 * s)) if C.STICK_OUTLINE else 0
    skin = SKIN_TONES[look.get("skin", 0) % 4]
    pants = look.get("pants", (50, 65, 120))
    hc = look.get("hc", (45, 35, 40))
    F = facing
    wl, wt, wa, wf = 0.6 * s, 1.25 * s, 0.44 * s, 0.36 * s

    def part(*ops):
        if ow:
            for op in ops:
                if op[0] == "seg":
                    _seg(dr, op[1], op[2], op[3] + ow, ink)
                else:
                    x0, y0, x1, y1 = op[1]
                    dr.ellipse([x0 - ow / 2, y0 - ow / 2, x1 + ow / 2, y1 + ow / 2], fill=ink)
        for op in ops:
            if op[0] == "seg":
                _seg(dr, op[1], op[2], op[3], op[4])
            else:
                dr.ellipse(op[1], fill=op[2])

    def E(cx, cy, rx, ry, fill):
        return ("ell", (cx - rx, cy - ry, cx + rx, cy + ry), fill)

    hip, sh = pts["hip"], pts["sh"]
    ux, uy = sh[0] - hip[0], sh[1] - hip[1]
    ul = math.hypot(ux, uy) or 1.0
    ux, uy = ux / ul, uy / ul            # hướng từ hông lên vai
    nx, ny = -uy, ux                     # vuông góc với thân
    shoe_col = mix(color, (255, 255, 255), 0.82)
    sole = (205, 205, 215)
    for a, b, c_ in (("lk", "lf", "l"), ("rk", "rf", "r")):  # chân + tất + giày
        k, f = pts[a], pts[b]
        sock = (f[0] + (k[0] - f[0]) * 0.3, f[1] + (k[1] - f[1]) * 0.3)
        part(("seg", hip, k, wl, pants), ("seg", k, f, wl * 0.9, skin), ("seg", f, sock, wl * 0.92, (250, 250, 250)),
             E(f[0] + F * 0.2 * s, f[1] - 0.1 * s, 0.4 * s, 0.17 * s, sole),
             E(f[0] + F * 0.18 * s, f[1] - 0.17 * s, 0.38 * s, 0.22 * s, shoe_col))
        tc = (f[0] + F * 0.36 * s, f[1] - 0.14 * s)     # mũi giày có màu của áo
        dr.ellipse([tc[0] - 0.13 * s, tc[1] - 0.1 * s, tc[0] + 0.13 * s, tc[1] + 0.1 * s], fill=color)
    part(("seg", hip, sh, wt, color), E(hip[0], hip[1], 0.5 * wt, 0.36 * wt, pants))  # thân + quần đùi
    # chi tiết áo: nếp áo, gấu áo, thắt lưng
    bw = wt * 0.46
    for fr, ln in ((0.55, 0.22), (0.68, 0.14)):
        cx_, cy_ = hip[0] + ux * ul * fr + nx * 0.1 * s, hip[1] + uy * ul * fr + ny * 0.1 * s
        dr.line([(cx_ - nx * ln * s, cy_ - ny * ln * s), (cx_ + nx * ln * s * 0.4 + ux * 0.05 * s, cy_ + ny * ln * s * 0.4 + uy * 0.05 * s)],
                fill=mix(color, (0, 0, 0), 0.22), width=max(3, int(0.045 * s)))
    b0 = (hip[0] + ux * 0.3 * s, hip[1] + uy * 0.3 * s)
    dr.polygon([(b0[0] + nx * bw, b0[1] + ny * bw), (b0[0] - nx * bw, b0[1] - ny * bw),
                (b0[0] - nx * bw + ux * 0.14 * s, b0[1] - ny * bw + uy * 0.14 * s), (b0[0] + nx * bw + ux * 0.14 * s, b0[1] + ny * bw + uy * 0.14 * s)],
               fill=mix(pants, (0, 0, 0), 0.35))
    for e_, h_ in (("le", "lh"), ("re", "rh")):  # tay áo, cẳng tay, bàn tay có ngón cái
        e, h = pts[e_], pts[h_]
        sd = -F if e_ == "le" else F        # vai mỗi bên lệch ra khỏi trục thân cho tay không bắt chéo
        so = (sh[0] + nx * sd * 0.3 * wt, sh[1] + ny * sd * 0.3 * wt)
        e = (e[0] + nx * sd * 0.3 * wt, e[1] + ny * sd * 0.3 * wt)
        h = (h[0] + nx * sd * 0.3 * wt, h[1] + ny * sd * 0.3 * wt)
        dx_, dy_ = h[0] - e[0], h[1] - e[1]
        dl = math.hypot(dx_, dy_) or 1.0
        dx_, dy_ = dx_ / dl, dy_ / dl
        th_ = (h[0] - dy_ * 0.2 * s * F + dx_ * 0.1 * s, h[1] + dx_ * 0.2 * s * F + dy_ * 0.1 * s)  # ngón cái
        cuff = (e[0] + (h[0] - e[0]) * 0.18, e[1] + (h[1] - e[1]) * 0.18)
        part(("seg", so, e, wa, color), ("seg", e, h, wf, skin), ("seg", e, cuff, wf * 1.12, mix(color, (255, 255, 255), 0.35)),
             E(th_[0], th_[1], 0.1 * s, 0.1 * s, skin), E(h[0], h[1], 0.23 * s, 0.22 * s, skin))
    hx, hy = pts["head"]
    r = HEADR * s
    hair = look.get("hair", "spiky")
    if hair == "pony":  # đuôi tóc sau gáy
        bx = hx - F * r * 1.0
        part(E(bx, hy + 0.15 * r, 0.38 * r, 0.7 * r, hc))
    elif hair == "bob":
        part(E(hx, hy - 0.1 * r, 1.14 * r, 1.05 * r, hc))
    elif hair == "bun":
        part(E(hx - F * 0.1 * r, hy - 1.1 * r, 0.42 * r, 0.42 * r, hc))
    elif hair == "curly":
        part(*[E(hx + math.cos(math.radians(a)) * 0.95 * r, hy + math.sin(math.radians(a)) * 0.95 * r, 0.38 * r, 0.38 * r, hc)
               for a in (-190, -160, -130, -100, -70, -40, -10)])
    # cổ áo: tam giác da (cổ chữ V) và hai cánh cổ sáng màu
    vx, vy = hx - sh[0], hy - sh[1]
    vl = math.hypot(vx, vy) or 1.0
    vx, vy = vx / vl, vy / vl
    pxn, pyn = -vy, vx
    cw = 0.36 * s
    nk = [(sh[0] + pxn * cw * 0.55 + vx * 0.38 * s, sh[1] + pyn * cw * 0.55 + vy * 0.38 * s),
          (sh[0] - pxn * cw * 0.55 + vx * 0.38 * s, sh[1] - pyn * cw * 0.55 + vy * 0.38 * s),
          (sh[0] - vx * 0.12 * s, sh[1] - vy * 0.12 * s)]
    flap = mix(color, (255, 255, 255), 0.7)
    for sg in (-1, 1):
        dr.polygon([(sh[0] + sg * pxn * cw + vx * 0.12 * s, sh[1] + sg * pyn * cw + vy * 0.12 * s), nk[0 if sg > 0 else 1],
                    (sh[0] - vx * 0.12 * s, sh[1] - vy * 0.12 * s), (sh[0] + sg * pxn * cw * 1.05 - vx * 0.02 * s, sh[1] + sg * pyn * cw * 1.05 - vy * 0.02 * s)],
                   fill=flap)
    dr.polygon(nk, fill=skin)
    part(E(hx - F * 0.92 * r, hy + 0.08 * r, 0.2 * r, 0.26 * r, skin))  # tai phía sau
    part(E(hx, hy, r, r, skin))
    box = [hx - r, hy - r, hx + r, hy + r]

    def spike(a, ln=1.5, wd=15):
        ca = math.radians
        pts_ = [(hx + math.cos(ca(a - wd)) * 0.97 * r, hy + math.sin(ca(a - wd)) * 0.97 * r),
                (hx + math.cos(ca(a)) * ln * r, hy + math.sin(ca(a)) * ln * r),
                (hx + math.cos(ca(a + wd)) * 0.97 * r, hy + math.sin(ca(a + wd)) * 0.97 * r)]
        dr.polygon(pts_, fill=hc)
        if ow:
            dr.line(pts_ + [pts_[0]], fill=ink, width=max(2, ow // 2), joint="curve")

    if hair == "spiky":
        for a in (-155, -125, -95, -65, -35):
            spike(a)
    elif hair == "tuft":
        spike(-100 - F * 8, 1.7, 12)
    def hair_chord(a0, a1):
        if ow:
            dr.chord([box[0] - ow / 2, box[1] - ow / 2, box[2] + ow / 2, box[3] + ow / 2], a0, a1, fill=ink)
        dr.chord(box, a0, a1, fill=hc)

    if hair == "cap":
        hair_chord(188, 352)
        dr.polygon([(hx + F * 0.25 * r, hy - 0.42 * r), (hx + F * 1.45 * r, hy - 0.32 * r), (hx + F * 1.45 * r, hy - 0.12 * r),
                    (hx + F * 0.25 * r, hy - 0.2 * r)], fill=mix(hc, (255, 255, 255), 0.2))
    elif hair != "bald":
        hair_chord(192, 348)
        if hair in ("bob", "pony", "bun"):  # mái ngố
            dr.pieslice([hx - r, hy - r * 1.02, hx + r, hy + r * 0.55], 215, 325, fill=hc)
    else:  # ông nội: vài sợi tóc bạc hai bên tai
        for sx in (-1, 1):
            dr.ellipse([hx + sx * 0.98 * r - 0.16 * r, hy - 0.45 * r, hx + sx * 0.98 * r + 0.16 * r, hy + 0.05 * r], fill=hc)
    if look.get("bow"):
        bx, by = hx - F * 0.55 * r, hy - 0.95 * r
        for sx in (-1, 1):
            dr.polygon([(bx, by), (bx + sx * 0.5 * r, by - 0.3 * r), (bx + sx * 0.5 * r, by + 0.3 * r)], fill=(245, 80, 120))
        dr.ellipse([bx - 0.11 * r, by - 0.11 * r, bx + 0.11 * r, by + 0.11 * r], fill=(210, 50, 90))
    if face not in ("sad", "O") and not tears:  # má hồng
        for sx in (-1, 1):
            bx, by = hx + F * 0.22 * r + sx * 0.62 * r, hy + 0.34 * r
            dr.ellipse([bx - 0.17 * r, by - 0.09 * r, bx + 0.17 * r, by + 0.09 * r], fill=mix(skin, (255, 110, 140), 0.55))
    ex = 0.38 * r
    for sx in (-1, 1):  # mắt nhìn về hướng đang quay
        cx, cy = hx + F * 0.22 * r + sx * ex, hy + 0.05 * r
        er = 0.155 * r
        by_ = cy - er * 1.55
        sl = (0.1 * r * sx) if face == "sad" else 0.0   # mày buồn: đầu mày trong nhích lên
        dr.line([(cx - 0.16 * r, by_ + sl), (cx + 0.16 * r, by_ - sl)], fill=mix(hc, (0, 0, 0), 0.2), width=max(3, int(0.05 * r)))
        if face == "laugh":
            dr.arc([cx - er * 1.4, cy - er, cx + er * 1.4, cy + er * 1.6], 200, 340, fill=ink, width=max(3, int(0.06 * r)))
        else:
            dr.ellipse([cx - er, cy - er, cx + er, cy + er], fill=ink)
            dr.ellipse([cx - er * 0.2, cy - er * 0.8, cx + er * 0.5, cy - er * 0.1], fill=(255, 255, 255))
            dr.ellipse([cx + er * 0.15, cy + er * 0.25, cx + er * 0.5, cy + er * 0.6], fill=(255, 255, 255))
        if look.get("glasses"):
            gr = 0.27 * r
            dr.ellipse([cx - gr, cy - gr, cx + gr, cy + gr], outline=ink, width=max(2, int(0.05 * r)))
    if look.get("glasses"):
        dr.line([(hx + F * 0.22 * r - 0.1 * r, hy + 0.05 * r), (hx + F * 0.22 * r + 0.1 * r, hy + 0.05 * r)], fill=ink, width=max(2, int(0.05 * r)))
    mx, my = hx + F * 0.22 * r, hy + 0.52 * r
    lw = max(3, int(0.07 * r))
    if mouth > 0.15 or face in ("talk", "laugh", "O"):
        mw = 0.34 * r * (1.4 if face == "laugh" else 1.0)
        mh = r * (0.1 + 0.42 * (1.0 if face in ("laugh", "O") else mouth))
        if face == "O":
            mw = 0.2 * r
        dr.ellipse([mx - mw, my - mh / 2, mx + mw, my + mh / 2], fill=ink)
        dr.chord([mx - mw * 0.7, my - mh * 0.1, mx + mw * 0.7, my + mh / 2], 0, 180, fill=(235, 100, 120)) if mh > 0.3 * r else None
    elif face == "sad":
        dr.arc([mx - 0.4 * r, my - 0.05 * r, mx + 0.4 * r, my + 0.5 * r], 200, 340, fill=ink, width=lw)
    else:
        dr.arc([mx - 0.4 * r, my - 0.3 * r, mx + 0.4 * r, my + 0.25 * r], 20, 160, fill=ink, width=lw)
    if look.get("mustache"):
        mc = mix(hc, (0, 0, 0), 0.1) if hair != "bald" else (225, 225, 225)
        for sx in (-1, 1):
            dr.ellipse([mx + sx * 0.2 * r - 0.22 * r, my - 0.3 * r, mx + sx * 0.2 * r + 0.22 * r, my - 0.08 * r], fill=mc, outline=ink)
    if tears:
        for k, sx in enumerate((-1, 1)):
            cx = hx + F * 0.22 * r + sx * ex
            yy = ((t * 260 + k * 90) % 150)
            dr.ellipse([cx - 7, hy + 0.1 * r + yy - 11, cx + 7, hy + 0.1 * r + yy + 11], fill=(110, 190, 255))
    return pts


# ============================================================ hành động (kể chuyện)
def act_pose(action, t):
    w = 2 * math.pi
    p = base()
    if action in ("walk", "run"):
        f, A, fl = (1.5, 28, 38) if action == "walk" else (2.4, 46, 60)
        c = w * f * t
        lt, rt = A * math.sin(c), -A * math.sin(c)
        p.update(lt=lt, ls=lt - fl * max(0, math.cos(c)), rt=rt, rs=rt - fl * max(0, -math.cos(c)),
                 lu=-0.9 * A * math.sin(c), ru=0.9 * A * math.sin(c), torso=14 if action == "run" else 3,
                 dy=-0.05 * abs(math.sin(c)))
        p["ll"] = p["lu"] + (75 if action == "run" else 20)
        p["rl"] = p["ru"] + (75 if action == "run" else 20)
    elif action == "wave":
        p.update(ru=135, rl=135 + 32 * math.sin(w * 3 * t), lu=-10, ll=-10, neck=-4 * math.sin(w * 0.8 * t))
    elif action == "jump":
        h = abs(math.sin(w * 0.8 * t))
        p.update(dy=-1.3 * h, lu=-150 * h - 10, ll=-165 * h - 10, ru=150 * h + 10, rl=165 * h + 10,
                 lt=-20 * h - 4, ls=30 * h - 4, rt=20 * h + 4, rs=-30 * h + 4)
    elif action == "dance":
        seq = DANCE_SEQ
        return pose_at(seq, t, 120)
    elif action == "think":
        sw = math.sin(w * 0.5 * t)
        p.update(ru=62, rl=172, lu=34, ll=105, neck=10 + 3 * sw, torso=3)
    elif action == "talk":
        a, b = math.sin(w * 0.9 * t), math.sin(w * 0.9 * t + 1.3)
        p.update(lu=-35 + 25 * a, ll=-35 + 25 * a + 30, ru=35 + 25 * b, rl=35 + 25 * b - 30, torso=2 * a, neck=3 * b, lt=-5, rt=6)
    elif action == "cry":
        sh = 3 * math.sin(w * 6 * t)
        p.update(neck=20, torso=7 + sh, lu=-140, ll=-172, ru=140, rl=172)
    elif action == "laugh":
        b = math.sin(w * 5 * t)
        p.update(torso=9 * b, dy=-0.07 * abs(b), neck=-14, lu=-62, ll=-10, ru=62, rl=10)
    elif action == "fall":
        k = smooth(t / 0.55)
        p.update(rot=88 * k + 2 * math.sin(w * 4 * t) * k, lu=-120 * (1 - k) - 40, ru=120 * (1 - k) + 40,
                 ll=-130 * (1 - k) - 40, rl=130 * (1 - k) + 40)
    elif action == "point":
        p.update(ru=98, rl=98, lu=-12, ll=-12, torso=4, neck=3)
    elif action == "surprise":
        k = math.exp(-t * 6)
        p.update(dy=-0.3 * k, lu=-140, ll=-170, ru=140, rl=170, torso=-4, neck=-6)
    elif action == "sit":
        p.update(lt=92, ls=0, rt=96, rs=4, lu=18, ll=75, ru=22, rl=80, torso=2)
    elif action == "clap":
        c = math.sin(w * 3 * t)
        p.update(lu=-22, ll=38 - 28 * c, ru=22, rl=-38 + 28 * c, torso=2)
    else:  # idle
        sw = math.sin(w * 0.45 * t)  # đứng thở nhẹ: gối chùng, khuỷu hơi co, đầu nghiêng
        p.update(torso=1.5 * sw + 1, neck=2.5 * math.sin(w * 0.3 * t + 1), lu=-12 + 2 * sw, ll=-26 + 3 * sw, ru=12 - 2 * sw, rl=24 - 3 * sw,
                 lt=-5, ls=-1, rt=6, rs=1, dy=0.012 * math.sin(w * 0.9 * t))
    return p


def face_for(action, mouth):
    return {"cry": "sad", "laugh": "laugh", "surprise": "O"}.get(action, "talk" if mouth > 0.15 else "smile")


# ============================================================ vũ đạo
MOVES = {
    "bounce": [P(torso=4, lu=-36, ll=-14, ru=36, rl=14, lt=-26, ls=-8, rt=26, rs=8),
               P(torso=-4, lu=-72, ll=-150, ru=72, rl=150, lt=-10, ls=-4, rt=10, rs=4)],
    "disco": [P(ru=145, rl=145, lu=-40, ll=8, torso=-6, neck=8, lt=-22, ls=-8, rt=12, rs=4),
              P(lu=-145, ll=-145, ru=40, rl=-8, torso=6, neck=-8, lt=-12, ls=-4, rt=22, rs=8)],
    "hands_up": [P(lu=-155, ll=-170, ru=155, rl=170, lt=-20, ls=-6, rt=20, rs=6),
                 P(lu=-118, ll=-165, ru=118, rl=165, lt=-8, ls=-4, rt=8, rs=4, neck=-5)],
    "sway": [P(torso=14, lu=-70, ll=-95, ru=150, rl=130, lt=-6, ls=-6, rt=22, rs=12),
             P(torso=-14, lu=-150, ll=-130, ru=70, rl=95, lt=-22, ls=-12, rt=6, rs=6)],
    "robot": [P(lu=-90, ll=-180, ru=90, rl=180, lt=-6, ls=-6, rt=6, rs=6),
              P(lu=-90, ll=-90, ru=90, rl=90, lt=-16, ls=-16, rt=16, rs=16)],
}
NUMERIC = ["torso", "neck", "lu", "ll", "ru", "rl", "lt", "ls", "rt", "rs", "dx", "dy", "rot"]


def dance_sequence(n_beats, rnd):
    names, seq, last = list(MOVES), [], None
    while len(seq) < n_beats + 8:
        m = rnd.choice([k for k in names if k != last])
        last = m
        seq += [MOVES[m][i % 2] for i in range(4)]
    return seq


DANCE_SEQ = dance_sequence(64, random.Random(5))


def pose_at(seq, t, bpm):
    b = t * bpm / 60.0
    i = int(b)
    k = smooth(b - i)
    a, c = seq[i % len(seq)], seq[(i + 1) % len(seq)]
    p = {n: a[n] * (1 - k) + c[n] * k for n in NUMERIC}
    p["dy"] += -0.11 * math.sin(math.pi * (b - i))  # nảy nhẹ theo từng nhịp
    return p


# ============================================================ nền
_bg_cache = {}


def _trees(dr, xs, ground):
    for x in xs:
        dr.rectangle([x - 22, ground - 330, x + 22, ground + 20], fill=(120, 80, 45))
        for dx, dy, r in ((0, -400, 150), (-95, -330, 110), (95, -330, 110)):
            dr.ellipse([x + dx - r, ground + dy - r, x + dx + r, ground + dy + r], fill=(60, 165, 75))


_bg_pick = {"seed": 0}


def painted_bg(name):
    """Ảnh nền tranh (vẽ bằng AI hoặc ảnh của bạn) cho loại cảnh này, nếu có. Mỗi video chọn một tấm và giữ nguyên tấm đó
    suốt video, để cùng một nơi không bị đổi tranh giữa chừng."""
    import aibg
    files = aibg.files_for(name)
    if not files:
        return None
    path = files[random.Random(f"{_bg_pick['seed']}:{name}").randrange(len(files))]
    key = ("painted", str(path))
    if key not in _bg_cache:
        img = Image.open(path).convert("RGB")
        if img.size != (W, H):
            img = aibg.finish(img)
        _bg_cache[key] = img
    return _bg_cache[key]


def is_painted(name):
    return painted_bg(name) is not None


def background(name, ground=STORY_GROUND):
    img = painted_bg(name)
    if img is not None:
        return img
    if name in _bg_cache:
        return _bg_cache[name]
    rnd = random.Random(name)
    if name == "winter":
        img = gradient((196, 212, 230), (236, 243, 250))
        dr = ImageDraw.Draw(img)
        dr.rectangle([0, ground - 20, W, H], fill=(242, 246, 252))
        dr.rectangle([0, ground + 150, W, H], fill=(224, 233, 246))
        for x in (150, 940):  # cây trụi lá có tuyết đọng
            dr.rectangle([x - 18, ground - 300, x + 18, ground + 10], fill=(110, 80, 60))
            for ex, ey, wd in ((-130, -430, 14), (120, -440, 14), (-100, -320, 11), (105, -330, 11)):
                dr.line([(x, ground - 260), (x + ex, ground + ey)], fill=(110, 80, 60), width=wd)
                dr.ellipse([x + ex - 22, ground + ey - 12, x + ex + 22, ground + ey + 6], fill=(250, 252, 255))
    elif name == "rain":
        img = gradient((88, 98, 118), (150, 160, 176))
        dr = ImageDraw.Draw(img)
        for cx_, cy_ in ((200, 220), (620, 140), (900, 300)):
            for dx, dy, r in ((0, 0, 110), (-100, 30, 85), (105, 30, 90)):
                dr.ellipse([cx_ + dx - r, cy_ + dy - r * 0.6, cx_ + dx + r, cy_ + dy + r * 0.6], fill=(105, 112, 130))
        dr.rectangle([0, ground - 20, W, H], fill=(80, 135, 95))
        dr.rectangle([0, ground + 150, W, H], fill=(70, 120, 85))
        dr.ellipse([300, ground + 40, 760, ground + 110], fill=(135, 160, 190))
    elif name == "night":
        img = gradient((12, 14, 48), (48, 35, 100))
        dr = ImageDraw.Draw(img)
        dr.ellipse([760, 220, 940, 400], fill=(250, 245, 215))
        dr.ellipse([800, 200, 980, 380], fill=(36, 30, 80))
        dr.rectangle([0, ground, W, H], fill=(28, 60, 42))
    elif name == "beach":
        img = gradient((120, 200, 240), (215, 240, 255))
        dr = ImageDraw.Draw(img)
        dr.ellipse([120, 260, 300, 440], fill=(255, 225, 90))
        dr.rectangle([0, 1080, W, ground - 120], fill=(45, 150, 205))
        for y in range(1110, ground - 130, 55):
            for x in range(-40, W, 140):
                dr.arc([x, y, x + 100, y + 30], 200, 340, fill=(190, 230, 250), width=5)
        dr.rectangle([0, ground - 120, W, H], fill=(240, 220, 160))
    elif name == "street":
        img = gradient((160, 195, 230), (225, 238, 250))
        dr = ImageDraw.Draw(img)
        x = -30
        while x < W:
            bw, bh = rnd.randint(190, 300), rnd.randint(560, 1150)
            col = rnd.choice([(150, 140, 160), (120, 130, 150), (170, 150, 140), (135, 150, 135)])
            dr.rectangle([x, ground - 100 - bh, x + bw, ground - 100], fill=col)
            for wy in range(ground - 100 - bh + 50, ground - 160, 95):
                for wx in range(x + 30, x + bw - 50, 70):
                    dr.rectangle([wx, wy, wx + 38, wy + 55], fill=rnd.choice([(255, 235, 150), (190, 215, 235)]))
            x += bw + 10
        dr.rectangle([0, ground - 100, W, H], fill=(85, 85, 95))
        for dx in range(0, W, 220):
            dr.rectangle([dx, ground + 190, dx + 120, ground + 206], fill=(240, 240, 240))
    elif name == "indoor":
        img = Image.new("RGB", (W, H), (245, 226, 200))
        dr = ImageDraw.Draw(img)
        dr.rectangle([0, ground - 80, W, H], fill=(185, 140, 100))
        dr.rectangle([120, 330, 520, 780], fill=(120, 80, 50))
        dr.rectangle([145, 355, 495, 755], fill=(150, 205, 240))
        dr.line([320, 355, 320, 755], fill=(120, 80, 50), width=12)
        dr.line([145, 555, 495, 555], fill=(120, 80, 50), width=12)
        dr.rectangle([700, 400, 960, 640], fill=(110, 70, 50))
        dr.rectangle([718, 418, 942, 622], fill=(235, 200, 120))
        dr.ellipse([300, ground + 20, 780, ground + 140], fill=(200, 90, 90))
    else:  # park
        img = gradient((135, 206, 235), (205, 238, 252))
        dr = ImageDraw.Draw(img)
        dr.ellipse([780, 180, 960, 360], fill=(255, 225, 90))
        _trees(dr, (150, 940), ground - 20)
        dr.rectangle([0, ground - 20, W, H], fill=(110, 190, 100))
        dr.rectangle([0, ground + 150, W, H], fill=(95, 175, 90))
    _bg_cache[name] = img
    return img


def animate_bg(name, dr, t, painted=False):
    if painted and name not in ("winter", "rain"):
        return  # nền tranh đã có sẵn mây, sao: chỉ thêm mưa và tuyết rơi
    if name == "winter":  # tuyết rơi
        for i in range(80):
            x = (i * 97 + 30 * math.sin(t * 0.8 + i) * 2 + t * 12 * (1 + i % 3)) % W
            y = (i * 53 + t * (70 + (i % 4) * 35)) % H
            r = 5 + (i % 3) * 2
            dr.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255))
    elif name == "rain":  # mưa rơi
        for i in range(110):
            x = (i * 131) % W
            y = (i * 71 + t * 1100) % H
            dr.line([(x, y), (x - 14, y + 46)], fill=(190, 210, 236), width=3)
    elif name == "night":
        rnd = random.Random(3)
        for i in range(55):
            x, y = rnd.randint(20, W - 20), rnd.randint(40, 1100)
            tw = 0.5 + 0.5 * math.sin(t * 2 + i)
            dr.ellipse([x - 3, y - 3, x + 3, y + 3], fill=mix((40, 35, 90), (255, 255, 230), tw))
    elif name in ("park", "beach", "street"):
        for i, (cx, cy, sc) in enumerate(((200, 330, 1.0), (640, 230, 0.8), (880, 520, 1.2))):
            x = (cx + t * (14 + 6 * i)) % (W + 400) - 200
            for dx, dy, r in ((0, 0, 70 * sc), (-70 * sc, 20, 55 * sc), (75 * sc, 20, 60 * sc)):
                dr.ellipse([x + dx - r, cy + dy - r * 0.7, x + dx + r, cy + dy + r * 0.7], fill=(255, 255, 255))


# ============================================================ động vật (mèo, chó)
_SPECIES = [("gấu trúc", "panda"), ("panda", "panda"), ("gấu", "bear"), ("thỏ", "rabbit"), ("heo", "pig"), ("lợn", "pig"),
            ("cáo", "fox"), ("hổ", "tiger"), ("cọp", "tiger"), ("chuột", "mouse"), ("mèo", "cat"), ("miu", "cat"), ("mướp", "cat"), ("chó", "dog"), ("cún", "dog"), ("cẩu", "dog")]


def species(name):
    """Đoán loài từ tên nhân vật: tên có chữ 'mèo', 'chó', 'cún'... thì vẽ đúng con vật, còn lại là người que."""
    n = str(name).lower()
    for key, kind in _SPECIES:
        if key in n:
            return kind
    return "human"


def draw_animal(dr, kind, cx, ground, s, color, action, t, facing=1, mouth=0.0):
    """Thú chibi nhìn nghiêng ba phần tư: đầu to tròn, thân bầu dục ngắn, chân ngắn mập, có viền mực,
    mắt to có điểm sáng, má hồng, tai và đuôi đúng loài (mèo, chó, gấu, gấu trúc, thỏ, heo, cáo, hổ, chuột).
    Trả về (tâm đầu, bán kính đầu kể cả tai) để đặt bóng thoại và biểu tượng cảm xúc."""
    F = facing
    U = 1.3 * s                       # đơn vị riêng của thú (thú to hơn bé người một chút cho cân khung)
    o = max(4, int(0.075 * s))        # độ dày viền mực
    ink = (25, 25, 35)
    black = (42, 40, 48)
    fur = color
    dark = mix(color, (0, 0, 0), 0.3)
    light = mix(color, (255, 255, 255), 0.62)
    pink = (245, 150, 175)
    lum = 0.3 * color[0] + 0.59 * color[1] + 0.11 * color[2]
    dim_fur = lum < 90                # lông tối: mắt cần tròng trắng mới thấy
    walk = action in ("walk", "run", "dance")
    f = 2.3 if action == "run" else (1.5 if walk else 0)
    amp = 0.95 if action == "run" else 0.7
    w2 = 2 * math.pi
    c = w2 * f * t
    hop = abs(math.sin(w2 * 0.9 * t))
    bob = {"run": 0.1 * abs(math.sin(c)), "jump": 1.0 * hop, "dance": 0.35 * hop, "clap": 0.2 * hop,
           "surprise": 0.8 * math.exp(-t * 6), "laugh": 0.1 * abs(math.sin(w2 * 4 * t)),
           "walk": 0.03 * abs(math.sin(c))}.get(action, 0.015 * math.sin(w2 * 0.5 * t))
    rot = 180 * smooth(t / 0.5) if action == "fall" else 0.0
    sit = action == "sit"
    th = math.radians(rot * F)
    drop = -1.1 * rot / 180

    def P(x, y):  # toạ độ riêng (đơn vị U): x về phía trước, y hướng lên, 0 là mặt đất
        X, Y = cx + F * x * U, ground - (y + bob) * U
        if rot:
            px, py = cx - F * 0.15 * U, ground - 1.3 * U
            a, b = X - px, Y - py
            X, Y = px + a * math.cos(th) - b * math.sin(th), py + a * math.sin(th) + b * math.cos(th) + drop * U
        return X, Y

    def ell(x, y, rx, ry, ang=0.0, n=36):
        out, ca, sa = [], math.cos(ang), math.sin(ang)
        for k in range(n):
            a = w2 * k / n
            ux, uy = rx * math.cos(a), ry * math.sin(a)
            out.append(P(x + ux * ca - uy * sa, y + ux * sa + uy * ca))
        return out

    def blob(x, y, rx, ry, fill, ang=0.0, out=True):
        if out:
            dr.polygon(ell(x, y, rx + o / U, ry + o / U, ang), fill=ink)
        dr.polygon(ell(x, y, rx, ry, ang), fill=fill)

    def thick(pp, wpx, fill):
        dr.line(pp, fill=fill, width=int(wpx), joint="curve")
        for p in pp:
            dr.ellipse([p[0] - wpx / 2, p[1] - wpx / 2, p[0] + wpx / 2, p[1] + wpx / 2], fill=fill)

    def limb(pts_l, wd, fill):
        pp = [P(*p) for p in pts_l]
        thick(pp, wd * U + 2 * o, ink)
        thick(pp, wd * U, fill)

    def tri(pts_l, fill, out=True):
        pp = [P(*p) for p in pts_l]
        if out:
            dr.line(pp + [pp[0]], fill=ink, width=2 * o, joint="curve")
            for p in pp:
                dr.ellipse([p[0] - o, p[1] - o, p[0] + o, p[1] + o], fill=ink)
        dr.polygon(pp, fill=fill)

    def curve(pts_l, wpx, fill):  # đường cong mượt (cắt góc Chaikin), đầu mút giữ nguyên
        q = list(pts_l)
        for _ in range(3 if len(q) > 2 else 0):
            q = [q[0]] + [v for a, b in zip(q, q[1:]) for v in ((0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1]),
                                                                   (0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1]))] + [q[-1]]
        thick([P(*p) for p in q], wpx, fill)

    def arc(x, y, rx, ry, a0, a1, n=10):  # cung tròn trong toạ độ riêng (góc độ, y hướng lên)
        return [(x + rx * math.cos(math.radians(a0 + (a1 - a0) * k / n)), y + ry * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]

    # ---- hình dáng thân và đầu theo tư thế ----
    if sit:
        bc, brx, bry, bang = (-0.5, 1.45), 1.05, 1.3, 0.22
        hx, hy = 0.3, 3.05
        rear_x, rear_y = -1.35, 0.7
    else:
        bc, brx, bry, bang = (-0.15, 1.3), 1.4, 0.95, 0.0
        hx, hy = 0.6, 2.55
        rear_x, rear_y = -1.4, 1.35
    if action == "cry":
        hy -= 0.3
        hx += 0.1
    if action in ("talk", "laugh"):
        hy += 0.05 * math.sin(w2 * 2.5 * t)
    if action == "dance":
        hx += 0.12 * math.sin(w2 * 1.0 * t)
    wag = math.sin(w2 * (3.2 if action in ("laugh", "dance", "jump", "run", "talk") else 1.2) * t)

    # ---- chân (vẽ trước thân nên chỉ thấy phần dưới thân) ----
    def paw(x, y, shade):
        blob(x, y, 0.42, 0.27, shade)

    def stand_leg(hxl, off, shade):
        if action == "fall":
            sw, lift = 0.5 * math.sin(w2 * 3 * t + off), 0.6
        elif action == "jump":
            sw, lift = 0.3 * math.sin(off), 0.3
        elif walk:
            sw, lift = math.sin(c + off) * amp * 0.5, 0.3 * max(0, math.cos(c + off))
        else:
            sw, lift = 0.0, 0.0
        foot = (hxl + sw, 0.23 + lift)
        limb([(hxl, 0.9), foot], 0.72, shade)
        paw(foot[0] + 0.05, foot[1], shade)

    leg_far = black if kind == "panda" else (black if kind == "fox" else dark)
    leg_near = black if kind in ("panda", "fox") else fur
    if sit:
        for hxl, shade in ((-0.05, leg_far), (0.4, leg_near)):
            limb([(hxl, 0.95), (hxl, 0.25)], 0.6, shade)
            paw(hxl + 0.05, 0.23, shade)
    else:
        for hxl, off, shade in ((-0.5, math.pi, leg_far), (0.35, 0.0, leg_far), (-1.0, 0.0, leg_near), (0.85, math.pi, leg_near)):
            stand_leg(hxl, off, shade)

    # ---- đuôi (nằm sau thân) ----
    tx, ty = rear_x, rear_y
    tw = 0.4 * U
    if kind == "cat":
        curve([(tx + 0.2, ty - 0.1), (tx - 0.5, ty + 0.05 + 0.1 * wag), (tx - 0.8 + 0.15 * wag, ty + 0.7), (tx - 0.5 + 0.2 * wag, ty + 1.3)], tw + 2 * o, ink)
        curve([(tx + 0.2, ty - 0.1), (tx - 0.5, ty + 0.05 + 0.1 * wag), (tx - 0.8 + 0.15 * wag, ty + 0.7), (tx - 0.5 + 0.2 * wag, ty + 1.3)], tw, fur)
        end = P(tx - 0.5 + 0.2 * wag, ty + 1.3)
        dr.ellipse([end[0] - tw / 2, end[1] - tw / 2, end[0] + tw / 2, end[1] + tw / 2], fill=dark)
    elif kind == "dog":
        pts_ = [(tx + 0.2, ty - 0.1), (tx - 0.35, ty + 0.3), (tx - 0.55 + 0.25 * wag, ty + 0.85)]
        curve(pts_, 0.42 * U + 2 * o, ink)
        curve(pts_, 0.42 * U, fur)
    elif kind == "fox":
        blob(tx - 0.65, ty + 0.35, 0.95, 0.5, fur, ang=0.55 + 0.1 * wag)
        e = (tx - 1.35 + 0.05 * wag, ty + 0.75 + 0.1 * wag)
        blob(e[0], e[1], 0.42, 0.34, (255, 255, 255), ang=0.9)
    elif kind == "tiger":
        pts_ = [(tx + 0.2, ty - 0.1), (tx - 0.5, ty + 0.1 + 0.1 * wag), (tx - 0.85 + 0.15 * wag, ty + 0.75)]
        curve(pts_, 0.4 * U + 2 * o, ink)
        curve(pts_, 0.4 * U, fur)
        for fr in (0.5, 1.0):
            q = P(*(pts_[1][0] + (pts_[2][0] - pts_[1][0]) * fr, pts_[1][1] + (pts_[2][1] - pts_[1][1]) * fr))
            dr.ellipse([q[0] - 0.2 * U, q[1] - 0.2 * U, q[0] + 0.2 * U, q[1] + 0.2 * U], fill=black)
    elif kind == "mouse":
        pts_ = [(tx + 0.3, ty - 0.2), (tx - 0.5, ty - 0.1 + 0.15 * wag), (tx - 1.1, ty + 0.4 + 0.3 * wag), (tx - 1.3, ty + 1.0 + 0.2 * wag)]
        curve(pts_, 0.17 * U + 2 * o, ink)
        curve(pts_, 0.17 * U, pink)
    elif kind == "pig":
        pts_ = [(tx + 0.2, ty), (tx - 0.2, ty + 0.15), (tx - 0.3, ty + 0.45), (tx - 0.05, ty + 0.6), (tx - 0.1, ty + 0.3)]
        curve(pts_, 0.14 * U + 2 * o, ink)
        curve(pts_, 0.14 * U, dark)
    else:
        blob(tx - 0.15, ty + 0.05, 0.36 if kind == "rabbit" else 0.3, 0.36 if kind == "rabbit" else 0.3,
             (255, 255, 255) if kind in ("rabbit", "panda") else dark)

    # ---- thân ----
    blob(bc[0], bc[1], brx, bry * (1 + 0.012 * math.sin(w2 * 0.5 * t)), fur, ang=bang)
    if kind in ("cat", "dog", "fox", "tiger", "rabbit", "mouse", "bear"):  # bụng sáng
        bx, by = (0.0, 1.3) if sit else (0.25, 0.95)
        bl = light if kind != "bear" else mix(fur, (255, 235, 200), 0.55)
        blob(bx, by, 0.7 if sit else 0.8, 0.8 if sit else 0.5, bl, ang=bang, out=False)
    if kind == "tiger":  # sọc lưng
        for xs in (-1.0, -0.45, 0.1):
            ytop = bc[1] + bry * math.sqrt(max(0.0, 1 - ((xs - bc[0]) / brx) ** 2)) if not sit else 2.4
            tri([(xs - 0.14, ytop + 0.02), (xs + 0.14, ytop + 0.02), (xs - 0.05, ytop - 0.55)], black, out=False)
    if sit:  # đùi sau + bàn chân duỗi ra trước
        blob(-0.6, 0.7, 0.8, 0.58, leg_near if kind in ("panda", "fox") else fur, ang=0.15)
        blob(0.25, 0.25, 0.55, 0.28, leg_near if kind in ("panda", "fox") else fur)

    # ---- tai (nằm sau đầu) ----
    tilt = 0.0
    if action == "cry":
        tilt = 0.8
    elif action == "surprise":
        tilt = -0.2

    def tall_ear(ex, ey, rx, ry, ang, fill, inner=None):
        base_c = (ex - math.sin(ang) * ry * 0.85, ey + math.cos(ang) * ry * 0.85)
        blob(base_c[0], base_c[1], rx, ry, fill, ang=ang)
        if inner:
            blob(base_c[0], base_c[1] - 0.05, rx * 0.5, ry * 0.7, inner, ang=ang, out=False)

    if kind in ("cat", "fox", "pig"):
        for ex, k in ((hx - 0.6, 0), (hx + 0.7, 1)):
            if kind == "pig":
                tri([(ex - 0.5, hy + 0.55), (ex + 0.45, hy + 0.65), (ex + 0.3 - 0.55 * (1 - k), hy + 1.5)], mix(fur, (205, 80, 120), 0.3))
            else:
                tri([(ex - 0.5, hy + 0.55), (ex + 0.45, hy + 0.65), (ex + 0.02, hy + 1.6)], fur)
                tri([(ex - 0.28, hy + 0.7), (ex + 0.28, hy + 0.75), (ex + 0.02, hy + 1.3)], black if kind == "fox" else pink, out=False)
    elif kind in ("bear", "panda", "tiger", "mouse"):
        big = kind == "mouse"
        for ex in (hx - 0.75, hx + 0.8):
            r_ = 0.62 if big else 0.44
            blob(ex, hy + (0.85 if big else 0.82), r_, r_, black if kind == "panda" else (fur if big or kind == "tiger" else dark))
            inner = pink if big else (mix(fur, (255, 235, 200), 0.55) if kind in ("bear", "tiger") else None)
            if inner:
                blob(ex, hy + (0.85 if big else 0.82) - 0.03, r_ * 0.58, r_ * 0.58, inner, out=False)
    elif kind == "rabbit":
        wig = 0.05 * math.sin(w2 * 1.3 * t)
        tall_ear(hx - 0.55, hy + 0.7, 0.3, 0.82, 0.3 + tilt + wig, fur, pink)
        tall_ear(hx + 0.5, hy + 0.75, 0.3, 0.82, 0.02 + tilt * 0.6 - wig, fur, pink)

    # ---- đầu ----
    blob(hx, hy, 1.3, 1.12, fur)
    if kind == "dog":  # tai cụp
        blob(hx - 0.7, hy - 0.1, 0.38, 0.72, dark, ang=0.3)
    if kind == "fox":  # má trắng
        blob(hx + 0.1, hy - 0.5, 0.7, 0.4, (255, 255, 255), out=False)
    if kind == "tiger":
        for dx_ in (-0.35, 0.1, 0.55):
            curve([(hx + dx_, hy + 1.05), (hx + dx_ - 0.04, hy + 0.65)], 0.13 * U, black)
        curve([(hx - 1.15, hy - 0.05), (hx - 0.8, hy - 0.1)], 0.11 * U, black)
        curve([(hx - 1.1, hy - 0.4), (hx - 0.75, hy - 0.35)], 0.11 * U, black)
    if kind == "cat":
        for dx_ in (-0.25, 0.1, 0.45):
            curve([(hx + dx_, hy + 1.04), (hx + dx_ - 0.03, hy + 0.75)], 0.1 * U, dark)

    # ---- mõm ----
    muz = {"cat": (1.2, -0.3, 0.38, 0.28, light), "dog": (1.2, -0.28, 0.6, 0.42, light),
           "bear": (1.2, -0.3, 0.55, 0.4, mix(fur, (255, 235, 200), 0.6)), "panda": (1.2, -0.3, 0.5, 0.37, (255, 255, 255)),
           "rabbit": (1.15, -0.32, 0.42, 0.3, mix(fur, (255, 255, 255), 0.7)), "pig": (1.35, -0.2, 0.55, 0.45, mix(fur, (230, 100, 140), 0.45)),
           "fox": (1.3, -0.3, 0.6, 0.34, (255, 255, 255)), "tiger": (1.2, -0.3, 0.58, 0.4, (252, 248, 240)),
           "mouse": (1.28, -0.28, 0.42, 0.3, light)}[kind]
    mx, my, mrx, mry, mcol = hx + muz[0], hy + muz[1], muz[2], muz[3], muz[4]
    blob(mx, my, mrx, mry, mcol)
    if kind == "pig":
        for dxn in (-0.17, 0.17):
            blob(mx + 0.2 + dxn * 0.8, my + 0.08, 0.075, 0.13, ink, out=False)
    else:
        big_nose = kind in ("dog", "bear", "panda", "fox")
        nr = (0.19, 0.14) if big_nose else (0.13, 0.09)
        blob(mx + mrx * 0.45, my + mry * 0.5, nr[0], nr[1], ink if big_nose else (235, 110, 140), out=False)

    # ---- mắt ----
    eyes = [(hx + 0.12, hy + 0.2), (hx + 0.85, hy + 0.2)]
    er = 0.26 * (1.2 if action == "surprise" else 1.0)
    if kind == "panda":
        for (ex, ey), a_ in zip(eyes, (0.45, -0.45)):
            blob(ex, ey - 0.02, 0.36, 0.46, black, ang=a_, out=False)
    blink = (t % 3.7) < 0.12 and action not in ("laugh", "cry", "surprise")
    for ex, ey in eyes:
        if action == "laugh" or blink or action == "cry":
            pts_ = arc(ex, ey - 0.05, 0.24, 0.2, 20, 160)
            curve(pts_, max(4, 0.08 * U), ink if not (kind == "panda") else (255, 255, 255))
        else:
            if dim_fur or kind == "panda":
                blob(ex, ey, er * 1.2, er * 1.3, (255, 255, 255), out=False)
            blob(ex, ey, er, er * 1.1, ink, out=False)
            hp = P(ex + 0.09, ey + 0.11)
            hr_ = 0.095 * U
            dr.ellipse([hp[0] - hr_, hp[1] - hr_, hp[0] + hr_, hp[1] + hr_], fill=(255, 255, 255))
            lp = P(ex - 0.08, ey - 0.1)
            hr2 = 0.045 * U
            dr.ellipse([lp[0] - hr2, lp[1] - hr2, lp[0] + hr2, lp[1] + hr2], fill=(255, 255, 255))
    if action == "cry":  # lông mày buồn + nước mắt chảy
        for (ex, ey), sg in zip(eyes, (-1, 1)):
            curve([(ex - 0.25 * sg, ey + 0.35 + 0.1), (ex + 0.25 * sg, ey + 0.35 - 0.0)], max(4, 0.07 * U), ink)
        for k in range(2):
            for j, (ex, ey) in enumerate(eyes):
                yy = ((t * 2.2 + k * 0.5 + j * 0.2) % 1.0)
                q = P(ex - 0.05, ey - 0.25 - yy * 1.0)
                rr = (0.11 if k == 0 else 0.08) * U
                dr.ellipse([q[0] - rr * 0.8, q[1] - rr, q[0] + rr * 0.8, q[1] + rr * 1.3], fill=(110, 190, 255))

    # ---- má hồng ----
    if action not in ("cry",):
        cb = mix(fur, (255, 90, 130), 0.55) if kind not in ("pig",) else (240, 90, 130)
        if kind == "fox" or kind == "panda" or kind == "rabbit" or lum > 235:
            cb = (255, 150, 170)
        dr.polygon(ell(hx - 0.1, hy - 0.2, 0.25, 0.14), fill=cb)

    # ---- miệng ----
    my0 = my - mry * 0.35 if kind != "pig" else my - mry - 0.02
    mc = mx + (0.05 if kind != "pig" else 0)
    open_m = mouth > 0.15 or action in ("laugh", "surprise")
    if open_m:
        k_ = 1.0 if action in ("laugh", "surprise") else mouth
        mh = 0.1 + 0.36 * k_
        mw = 0.24 if action != "surprise" else 0.16
        blob(mc, my0 - mh / 2 - 0.03, mw, mh / 2 + 0.03, ink, out=False)
        if mh > 0.22:
            blob(mc, my0 - mh / 2 - 0.12, mw * 0.65, mh * 0.28, (235, 100, 120), out=False)
    elif action == "cry":
        curve([(mc - 0.2, my0 - 0.22), (mc, my0 - 0.12 + 0.03 * math.sin(w2 * 6 * t)), (mc + 0.2, my0 - 0.22)], max(4, 0.06 * U), ink)
    else:
        curve([(mc + k * 0.1, my0 - 0.13 * (1 - (k / 2.0) ** 2)) for k in (-2, -1, 0, 1, 2)], max(3, 0.05 * U), ink)
    if kind == "rabbit" and not open_m:  # răng cửa
        blob(mc, my0 - 0.2, 0.08, 0.1, (255, 255, 255), out=False)
    if kind in ("cat", "mouse", "tiger", "rabbit"):  # ria mép
        wl = 0.5 if kind != "rabbit" else 0.4
        for dyw in (0.05, -0.1):
            curve([(mx + 0.2, my + dyw), (mx + 0.2 + wl, my + dyw * 2.2 + 0.05)], max(2, 0.03 * U), ink)

    # ---- tay giơ lên theo động tác (vẫy, chỉ, vỗ tay, khóc lau mắt) ----
    def arm_to(tgt):  # chi trước ngắn mập, mọc từ vai
        sh_ = (0.75, 1.55) if sit else (0.9, 1.25)
        limb([sh_, tgt], 0.5, leg_near)
        blob(tgt[0], tgt[1], 0.34, 0.3, leg_near)

    if action == "wave":
        arm_to((2.0 + 0.12 * math.sin(w2 * 3 * t), 1.95 + 0.25 * math.sin(w2 * 3 * t + 1)))
    elif action == "point":
        arm_to((2.35, 1.45))
    elif action == "clap":
        arm_to((1.7 - 0.1 * math.sin(w2 * 3 * t), 1.35))
    elif action == "dance":
        arm_to((1.9, 2.1 + 0.4 * math.sin(w2 * 2 * t)))
    elif action == "think":
        arm_to((1.5, 1.55))
    elif action == "cry":
        arm_to((hx + 0.55, hy - 0.15 + 0.06 * math.sin(w2 * 6 * t)))
    return P(hx, hy), U * (1.25 + (0.35 if kind in ("cat", "fox", "pig") else 0.0) + (1.1 if kind == "rabbit" else 0.0) + (0.1 if kind in ("bear", "panda", "tiger", "mouse") else 0.0))


# ============================================================ biểu tượng cảm xúc
def _star(dr, x, y, r, fill):
    pts = []
    for k in range(8):
        a = math.pi / 4 * k - math.pi / 2
        rr = r if k % 2 == 0 else r * 0.38
        pts.append((x + rr * math.cos(a), y + rr * math.sin(a)))
    dr.polygon(pts, fill=fill)


EMOTE_OF_ACTION = {"surprise": "alert", "think": "question", "dance": "note", "laugh": "sparkle", "clap": "sparkle",
                   "fall": "dizzy", "run": "sweat"}


def draw_emote(dr, kind, x, y, t, u=1.0):
    """Biểu tượng nhỏ trên đầu nhân vật để người xem hiểu cảm xúc. (x, y) là điểm ngay phía trên đầu."""
    y = y - 4 * u + 7 * math.sin(t * 7)
    white = (255, 255, 255)
    if kind == "alert":
        dr.rounded_rectangle([x - 12 * u, y - 92 * u, x + 12 * u, y - 36 * u], int(10 * u), fill=(235, 60, 60), outline=white, width=3)
        dr.ellipse([x - 13 * u, y - 30 * u, x + 13 * u, y - 4 * u], fill=(235, 60, 60), outline=white, width=3)
    elif kind == "question":
        f = font(int(96 * u))
        if f:
            dr.text((x, y - 50 * u), "?", font=f, fill=(60, 120, 235), anchor="mm", stroke_width=5, stroke_fill=white)
    elif kind == "heart":
        yy = y - 55 * u - 12 * u * ((t * 1.5) % 1)
        dr.ellipse([x - 30 * u, yy - 22 * u, x, yy + 6 * u], fill=(240, 70, 110))
        dr.ellipse([x, yy - 22 * u, x + 30 * u, yy + 6 * u], fill=(240, 70, 110))
        dr.polygon([(x - 29 * u, yy - 4 * u), (x + 29 * u, yy - 4 * u), (x, yy + 30 * u)], fill=(240, 70, 110))
    elif kind == "bulb":
        dr.ellipse([x - 26 * u, y - 92 * u, x + 26 * u, y - 40 * u], fill=(255, 230, 80), outline=(235, 190, 30), width=4)
        dr.rectangle([x - 12 * u, y - 42 * u, x + 12 * u, y - 24 * u], fill=(150, 150, 160))
        for k in range(5):
            a = math.radians(-160 + k * 35)
            dr.line([(x + 36 * u * math.cos(a), y - 66 * u + 36 * u * math.sin(a)), (x + 54 * u * math.cos(a), y - 66 * u + 54 * u * math.sin(a))], fill=(255, 210, 40), width=5)
    elif kind == "zzz":
        f = font(int(56 * u))
        if f:
            for k, (dx, dy, sz) in enumerate(((24, -40, 0.7), (50, -72, 0.9), (78, -108, 1.1))):
                if int(t * 1.5) % 3 >= k - 1:
                    dr.text((x + dx * u, y + dy * u), "Z", font=font(int(56 * u * sz)), fill=(90, 110, 220), anchor="mm", stroke_width=4, stroke_fill=white)
    elif kind == "anger":
        for dx, dy, ex, ey in ((-24, -60, -8, -60), (8, -60, 24, -60), (0, -84, 0, -68), (0, -52, 0, -36)):
            dr.line([(x + dx * u, y + dy * u), (x + ex * u, y + ey * u)], fill=(225, 40, 40), width=int(7 * u))
    elif kind == "money":
        dr.ellipse([x - 26 * u, y - 90 * u, x + 26 * u, y - 38 * u], fill=(255, 200, 40), outline=(210, 150, 10), width=4)
        f = font(int(46 * u))
        if f:
            dr.text((x, y - 64 * u), "$", font=f, fill=(150, 100, 0), anchor="mm")
    elif kind == "note":
        for k, dx in enumerate((-34, 30)):
            ph = (t * 1.3 + k * 0.5) % 1
            nx, ny = x + dx * u, y - 50 * u - 40 * u * ph
            col = (110, 70, 220) if k else (230, 70, 160)
            dr.ellipse([nx - 12 * u, ny - 7 * u, nx + 8 * u, ny + 7 * u], fill=col)
            dr.line([(nx + 7 * u, ny), (nx + 7 * u, ny - 38 * u)], fill=col, width=int(5 * u))
            dr.polygon([(nx + 7 * u, ny - 38 * u), (nx + 26 * u, ny - 26 * u), (nx + 7 * u, ny - 24 * u)], fill=col)
    elif kind == "sparkle":
        for k, (dx, dy, r) in enumerate(((-38, -70, 16), (34, -90, 12), (4, -52, 10))):
            _star(dr, x + dx * u, y + dy * u + 4 * math.sin(t * 5 + k), r * u * (0.8 + 0.3 * math.sin(t * 6 + k)), (255, 215, 60))
    elif kind == "dizzy":
        for k in range(3):
            a = t * 5 + k * 2.1
            _star(dr, x + 40 * u * math.cos(a), y - 54 * u + 12 * u * math.sin(a), 12 * u, (255, 215, 60))
    elif kind == "sweat":
        px, py = x + 52 * u, y - 36 * u + 14 * u * ((t * 2) % 1)
        dr.polygon([(px, py - 24 * u), (px - 11 * u, py), (px + 11 * u, py)], fill=(110, 190, 255))
        dr.ellipse([px - 11 * u, py - 8 * u, px + 11 * u, py + 12 * u], fill=(110, 190, 255))


# ============================================================ phủ logo, bóng thoại
def logo_overlay():
    p = C.logo_file()
    if not p:
        return None
    im = Image.open(p).convert("RGBA")
    w = int(W * C.LOGO_WIDTH_RATIO)
    im = im.resize((w, max(1, int(im.height * w / im.width))))
    if C.LOGO_OPACITY < 1:
        a = im.getchannel("A").point(lambda v: int(v * C.LOGO_OPACITY))
        im.putalpha(a)
    return im


def stamp(img, logo):
    if logo is not None:
        img.paste(logo, (W - logo.width - 32, 200), logo)


def bubble(dr, text, anchor_xy, name=None):
    f = font(54)
    if f is None or not text:
        return
    lines = wrap(dr, text, f, 640)
    lh = 66
    bw = max(dr.textlength(x, font=f) for x in lines) + 70
    bh = lh * len(lines) + 46
    ax, ay = anchor_xy
    x0 = min(max(30, ax - bw / 2), W - bw - 30)
    y0 = max(300, ay - 150 - bh)
    dr.rounded_rectangle([x0, y0, x0 + bw, y0 + bh], radius=36, fill=(255, 255, 255), outline=(40, 40, 50), width=6)
    tx = min(max(x0 + 50, ax), x0 + bw - 50)
    dr.polygon([(tx - 26, y0 + bh - 3), (tx + 26, y0 + bh - 3), (ax, ay - 105)], fill=(255, 255, 255))
    dr.line([(tx - 26, y0 + bh), (ax, ay - 105), (tx + 26, y0 + bh)], fill=(40, 40, 50), width=6)
    for i, ln in enumerate(lines):
        dr.text((x0 + bw / 2, y0 + 23 + lh * i + lh / 2), ln, font=f, fill=(25, 25, 35), anchor="mm")


# ============================================================ mã hoá video
def _encode(frames, total, audio_inputs, audio_filter, out_path, ass=None, label=""):
    """Đẩy từng khung hình thô vào ffmpeg qua đường ống, ghép âm thanh và (nếu có) phụ đề."""
    render._check_ffmpeg()
    out = Path(out_path).resolve()
    inputs, vf = ["-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"], "[0:v]null[v]"
    if ass:
        vf = f"[0:v]subtitles={Path(ass).name}[v]"
    for a in audio_inputs:
        inputs += ["-i", str(Path(a).resolve())]
    cmd = [C.FFMPEG, "-y", "-hide_banner", "-loglevel", "error", *inputs, "-filter_complex", f"{vf};{audio_filter}",
           "-map", "[v]", "-map", "[a]", "-r", str(FPS), *render._encode_args(render._bps(C.CLIP_BITRATE)),
           "-shortest", out.name]
    log = open(out.with_suffix(".log"), "w")
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=log, cwd=out.parent)
    t0, last = time.time(), -1
    try:
        for i, fr in enumerate(frames):
            proc.stdin.write(fr.tobytes())
            pct = int(i * 100 / max(1, total))
            if pct // 10 != last // 10:
                last = pct
                print(f"   🎞  {label}{pct}%  ({time.time() - t0:.0f}s)", flush=True)
        proc.stdin.close()
    except BrokenPipeError:
        pass
    rc = proc.wait()
    log.close()
    if rc != 0:
        raise RuntimeError("ffmpeg lỗi khi dựng video người que:\n" + out.with_suffix(".log").read_text()[-1200:])
    out.with_suffix(".log").unlink(missing_ok=True)
    return out


# ============================================================ video nhảy
def make_dance(out_dir, seconds=30, bpm=124, seed=None, name="dance"):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    seed = random.randrange(1 << 30) if seed is None else seed
    rnd = random.Random(seed)
    wav, bpm, src = music.make_music(seconds, out_dir / "music.wav", bpm, seed, vocal_ok=True)
    print(f"   🎵 {src}, {bpm} BPM")
    seq = dance_sequence(int(seconds * bpm / 60) + 8, rnd)
    bgs = [gradient(a, b) for a, b in (((30, 10, 60), (95, 25, 125)), ((10, 30, 72), (20, 115, 165)),
                                       ((62, 10, 42), (165, 42, 92)), ((10, 52, 42), (30, 152, 112)))]
    dancers = [(540, 110, "yellow", 0.0, 1, 1330), (215, 78, "pink", 0.5, 1, 1290), (865, 78, "cyan", 0.5, -1, 1290)]
    logo = logo_overlay()
    total = int(seconds * FPS)
    beat = 60.0 / bpm

    def frames():
        for fi in range(total):
            T = fi / FPS
            b = T / beat
            ph = b - int(b)
            bg = bgs[(int(b) // 8) % 4]
            img = bg.copy()
            dr = ImageDraw.Draw(img)
            pulse = math.exp(-ph * 4.5)
            col = bg.getpixel((W // 2, 900))
            for k in range(3):                                   # vòng sáng lan ra theo nhịp
                rr = 180 + (ph + k) * 330
                dr.ellipse([W / 2 - rr, 1000 - rr, W / 2 + rr, 1000 + rr], outline=mix(col, (255, 255, 255), 0.55 - k * 0.15 - ph * 0.3),
                           width=10)
            for gx in range(-W, 2 * W, 140):                      # sàn nhảy
                dr.line([(W / 2 + (gx - W / 2) * 0.25, 1360), (gx, 1700)], fill=mix(col, (255, 255, 255), 0.25), width=3)
            for gy in (1420, 1520, 1620):
                dr.line([(0, gy), (W, gy)], fill=mix(col, (255, 255, 255), 0.25), width=3)
            for i in range(24):                                   # thanh equalizer nhảy theo nhịp
                h = 40 + 150 * (0.35 + 0.65 * abs(math.sin(T * 5 + i * 0.7))) * (0.45 + 0.55 * pulse)
                x = 30 + i * 43
                dr.rounded_rectangle([x, 1700 - h, x + 30, 1700], radius=8, fill=mix((255, 90, 200), (90, 220, 255), i / 24))
            for (x, s, cname, delay, face, gy) in dancers:
                pose = pose_at(seq, max(0.0, T - delay * beat), bpm)
                pts = build(pose, x, gy, s, face)
                dr.ellipse([x - 1.8 * s, gy - 12, x + 1.8 * s, gy + 22], fill=mix(col, (0, 0, 0), 0.5))
                draw_person(dr, pts, PALETTE[cname], s, face="laugh" if pulse > 0.55 else "smile", facing=face)
            text_outline(dr, (120, 215), C.STICK_SERIES.upper(), font(44), fill=(255, 255, 255), outline=(30, 20, 40), width=6, anchor="lm")
            stamp(img, logo)
            yield img

    video = _encode(frames(), total, [wav], "[1:a]aresample=48000,asetpts=PTS-STARTPTS[a]", out_dir / f"{name}.mp4",
                    label="nhảy ")
    return {"video": video, "duration": seconds, "bpm": bpm, "music": src, "seed": seed}


# ============================================================ ĐẠI CHIẾN VŨ ĐẠO (hai nhân vật thi nhảy, người xem bình chọn)
def _trophy(dr, x, y, u):
    gold, dark = (255, 205, 50), (205, 150, 20)
    dr.polygon([(x - 34 * u, y - 70 * u), (x + 34 * u, y - 70 * u), (x + 22 * u, y - 10 * u), (x - 22 * u, y - 10 * u)], fill=gold)
    for sx in (-1, 1):
        dr.arc([x + sx * 34 * u - 18 * u, y - 66 * u, x + sx * 34 * u + 18 * u, y - 30 * u], 90 if sx < 0 else 270,
               270 if sx < 0 else 90, fill=dark, width=max(3, int(6 * u)))
    dr.rectangle([x - 6 * u, y - 10 * u, x + 6 * u, y + 8 * u], fill=dark)
    dr.rectangle([x - 26 * u, y + 8 * u, x + 26 * u, y + 24 * u], fill=gold)


def _scoreboard(dr, names, totals, active):
    """Bảng điểm ở đầu video: tên có số 1 và 2 để người xem bình chọn bằng cách bình luận."""
    f = font(46)
    for k, x in enumerate((270, 810)):
        col = (255, 235, 80) if active == k else (255, 255, 255)
        dr.rounded_rectangle([x - 235, 250, x + 235, 340], radius=26, fill=(35, 20, 70), outline=col, width=6 if active == k else 3)
        text_outline(dr, (x - 165, 295), f"{k + 1}", font(64), fill=(255, 215, 60), outline=(20, 10, 40), width=6)
        text_outline(dr, (x + 40, 280), names[k].upper(), f, fill=col, outline=(20, 10, 40), width=5)
        text_outline(dr, (x + 40, 322), f"{totals[k]} điểm", font(36), fill=(190, 220, 255), outline=(20, 10, 40), width=4)
    text_outline(dr, (W / 2, 295), "VS", font(54), fill=(255, 90, 120), outline=(20, 10, 40), width=6)


def make_battle(out_dir, bpm=124, seed=None, rounds=3, name="battle"):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    seed = random.randrange(1 << 30) if seed is None else seed
    rnd = random.Random(seed)
    beat = 60.0 / bpm
    intro, per_round, finale = 4, 10, 8
    total_beats = intro + rounds * per_round + finale
    seconds = total_beats * beat
    wav, bpm, src = music.make_music(seconds + 0.5, out_dir / "music.wav", bpm, seed, vocal_ok=True)
    beat = 60.0 / bpm
    seconds = total_beats * beat
    print(f"   🎵 {src}, {bpm} BPM")
    names = (gags.CAST["A"], gags.CAST["B"])
    # điểm từng vòng (7 đến 10), tổng hai bên không bao giờ hoà
    scores = [(rnd.randint(7, 10), rnd.randint(7, 10)) for _ in range(rounds)]
    while sum(s[0] for s in scores) == sum(s[1] for s in scores):
        i = rnd.randrange(rounds)
        scores[i] = (rnd.randint(7, 10), rnd.randint(7, 10))
    tot = (sum(s[0] for s in scores), sum(s[1] for s in scores))
    winner = 0 if tot[0] > tot[1] else 1
    seqs = [dance_sequence(total_beats + 8, random.Random(seed + 1)), dance_sequence(total_beats + 8, random.Random(seed + 2))]
    crowd_seq = dance_sequence(total_beats + 8, random.Random(seed + 3))
    bgs = [gradient(a, b) for a, b in (((30, 10, 60), (95, 25, 125)), ((10, 30, 72), (20, 115, 165)),
                                       ((62, 10, 42), (165, 42, 92)), ((10, 52, 42), (30, 152, 112)))]
    crowd_cols = ["pink", "cyan", "green", "orange", "purple", "yellow"]
    logo = logo_overlay()
    total = int(seconds * FPS)
    ground, s = 1250, 88
    xs, faces, colors = (300, 780), (1, -1), ("blue", "red")
    crowd_ground = 1500
    cf = random.Random(seed + 9)
    confetti = [(cf.random() * W, cf.random() * 900, cf.choice([(255, 90, 120), (255, 215, 60), (90, 220, 255), (120, 255, 150)]),
                 0.6 + cf.random() * 0.8) for _ in range(70)]

    def frames():
        for fi in range(total):
            T = fi / FPS
            b = T / beat
            ph = b - int(b)
            bg = bgs[(int(b) // 8) % 4]
            img = bg.copy()
            dr = ImageDraw.Draw(img)
            pulse = math.exp(-ph * 4.5)
            col = bg.getpixel((W // 2, 900))
            for k in range(3):
                rr = 180 + (ph + k) * 330
                dr.ellipse([W / 2 - rr, 900 - rr, W / 2 + rr, 900 + rr], outline=mix(col, (255, 255, 255), 0.5 - k * 0.15 - ph * 0.3), width=10)
            for gy in (1330, 1400):
                dr.line([(0, gy), (W, gy)], fill=mix(col, (255, 255, 255), 0.25), width=3)
            # xác định đang ở đoạn nào
            in_finale = b >= intro + rounds * per_round
            performer, rel, rd = None, 0.0, -1
            if intro <= b < intro + rounds * per_round:
                rd = int((b - intro) // per_round)
                rel = (b - intro) - rd * per_round
                performer = 0 if rel < 4 else (1 if rel < 8 else None)
            counted = min(rounds, rd + (1 if rel >= 8 else 0)) if rd >= 0 else 0
            if in_finale:
                counted = rounds
            totals = (sum(s_[0] for s_ in scores[:counted]), sum(s_[1] for s_ in scores[:counted]))
            # khán giả
            for i in range(6):
                cx = 110 + i * 172
                cp = pose_at(crowd_seq, max(0.0, T - 0.12 * i), bpm)
                draw_person(dr, build(cp, cx, crowd_ground, 30, 1 if i % 2 else -1), PALETTE[crowd_cols[i]], 30,
                            face="laugh" if pulse > 0.5 else "smile", facing=1 if i % 2 else -1)
            # hai người nhảy
            for k in (0, 1):
                F = faces[k]
                if in_finale:
                    lt = T - (intro + rounds * per_round) * beat
                    pose = act_pose("jump" if k == winner else "cry", lt + 0.2 * k)
                elif b < intro or performer == k:
                    pose = pose_at(seqs[k], max(0.0, T - 0.0), bpm)
                else:  # người kia đứng xem và vỗ tay cổ vũ
                    pose = act_pose("clap", T + 0.3 * k)
                pts = build(pose, xs[k], ground, s, F)
                dr.ellipse([xs[k] - 1.8 * s, ground - 12, xs[k] + 1.8 * s, ground + 22], fill=mix(col, (0, 0, 0), 0.5))
                active = (performer == k) or (b < intro)
                face = "O" if (in_finale and k != winner) else ("laugh" if (active and pulse > 0.4) or (in_finale and k == winner) else "smile")
                draw_person(dr, pts, PALETTE[colors[k]], s, face=face, facing=F, tears=(in_finale and k != winner), t=T)
                text_outline(dr, (xs[k], ground + 70), names[k], font(44), width=5)
                if in_finale and k == winner:  # cúp đứng cạnh người thắng, không đè lên chữ
                    _trophy(dr, xs[k] - F * 190, ground - 24 * 2.3, 2.3)
            # điểm của vòng vừa nhảy xong
            if rd >= 0 and 8 <= rel < 10:
                for k in (0, 1):
                    rise = (rel - 8) * 40
                    text_outline(dr, (xs[k], 560 - rise), f"+{scores[rd][k]}", font(96), fill=(255, 235, 80), outline=(30, 20, 40), width=9)
                for i in range(6):
                    em = "heart" if i % 2 == 0 else "sparkle"
                    draw_emote(dr, em, 110 + i * 172, crowd_ground - 30 * 7.6 - 10, T + i, 0.7)
            # dòng chữ chính ở giữa (ngay dưới bảng điểm, trên đầu hai người nhảy)
            msg = None
            if T < 2.8:
                msg = "Ai nhảy đỉnh hơn?"
            elif rd >= 0 and rel < 2 and not in_finale:
                msg = f"VÒNG {rd + 1}"
            elif in_finale:
                lt = b - (intro + rounds * per_round)
                msg = f"{names[winner].upper()} THẮNG!" if lt < 4 else "Bạn chọn ai? Bình luận 1 hoặc 2!"
            if msg:
                size = 108 if T < 2.8 else 76
                pop = smooth(((T if T < 2.8 else (b - int(b)) + 0.2)) / 0.2)
                f = font(size)
                for li, ln in enumerate(wrap(dr, msg, font(int(size * (0.85 + 0.15 * pop))) or f, 960)[:2]):
                    text_outline(dr, (W / 2, 430 + int(size * 0.95) * li), ln, f, fill=(255, 235, 80), outline=(30, 20, 40), width=9)
            if in_finale:  # pháo giấy
                lt = T - (intro + rounds * per_round) * beat
                for (cx, cy, c_, sp) in confetti:
                    y = (cy + lt * 520 * sp) % 1700
                    dr.rectangle([cx, y, cx + 14, y + 22], fill=c_)
            _scoreboard(dr, names, totals, performer)
            text_outline(dr, (120, 215), C.STICK_SERIES.upper(), font(44), fill=(255, 255, 255), outline=(30, 20, 40), width=6, anchor="lm")
            stamp(img, logo)
            yield img

    video = _encode(frames(), total, [wav], "[1:a]aresample=48000,asetpts=PTS-STARTPTS[a]", out_dir / f"{name}.mp4", label="đại chiến ")
    return {"video": video, "duration": seconds, "bpm": bpm, "music": src, "seed": seed, "winner": names[winner],
            "scores": scores}


# ============================================================ kể chuyện
_GENERIC = re.compile(r"^(robot|người|nhân vật|stick|que\b|người que|chàng que|cô que)", re.I)
PALETTE_ORDER = ["blue", "red", "green", "orange", "purple", "pink"]


_ACT_ALIAS = {"đi": "walk", "bước": "walk", "chạy": "run", "vẫy": "wave", "chào": "wave", "nhảy múa": "dance",
              "múa": "dance", "nhảy": "jump", "nghĩ": "think", "suy": "think", "nói": "talk", "kể": "talk",
              "khóc": "cry", "cười": "laugh", "ngã": "fall", "té": "fall", "chỉ": "point", "ngạc": "surprise",
              "sợ": "surprise", "ngồi": "sit", "vỗ": "clap", "đứng": "idle"}
_BG_ALIAS = {"tuyết": "winter", "mùa đông": "winter", "mưa": "rain", "công viên": "park", "vườn": "park", "phố": "street",
             "đường": "street", "nhà": "indoor",
             "phòng": "indoor", "đêm": "night", "tối": "night", "biển": "beach", "bãi": "beach"}


def _alias(value, table, valid, default):
    v = str(value or "").strip().lower()
    if v in valid:
        return v
    for key, out in table.items():
        if key in v:
            return out
    return default


def _cast_names(st):
    """AI hay đặt tên chung chung như 'Robot Que', 'Người que'. Đổi sang nhân vật cố định của kênh (cùng một người luôn
    được đổi thành cùng một tên trong cả truyện)."""
    spare = [gags.CAST["A"], gags.CAST["B"]]
    mapping = {}
    for sc in st.get("scenes", []):
        for ch in sc.get("characters") or []:
            nm = str(ch.get("name", "")).strip()
            if _GENERIC.match(nm) or not nm:
                if nm.lower() not in mapping:
                    mapping[nm.lower()] = spare[len(mapping) % len(spare)]
                ch["name"] = mapping[nm.lower()]
                if str(sc.get("speaker", "")).strip().lower() == nm.lower():
                    sc["speaker"] = ch["name"]
    return st


def normalize_story(st):
    """Sửa các giá trị AI viết sai (hành động/nền/màu lạ) về giá trị hợp lệ."""
    st = _cast_names(st)
    scenes = []
    for sc in st.get("scenes", []):
        chars = []
        for i, ch in enumerate(sc.get("characters") or [{"name": "Nhân vật", "action": "idle"}][:1]):
            act = _alias(ch.get("action", "idle"), _ACT_ALIAS, ACTIONS, "idle")
            color = str(ch.get("color", "")).strip().lower()
            nm = str(ch.get("name", f"Nhân vật {i + 1}"))[:14]
            kind = species(nm)
            default = {"cat": "orange", "dog": "brown", "bear": "brown", "panda": "white", "rabbit": "white",
                       "pig": "pink", "fox": "rust", "tiger": "gold", "mouse": "gray"}.get(kind, gags.CAST_COLORS.get(nm.lower(), PALETTE_ORDER[i % len(PALETTE_ORDER)]))
            then = [_alias(x, _ACT_ALIAS, ACTIONS, "idle") for x in (ch.get("then") or [])][:2]
            chars.append({"name": nm, "action": act, "then": then,
                          "color": color if color in PALETTE else default,
                          "side": str(ch.get("side", "")).lower() if str(ch.get("side", "")).lower() in SIDES else None})
        chars = chars[:3]
        sides = ["center"] if len(chars) == 1 else (["left", "right"] if len(chars) == 2 else ["left", "center", "right"])
        for ch, sd in zip(chars, sides):
            ch["side"] = sd  # xếp lại vị trí cho không chồng lên nhau
        scenes.append({"narration": " ".join(str(sc.get("narration", "")).split()),
                       "background": _alias(sc.get("background", "park"), _BG_ALIAS, BACKGROUNDS, "park"),
                       "characters": chars,
                       "bubble": " ".join(str(sc.get("bubble", "")).split())[:60],
                       "speaker": str(sc.get("speaker", "")).strip()})
    return {"title": st.get("title", "Truyện " + C.STICK_SERIES)[:80], "hook": st.get("hook", ""),
            "caption": st.get("caption", ""), "hashtags": [h for h in st.get("hashtags", []) if h],
            "scenes": [s for s in scenes if s["narration"]]}


def _rx(*words):
    """Khớp NGUYÊN TỪ (không khớp chữ nằm trong từ khác, vd 'chợ' không khớp 'chợt', 'an' không khớp 'bạn')."""
    return re.compile(r"(?<!\w)(?:" + "|".join(words) + r")(?!\w)")


_KEY_ACT = [  # cụ thể đặt trước, chung chung đặt sau
    (_rx("khóc", "nước mắt", "nức nở", "rưng rưng"), "cry"),
    (_rx("ngã", "té", "vấp", "trượt chân", "ngã nhào"), "fall"),
    (_rx("chạy", "đuổi theo", "phóng đi", "lao tới", "vụt"), "run"),
    (_rx("hét", "giật mình", "ngạc nhiên", "kinh ngạc", "hoảng", "sợ hãi"), "surprise"),
    (_rx("cười", "vui sướng", "hạnh phúc", "ha ha", "hớn hở", "reo lên", "mừng rỡ"), "laugh"),
    (_rx("nghĩ", "băn khoăn", "tự hỏi", "phân vân", "suy tư"), "think"),
    (_rx("nhảy múa", "khiêu vũ", "múa"), "dance"),
    (_rx("nhảy", "bật lên", "phấn khích"), "jump"),
    (_rx("vẫy", "chào", "tạm biệt"), "wave"),
    (_rx("chỉ tay", "chỉ về", "chỉ vào"), "point"),
    (_rx("vỗ tay", "hoan hô"), "clap"),
    (_rx("ngồi", "ngả lưng"), "sit"),
    (_rx("đi bộ", "bước", "dạo", "đi tìm", "đi khắp", "tiến"), "walk"),
]
_KEY_BG = [(_rx("tuyết", "mùa đông", "lạnh giá", "băng giá", "trời lạnh", "se lạnh", "giá rét"), "winter"),
           (_rx("mưa", "mưa rào", "trời mưa", "mưa to"), "rain"), (_rx("biển", "sóng", "cát"), "beach"), (_rx("đêm", "tối", "trăng", "khuya"), "night"),
           (_rx("phòng", "bếp", "giường", "trong nhà", "về nhà", "bàn học"), "indoor"),
           (_rx("phố", "đường phố", "chợ", "cửa hàng", "quán", "siêu thị", "xe buýt"), "street")]
_KEY_EMOTE = [(re.compile(r"(?<!\w)(?:yêu(?! cầu)|thương|trái tim|nhớ nhung|ôm nhau|ôm chầm|ôm chặt|ôm lấy)(?!\w)"), "heart"),
              (_rx("ý tưởng", "nghĩ ra", "chợt nhớ", "bỗng hiểu"), "bulb"),
              (_rx("ngủ", "ngáp", "buồn ngủ"), "zzz"), (_rx("giận", "tức giận", "cáu", "bực"), "anger"),
              (_rx("tiền", "vàng", "giàu"), "money")]
_ALL = _rx("cả hai", "hai bạn", "hai người", "cả nhóm", "tất cả", "cùng nhau", "cùng")


def _subject(sc):
    """Nhân vật được nhắc trong lời kể (hoặc người đầu tiên). Khớp nguyên từ nên tên 'An' không nhận nhầm 'bạn'."""
    n = sc["narration"].lower()
    for i, ch in enumerate(sc["characters"]):
        full = ch["name"].lower()
        for tok in {full, full.split()[-1]}:
            if len(tok) >= 2 and re.search(rf"(?<!\w){re.escape(tok)}(?!\w)", n):
                return i
    return 0


def align_story(st):
    """Hình vẽ phải KHỚP lời kể. AI nhỏ hay để nhân vật đứng im dù lời kể nói đang chạy/khóc/ngã..., nên chương trình
    tự đọc lời kể: nhân vật chính đang đứng im thì đổi sang đúng hành động, nền công viên mặc định thì đổi theo nơi
    được nhắc tới, và thêm biểu tượng (!, ?, tim, bóng đèn...) để người xem hiểu cảm xúc."""
    for sc in st["scenes"]:
        n = sc["narration"].lower()
        i = _subject(sc)
        sub = sc["characters"][i]
        if sub["action"] == "idle":
            for rx, act in _KEY_ACT:
                if rx.search(n):
                    sub["action"] = act
                    if _ALL.search(n):  # "cả hai ngã nhào": mọi nhân vật đang đứng im cùng làm hành động đó
                        for ch in sc["characters"]:
                            if ch["action"] == "idle":
                                ch["action"] = act
                    break
        if sc["background"] == "park":
            for rx, bg in _KEY_BG:
                if rx.search(n):
                    sc["background"] = bg
                    break
        sc["emotes"] = {}
        if sc is st["scenes"][0] and st.get("from_llm") and sub["action"] in ("idle", "walk", "talk"):
            sub["action"] = "surprise"  # cảnh đầu phải có chuyển động mạnh ngay giây đầu
        for ci, ch in enumerate(sc["characters"]):
            if ch["action"] in EMOTE_OF_ACTION:
                sc["emotes"][ci] = EMOTE_OF_ACTION[ch["action"]]
        for rx, em in _KEY_EMOTE:
            if rx.search(n):
                sc["emotes"][i] = em
                break
    # Nền nhất quán: AI hay đổi nền liên tục khiến người xem rối. Chỉ đổi nền khi lời kể thật sự nhắc tới nơi khác.
    from collections import Counter
    if st["scenes"]:
        main_bg = Counter(sc["background"] for sc in st["scenes"]).most_common(1)[0][0]
        for sc in st["scenes"]:
            if sc["background"] != main_bg:
                named = [bg for rx, bg in _KEY_BG if rx.search(sc["narration"].lower())]
                if sc["background"] not in named:
                    sc["background"] = main_bg
    return st


_VI = set("ăâđêôơưàáạảãằắặẳẵầấậẩẫèéẹẻẽềếệểễìíịỉĩòóọỏõồốộổỗờớợởỡùúụủũừứựửữỳýỵỷỹ")


def story_problems(st, n_scenes):
    """Kiểm tra truyện AI viết có đủ để đăng không. Trả về danh sách lý do chưa đạt (rỗng = đạt)."""
    sc = st["scenes"]
    out = []
    if len(sc) < max(3, min(5, n_scenes)):
        out.append(f"chỉ có {len(sc)} cảnh")
    lens = [len(s["narration"].split()) for s in sc]
    if lens and (min(lens) < 4 or max(lens) > 40):
        out.append("có lời kể quá ngắn hoặc quá dài")
    seen = []
    for s in sc:
        if any(_dup(s["narration"], x) for x in seen):
            out.append("có hai cảnh lời kể gần giống nhau")
            break
        seen.append(s["narration"])
    names = {c["name"].lower() for s in sc for c in s["characters"]}
    if len(names) > 4:
        out.append(f"quá nhiều nhân vật ({len(names)}), người xem sẽ rối")
    acts = {c["action"] for s in sc for c in s["characters"]}
    if len(acts) < 3:
        out.append("nhân vật hầu như không làm gì khác nhau, hình sẽ đơn điệu")
    if sc and sum(1 for s in sc if any(ch in _VI for ch in s["narration"].lower())) < 0.6 * len(sc):
        out.append("lời kể có vẻ không phải tiếng Việt")
    if sc and len(sc[-1]["narration"].split()) < 6:
        out.append("cảnh cuối quá ngắn, chưa có kết")
    return out


def _dup(a, b):
    wa, wb = set(re.findall(r"\w+", a.lower())), set(re.findall(r"\w+", b.lower()))
    return bool(wa and wb) and len(wa & wb) / len(wa | wb) >= 0.8


def describe_story(st):
    """Tóm tắt truyện để in ra màn hình cho bạn xem trước khi đăng."""
    lines = [f"📖 {st['title']}"]
    for i, s in enumerate(st["scenes"], 1):
        who = ", ".join(f"{c['name']}({c['action']})" for c in s["characters"])
        lines.append(f"  {i}. [{s['background']}] {who}\n     {s['narration']}")
    return "\n".join(lines)


def parse_script(text):
    """Kịch bản tự viết. Mỗi dòng là một cảnh:  lời kể | nền | Tên:hành động, Tên:hành động | Tên: thoại
    Dòng '# tiêu đề: ...' đặt tiêu đề. Chỉ cần lời kể là đủ, các phần còn lại có thể bỏ."""
    title, scenes = "Truyện " + C.STICK_SERIES, []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("#"):
            m = re.match(r"#\s*(tiêu đề|title)\s*:\s*(.+)", line, re.I)
            if m:
                title = m.group(2).strip()
            continue
        parts = [x.strip() for x in line.split("|")]
        sc = {"narration": parts[0], "background": parts[1] if len(parts) > 1 and parts[1] else "park", "characters": [],
              "bubble": "", "speaker": ""}
        if len(parts) > 2 and parts[2]:
            for item in parts[2].split(","):
                nm, _, ac = item.partition(":")
                first, *then = [x.strip() for x in ac.split(">")]  # "run>fall" = chạy rồi ngã
                sc["characters"].append({"name": nm.strip(), "action": first or "idle", "then": then})
        if len(parts) > 3 and parts[3]:
            who, _, say = parts[3].partition(":")
            sc["speaker"], sc["bubble"] = (who.strip(), say.strip()) if say else ("", parts[3])
        scenes.append(sc)
    return normalize_story({"title": title, "scenes": scenes})


# ============================================================ NHỊP KỂ: từng vế câu có giọng, phụ đề, động tác, đồ vật riêng
_SAY = _rx("nói", "hỏi", "gọi", "bảo", "nhắn", "thách", "rủ", "đề nghị", "nài nỉ", "thú nhận", "reo", "kêu", "đáp", "la hét")
_ENTER = _rx("xuất hiện", "bước vào", "bước tới", "chạy tới", "đi tới", "chạy đến", "đi đến", "ghé qua", "đứng ở trạm")
_CONJ = {"rồi", "nhưng", "thì", "và", "mà", "khi", "nên", "vì", "để", "bỗng", "liền"}
_REACT = {"fall", "surprise", "cry", "laugh", "jump", "clap"}   # phản ứng: xảy ra SAU sự việc, thường ở cuối câu
ACT_RX = {}
for _r, _a in _KEY_ACT:
    ACT_RX.setdefault(_a, _r)
ACT_RX["talk"] = _SAY
LEAD, GAP, TAIL = 0.25, 0.08, 0.5   # khoảng lặng đầu cảnh, giữa các vế, cuối cảnh (giây)


def split_beats(text, max_beats=3):
    """Chia một câu kể thành các vế (tối đa 3): ở dấu phẩy hoặc ở liên từ (rồi, nhưng, thì, và, mà...). Mỗi vế được đọc,
    hiện phụ đề và diễn hình RIÊNG nên tiếng và hình luôn đi cùng nhau."""
    text = " ".join(text.split())
    if len(text.split()) <= 7:
        return [text]
    out = []
    for p in (x.strip() for x in re.split(r"(?<=[,;:])\s+", text) if x.strip()):
        w = p.split()
        if len(w) > 9:
            cands = [k for k, x in enumerate(w) if x.lower().strip(",.!?") in _CONJ and 3 <= k <= len(w) - 3]
            if cands:
                k = min(cands, key=lambda c: abs(c - len(w) / 2))
                out += [" ".join(w[:k]), " ".join(w[k:])]
                continue
        out.append(p)
    merged = []
    for p in out:
        if merged and len(p.split()) < 3:
            merged[-1] += " " + p
        else:
            merged.append(p)
    while len(merged) > 1 and len(merged[0].split()) < 3:
        merged[1] = merged[0] + " " + merged[1]
        merged.pop(0)
    while len(merged) > max_beats:
        k = min(range(len(merged) - 1), key=lambda i: len(merged[i].split()) + len(merged[i + 1].split()))
        merged[k:k + 2] = [merged[k] + " " + merged[k + 1]]
    return merged


def _mentions(sc, text):
    t = text.lower()
    out = []
    for i, ch in enumerate(sc["characters"]):
        full = ch["name"].lower()
        if any(len(tok) >= 2 and re.search(rf"(?<!\w){re.escape(tok)}(?!\w)", t) for tok in {full, full.split()[-1]}):
            out.append(i)
    return out


def _action_beat(act, texts, ment, ci):
    """Hành động `act` của nhân vật ci diễn ở vế nào: vế có từ khoá của hành động đó, nếu không có thì phản ứng
    (ngã, ngạc nhiên, khóc, cười...) diễn ở vế cuối (sau sự việc), còn lại diễn từ vế đầu."""
    nb = len(texts)
    if act in ("idle", "sit") or nb == 1:
        return 0
    rx = ACT_RX.get(act)
    hits = [b for b, t in enumerate(texts) if rx and rx.search(t.lower())]
    mine = [b for b in hits if ci in ment[b]]
    if mine:
        return mine[0]
    if hits:
        return hits[0]
    first = next((b for b in range(nb) if ci in ment[b]), None)
    if act in _REACT:
        return nb - 1
    return 0 if first is None else first


def plan_beats(sc):
    """Lập kế hoạch cho từng vế câu của một cảnh: ai bước vào, ai làm động tác gì, đồ vật nào hiện ra, biểu tượng nào bật lên."""
    import props
    texts = split_beats(sc["narration"])
    nb = len(texts)
    ment = [_mentions(sc, t) for t in texts]
    subj = _subject(sc)
    chars = sc["characters"]
    for ci, ch in enumerate(chars):
        ch["enter"] = None   # nhân vật chỉ hiện ra khi lời kể nói họ xuất hiện
        first = next((b for b in range(nb) if ci in ment[b]), None)
        if first is not None and _ENTER.search(texts[first].lower()):
            ch["enter"] = first
        acts = [ch["action"]] + list(ch.get("then") or [])
        tl = {}
        if len(acts) > 1:  # chuỗi động tác tự viết: chia đều theo thời gian của cảnh
            for k, a in enumerate(acts):
                tl[k * nb / len(acts)] = a
        else:
            for b in range(nb):  # động tác đọc từ chính lời kể của từng vế
                if ci in ment[b] and ment[b][0] == ci:
                    for rx, act in _KEY_ACT:
                        if rx.search(texts[b].lower()):
                            tl[float(b)] = act
                            break
            if ch["action"] != "idle" and ch["action"] not in tl.values():
                tl[float(_action_beat(ch["action"], texts, ment, ci))] = ch["action"]
        if not tl or min(tl) > 0:
            tl[0.0] = "idle"
        if ch["enter"] is not None:
            tl = {max(p, float(ch["enter"])): a for p, a in tl.items()}
            tl.setdefault(float(ch["enter"]), "idle")
        ch["tl"] = sorted(tl.items())
    # biểu tượng cảm xúc theo từng vế
    beats = [{"text": t, "emotes": {}, "bubble": False} for t in texts]
    for b, t in enumerate(texts):
        who = ment[b][0] if ment[b] else subj
        for rx, em in _KEY_EMOTE:
            if rx.search(t.lower()):
                beats[b]["emotes"][who] = em
                break
        if _SAY.search(t.lower()) and not any(x["bubble"] for x in beats):
            beats[b]["bubble"] = True
    if sc["bubble"] and not any(x["bubble"] for x in beats):
        beats[-1]["bubble"] = True
    # đồ vật hiện ra ở đúng vế nhắc tới
    sc_props, seen = [], set()
    for b, t in enumerate(texts):
        for name in props.find_props(t):
            if name in seen or len(sc_props) >= 3:
                continue
            seen.add(name)
            who = ment[b][0] if ment[b] else subj
            tl_ = t.lower()
            sc_props.append({"name": name, "beat": b, "who": who, "who_name": chars[who]["name"] if chars else "",
                             "label": "10" if name == "paper" and "mười" in sc["narration"].lower() else "",
                             "open": name == "fridge" and "mở" in sc["narration"].lower(),
                             # "đặt trước cửa", "nằm dưới đất", "mở hộp" -> đồ vật đặt dưới đất chứ không cầm trên tay
                             "where": "ground" if re.search(r"(?<!\w)(?:đặt|nằm|để ở|dưới đất|trên đất|trước cửa|mở)(?!\w)", tl_)
                                      and name in ("gift", "box", "fish", "money", "stone", "basket", "carrot", "apple") else None,
                             "shake": bool(re.search(r"(?<!\w)(?:lắc|rung)(?!\w)", tl_))})
    if "gift" in seen and "box" in seen:
        sc_props = [p for p in sc_props if p["name"] != "box"]
    sc["props"] = sc_props
    if any(p["name"] == "money" for p in sc_props):
        for bt in beats:
            bt["emotes"] = {k: v for k, v in bt["emotes"].items() if v != "money"}
    sc["beats"] = beats
    return sc


def link_story(scenes):
    """Nối các cảnh với nhau cho hợp lý:
    - Đã có "hộp quà" thì chữ "hộp" ở sau vẫn là chính hộp quà đó (không vẽ thêm một thùng giấy khác).
    - "mở" hộp/tủ: nắp mở ra từ đúng vế câu đó.
    - Đồ vật còn nằm lại sang cảnh kế tiếp (một cảnh), ở trạng thái cuối (hộp đã mở vẫn mở), đặt dưới đất.
    - Nhân vật chưa có ở cảnh trước mà chỉ được nhắc tới ở giữa cảnh thì xuất hiện đúng lúc được nhắc tới; nếu lúc đó có
      hộp đang mở và lời kể nói "bên trong" thì nhân vật chui ra từ trong hộp."""
    import props
    seen, prev, prev_bg, prev_names, prev_open = set(), [], None, set(), set()
    for si, sc in enumerate(scenes):
        texts = [b["text"].lower() for b in sc["beats"]]
        for p in sc["props"]:
            if p["name"] == "box" and "gift" in seen:
                p["name"] = "gift"
        # đã có xe buýt thì "chiếc xe" ở sau vẫn là xe buýt đó
        if "bus" in seen and not any(p["name"] == "bus" for p in sc["props"]):
            kb = next((k for k, t in enumerate(texts) if re.search(r"(?<!\w)xe(?!\w)", t)), None)
            if kb is not None and sc["characters"]:
                sc["props"].append({"name": "bus", "beat": kb, "who": 0, "who_name": sc["characters"][0]["name"], "label": "",
                                    "open": False, "where": None, "shake": False})
        uniq, names = [], []
        for p in sc["props"]:
            if p["name"] not in names:
                names.append(p["name"])
                uniq.append(p)
        sc["props"] = uniq
        # "mở" (nhưng không phải "chưa kịp mở", "không mở")
        ob = next((k for k, t in enumerate(texts) if re.search(r"(?<!\w)mở(?!\w)", t)
                   and not re.search(r"(?:chưa|không|chẳng)(?: kịp)? mở", t)), None)
        closes = any(re.search(r"(?<!\w)đóng(?!\w)", t) for t in texts)
        for p in sc["props"]:
            if p["name"] in ("box", "gift", "fridge"):
                was_open = p["name"] in prev_open and not closes  # cảnh trước đã mở thì vẫn mở
                p["open"] = ob is not None or was_open
                p["open_beat"] = 0 if was_open else (ob if ob is not None else 0)
        mentioned = {p["name"] for p in sc["props"]}
        vanished = any(re.search(r"biến mất|mất tiêu|không còn", t) for t in texts)
        if sc["background"] == prev_bg and not mentioned and not vanished:  # chỉ mang đồ cũ sang cảnh không nhắc đồ vật mới (đỡ rối hình)
            for q in prev:
                if q["name"] in mentioned or q["name"] in props.BIG or q.get("carried") or len(sc["props"]) >= 3:
                    continue
                who = next((i for i, c in enumerate(sc["characters"]) if c["name"] == q.get("who_name")), None)
                if who is None:
                    continue
                sc["props"].append(dict(q, beat=0, who=who, where="ground", carried=True, shake=False,
                                        open_beat=0, open=q.get("open", False)))
        seen |= {p["name"] for p in sc["props"]}
        # nhân vật xuất hiện giữa cảnh
        box = next((p for p in sc["props"] if p["name"] in ("box", "gift") and p.get("open")), None)
        for ci, ch in enumerate(sc["characters"]):
            first = next((b for b, t in enumerate(texts) if ch["name"].lower() in t or (species(ch["name"]) != "human" and
                          re.search(r"(?<!\w)(?:chú|con|bé) (?:mèo|chó|cún|thỏ|gấu)", t))), None)
            # cảnh đầu không ẩn ai (giây đầu video không được trống); phải còn người khác trên hình lúc đầu cảnh
            others = any(j != ci and not next((b for b, t in enumerate(texts) if c2["name"].lower() in t), 0)
                         for j, c2 in enumerate(sc["characters"]))
            if si > 0 and others and ch.get("enter") is None and first and ch["name"] not in prev_names:
                ch["enter"] = first
                ch["tl"] = [(max(p_, float(first)), a_) for p_, a_ in ch["tl"]]
            ch["from_box"] = bool(box and ch.get("enter") is not None and box["beat"] <= ch["enter"]
                                  and "bên trong" in texts[ch["enter"]])
        prev, prev_bg = sc["props"], sc["background"]
        prev_open = {p["name"] for p in sc["props"] if p.get("open")}
        prev_names = {c["name"] for c in sc["characters"]}
    return scenes


def blend_pose(a, b, k):
    """Chuyển mượt từ tư thế này sang tư thế kia trong khoảng 0,18 giây thay vì giật cục."""
    return {key: (a[key] * (1 - k) + b[key] * k) if isinstance(a[key], (int, float)) and isinstance(b.get(key), (int, float))
            else b.get(key, a[key]) for key in a}


def _pos_time(sc, pos):
    """Đổi vị trí tính theo vế (0.0 = đầu cảnh, 1.5 = giữa vế thứ hai) ra giây trong cảnh."""
    if pos <= 0:
        return 0.0
    bi = min(int(pos), len(sc["beats"]) - 1)
    b = sc["beats"][bi]
    return b["lt0"] + (pos - bi) * b["dur"]


SFX_OF_ACTION = {"fall": ("thud", 0.3, 1.0), "jump": ("boing", 0.0, 0.7), "surprise": ("gasp", 0.0, 0.6), "run": ("whoosh", 0.0, 0.5),
                 "cry": ("womp", 0.1, 0.6)}
SFX_OF_EMOTE = {"bulb": ("ding", 0.0, 0.6), "heart": ("chime", 0.0, 0.5)}


def story_events(scenes):
    """Âm thanh đi kèm sự việc trên hình, tính theo giây của cả video."""
    ev, amb = [], []
    for sc in scenes:
        t0 = sc["t0"]
        if sc["background"] in ("rain", "winter"):
            amb.append((t0, t0 + sc["dur"], "rain" if sc["background"] == "rain" else "wind"))
        for pr in sc["props"]:
            ev.append((t0 + sc["beats"][pr["beat"]]["lt0"], "coin" if pr["name"] == "money" else "pop", 0.7))
        for ci, ch in enumerate(sc["characters"]):
            if ch["enter"] is not None:
                ev.append((t0 + _pos_time(sc, ch["enter"]), "whoosh", 0.5))
            for lt, act in ch["segs"]:
                if act in SFX_OF_ACTION:
                    kind, off, g = SFX_OF_ACTION[act]
                    ev.append((t0 + lt + off, kind, g))
        for bt in sc["beats"]:
            for em in bt["emotes"].values():
                if em in SFX_OF_EMOTE:
                    kind, off, g = SFX_OF_EMOTE[em]
                    ev.append((t0 + bt["lt0"] + off, kind, g))
    ev.sort()
    out = []
    for e in ev:  # bỏ âm thanh cùng loại trùng nhau trong 0,2 giây
        if not any(o[1] == e[1] and abs(o[0] - e[0]) < 0.2 for o in out):
            out.append(e)
    return out, amb


def _narration_from_beats(scenes, out_wav, total_s):
    """Ghép giọng của từng vế câu vào đúng giây của nó trên một đường tiếng duy nhất."""
    from dub import _read_wav
    sr = 22050
    buf = np.zeros(int(total_s * sr) + sr, dtype=np.int32)
    for sc in scenes:
        for b in sc["beats"]:
            if b.get("voice"):
                v = np.asarray(_read_wav(b["voice"]), dtype=np.int32)
                i = int((sc["t0"] + b["lt0"]) * sr)
                buf[i:i + len(v)] += v[:max(0, len(buf) - i)]
    buf = np.clip(buf[:int(total_s * sr)], -32768, 32767).astype("<i2")
    with wave.open(str(out_wav), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(buf.tobytes())
    return Path(out_wav)


def _envelope(wav, total_frames):
    """Độ lớn tiếng nói theo từng khung hình (để nhân vật mấp máy miệng đúng lúc giọng kể đang nói)."""
    if not wav:
        return np.zeros(total_frames + 2)
    with wave.open(str(wav)) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(float)
        sr = w.getframerate()
    n = int(sr / FPS)
    env = np.array([np.sqrt(np.mean(a[i:i + n] ** 2)) if len(a[i:i + n]) else 0 for i in range(0, len(a), n)])
    env = np.clip(env / max(1.0, env.max()) * 1.6, 0, 1)
    return np.concatenate([env, np.zeros(max(0, total_frames + 2 - len(env)))])


def make_story(story, out_dir, voice=True, seed=None, name="story"):
    import props
    import sfx
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    _bg_pick["seed"] = seed if seed is not None else random.randrange(1 << 30)
    story = align_story(story)
    scenes = story["scenes"]
    for sc in scenes:
        plan_beats(sc)
    used = sorted({sc["background"] for sc in scenes})
    n_p = sum(is_painted(b) for b in used)
    if n_p:
        print(f"   🖼  Nền tranh AI: {n_p}/{len(used)} loại cảnh" + ("" if n_p == len(used) else " (còn lại dùng nền vẽ phẳng, chạy aibg để vẽ thêm)"))
    link_story(scenes)
    if voice:
        print(f"   🎙  Giọng kể: {recap.voice_label()}")
    # ---- đồng hồ chung: giọng từng vế câu quyết định hình đổi lúc nào ----
    for i, sc in enumerate(scenes):
        t = LEAD
        for k, b in enumerate(sc["beats"]):
            b["voice"] = None
            if voice:
                wav = out_dir / f"voice_{i:02d}_{k}.wav"
                recap.tts(b["text"], wav)
                b["voice"], b["vdur"] = wav, recap._audio_seconds(wav)
            else:
                b["vdur"] = max(0.8, len(b["text"].split()) / 2.8)
            b["lt0"], b["dur"] = t, max(0.9, b["vdur"] + GAP)
            t += b["dur"]
        sc["dur"] = max(2.2, t + TAIL)
        print(f"   🎙  cảnh {i + 1}/{len(scenes)}: {sc['dur']:.1f}s, {len(sc['beats'])} vế")
    total_s = sum(sc["dur"] for sc in scenes)
    t = 0.0
    for sc in scenes:
        sc["t0"], t = t, t + sc["dur"]
        for b in sc["beats"]:
            b["t0"] = sc["t0"] + b["lt0"]
        for pr in sc["props"]:
            pr["lt0"] = sc["beats"][pr["beat"]]["lt0"]
        for ch in sc["characters"]:
            ch["segs"] = [(_pos_time(sc, p), a) for p, a in ch["tl"]]
    total = int(total_s * FPS)
    mus, bpm, src = music.make_music(total_s + 0.5, out_dir / "music.wav", 100, seed)
    print(f"   🎵 {src}")
    events, ambient = story_events(scenes)
    sfx_wav = sfx.write(out_dir / "sfx.wav", events, total_s + 0.5, ambient)
    # ---- phụ đề: mỗi vế hiện đúng lúc giọng đọc vế đó ----
    cues = []
    for sc in scenes:
        for k, b in enumerate(sc["beats"]):
            end = sc["t0"] + (sc["dur"] - 0.15 if k == len(sc["beats"]) - 1 else b["lt0"] + b["vdur"] + 0.1)
            cues += subs.split_cue(b["text"], max(0.0, b["t0"] - 0.02), end if k else end, 22)
    cues.sort(key=lambda c: c[0])
    for i in range(len(cues) - 1):  # hai câu cùng hiện thì câu sau bị đẩy lên đè vào tên nhân vật
        if cues[i][1] > cues[i + 1][0] - 0.03:
            cues[i] = (cues[i][0], max(cues[i][0] + 0.2, cues[i + 1][0] - 0.03), cues[i][2])
    ass = subs.write_ass(out_dir / "story.ass", W, H, cues, font=C.SUB_FONT, sub_size=68, sub_align=2,
                         sub_margin_v=int(H * 0.205), duration=total_s, watermark=C.WATERMARK_TEXT or None,
                         wm_every=C.WATERMARK_EVERY, wm_opacity=C.WATERMARK_OPACITY)
    nar = _narration_from_beats(scenes, out_dir / "narration.wav", total_s + 0.5) if voice else None
    env_all = _envelope(nar, total)
    logo = logo_overlay()
    hook = story.get("hook_text") or story["title"]
    ground = STORY_GROUND

    def frames():
        si, prev_last, cam = 0, None, W / 2
        last = None
        for fi in range(total):
            T = fi / FPS
            while si < len(scenes) - 1 and T >= scenes[si + 1]["t0"]:
                si += 1
                prev_last = last
            sc = scenes[si]
            lt = T - sc["t0"]
            bi = max(i for i, b in enumerate(sc["beats"]) if b["lt0"] <= lt or i == 0)
            beat = sc["beats"][bi]
            ref = 0.0 if bi == 0 else beat["lt0"]
            img = background(sc["background"]).copy()
            dr = ImageDraw.Draw(img)
            animate_bg(sc["background"], dr, T, is_painted(sc["background"]))
            env = float(env_all[min(fi, len(env_all) - 1)])
            n = len(sc["characters"])
            s = {1: 96, 2: 86}.get(n, 72)               # người: cao ~6,9 s => 500-660px
            s_an = s * {1: 0.97, 2: 0.85}.get(n, 0.8)  # thú: thân rộng hơn nên thu nhỏ khi đứng chung để không chồng nhau
            # ---- trạng thái từng nhân vật tại thời điểm này ----
            st_ = []
            for ci, ch in enumerate(sc["characters"]):
                te = _pos_time(sc, ch["enter"]) if ch["enter"] is not None else 0.0
                if lt < te:
                    st_.append(None)  # chưa bước vào
                    continue
                segs = ch["segs"]
                k = max(j for j, (t_, _) in enumerate(segs) if t_ <= lt or j == 0)
                seg_t, act = segs[k]
                prev_act = segs[k - 1][1] if k > 0 else act
                facing = 1 if (ch["side"] != "right" or n == 1) else -1
                spans, x0 = [], W * (SIDES3 if n == 3 else SIDES)[ch["side"]]
                tot = 0.0
                for j, (t_, a_) in enumerate(segs):
                    end_ = segs[j + 1][0] if j + 1 < len(segs) else sc["dur"]
                    sp = min((120 if a_ == "walk" else 340) * (end_ - t_), 520) if a_ in ("walk", "run") else 0.0
                    spans.append(sp)
                    tot += sp
                cx = x0 - facing * tot / 2 + facing * (sum(spans[:k]) + spans[k] * smooth((lt - seg_t) / max(0.01, (segs[k + 1][0] if k + 1 < len(segs) else sc["dur"]) - seg_t)))
                if ch["enter"] is not None and not ch.get("from_box"):
                    cx += (1 - smooth((lt - te) / 0.5)) * (-1 if ch["side"] != "right" else 1) * W * 0.4
                kind0 = species(ch["name"])
                s_c = s if kind0 == "human" else s_an
                mg = 110 + (1.5 * s if kind0 == "human" else 2.4 * 1.3 * s_c)   # cách mép >= 110px (vùng an toàn Reels)
                cx = min(max(cx, mg), W - mg)
                st_.append({"s": s_c, "cx": cx, "facing": facing, "act": act, "prev": prev_act, "lt_act": lt - seg_t, "ci": ci, "ch": ch,
                            "dy": 0.0, "te": te})
            # nhân vật chui ra từ trong hộp: đứng đúng chỗ cái hộp, nhô dần lên trong 0,6 giây (hộp vẽ sau nên che phần dưới)
            for state in st_:
                if state and state["ch"].get("from_box"):
                    bx = next((p for p in sc["props"] if p["name"] in ("box", "gift")), None)
                    holder = st_[bx["who"]] if bx and bx["who"] < len(st_) and st_[bx["who"]] is not state else None
                    if holder:
                        state["cx"] = holder["cx"] + holder["facing"] * 3.0 * s
                        state["facing"] = -holder["facing"]
                        state["dy"] = (1 - smooth((lt - state["te"]) / 0.6)) * 1.6 * s
            # ---- đồ vật lớn ở phía sau ----
            def prop_xy(pr, state):
                where = pr.get("where") or props.WHERE[pr["name"]]
                if state is None:
                    return None
                animal = species(state["ch"]["name"]) != "human"
                f = state["facing"]
                ss = state["s"]
                if where == "over":
                    return state["cx"], ground - (6.2 * 1.3 if animal else 7.6) * ss
                if where == "front":
                    return state["cx"] + f * (3.3 if animal else 1.9) * ss, ground - (0.1 if animal else 3.0) * ss
                if where == "ground":  # đủ xa để tên hai nhân vật không dính vào nhau
                    return state["cx"] + f * (4.2 if animal else 3.0) * ss, ground
                return (W * 0.82 if n == 1 else W * 0.5), ground - 5
            shown = [pr for pr in sc["props"] if pr["beat"] <= bi]
            for pr in shown:
                if pr["name"] in props.BIG:
                    xy = prop_xy(pr, st_[pr["who"]] if st_[pr["who"]] else next((x for x in st_ if x), None))
                    if xy:
                        props.draw_prop(dr, pr["name"], xy[0], xy[1], s / 84 * 0.85, lt, (lt - sc["beats"][pr["beat"]]["lt0"]) / 0.3,
                                        **({"open_": pr["open"]} if pr["name"] == "fridge" else {}))
            anchor, tops = None, {}
            for state in st_:
                if state is None:
                    continue
                ci, ch, cx, facing, act = state["ci"], state["ch"], state["cx"], state["facing"], state["act"]
                kind = species(ch["name"])
                is_speaker = bool(sc["speaker"]) and sc["speaker"].lower() == ch["name"].lower() and beat["bubble"]
                talking = act == "talk" or is_speaker
                mouth = env if talking else 0.0
                tt = state["lt_act"] + ci * 0.37
                gy = ground + state.get("dy", 0.0)
                if not state.get("dy"):
                    sw_ = 1.8 * s if kind == "human" else 3.0 * s_an
                    dr.ellipse([cx - sw_, ground - 10, cx + sw_, ground + 22], fill=mix(img.getpixel((int(min(max(cx, 0), W - 1)), min(H - 1, ground + 30))), (0, 0, 0), 0.3))
                if kind != "human":
                    head, hr = draw_animal(dr, kind, cx - facing * 0.3 * s_an, gy, s_an, PALETTE[ch["color"]], act, tt, facing, mouth)
                    top = (head[0], head[1] - hr - 6)
                else:
                    pose = act_pose(act, tt)
                    if state["prev"] != act and state["lt_act"] < 0.18:
                        pose = blend_pose(act_pose(state["prev"], tt + 0.18), pose, smooth(state["lt_act"] / 0.18))
                    pts = build(pose, cx, gy, s, facing)
                    if act == "sit":
                        hx, hy = pts["hip"]
                        dr.rectangle([hx - 1.3 * s, hy + 0.15 * s, hx + 1.0 * s, hy + 0.5 * s], fill=(130, 85, 50))
                        dr.rectangle([hx - 1.1 * s, hy + 0.5 * s, hx - 0.9 * s, ground], fill=(110, 70, 40))
                        dr.rectangle([hx + 0.6 * s, hy + 0.5 * s, hx + 0.8 * s, ground], fill=(110, 70, 40))
                    draw_person(dr, pts, PALETTE[ch["color"]], s, face=face_for(act, mouth), mouth=mouth, facing=facing,
                                tears=(act == "cry"), t=lt, look=look_for(ch["name"], ci))
                    head = pts["head"]
                    top = (head[0], head[1] - HEADR * s - 6)
                if state.get("dy", 0.0) < 0.3 * s:  # đang chui ra khỏi hộp thì chưa hiện tên
                    text_outline(dr, (cx, ground + 64), ch["name"], font(40 if n == 1 else 36), width=5)
                tops[ci] = top
                if is_speaker:   # đuôi bóng thoại chạm đỉnh đầu (đầu giờ to hơn nên nhích điểm neo lên)
                    anchor = (head[0], head[1] - max(0.0, (hr * 0.8 if kind != "human" else HEADR * s) - 100))
            # ---- đồ vật nhỏ ở phía trước nhân vật ----
            slot = {}
            for pr in shown:
                if pr["name"] in props.BIG:
                    continue
                state = st_[pr["who"]]
                xy = prop_xy(pr, state)
                if xy:
                    j = slot.get(pr["who"], 0)
                    slot[pr["who"]] = j + (1 if props.WHERE[pr["name"]] == "front" else 0)
                    x, y = xy[0] - (state["facing"] * 3.4 * s * j if j else 0), xy[1]
                    if pr.get("shake") and bi == pr["beat"]:  # "lắc hộp quà": hộp rung lên
                        x += math.sin(lt * 42) * 9 * s / 84
                    opened = pr.get("open") and bi >= pr.get("open_beat", 0)
                    extra = ({"label": pr["label"]} if pr["name"] == "paper" else
                             ({"open_": bool(opened)} if pr["name"] in ("fridge", "box", "gift") else {}))
                    k_pop = 1.0 if pr.get("carried") else (lt - sc["beats"][pr["beat"]]["lt0"]) / 0.3
                    props.draw_prop(dr, pr["name"], x, y, s / 84, lt, k_pop, **extra)
            # ---- biểu tượng cảm xúc: theo động tác vừa bắt đầu và theo từng vế ----
            for state in st_:
                if state is None:
                    continue
                ci = state["ci"]
                em = beat["emotes"].get(ci)
                if not em and state["lt_act"] < 1.6 and state["act"] in EMOTE_OF_ACTION:
                    em = EMOTE_OF_ACTION[state["act"]]
                if not em and state["lt_act"] >= 1.6 and state["act"] in ("laugh", "dance", "clap"):
                    em = EMOTE_OF_ACTION[state["act"]]
                if em and ci in tops:
                    is_sp = bool(sc["speaker"]) and sc["speaker"].lower() == state["ch"]["name"].lower() and beat["bubble"]
                    draw_emote(dr, em, tops[ci][0] + (70 if is_sp else 0), tops[ci][1], lt, state["s"] / 60)
            if sc["bubble"] and beat["bubble"]:
                bubble(dr, sc["bubble"], anchor or (W / 2, 950))
            # ---- máy quay: mỗi vế câu đẩy vào một nhịp và lia theo người đang diễn ----
            act_x = [x["cx"] for x in st_ if x and (x["act"] not in ("idle",) or x["ci"] in _mentions(sc, beat["text"]))] or [W / 2]
            cam += (sum(act_x) / len(act_x) - cam) * 0.12
            z = 1.0 + 0.04 * smooth(lt / sc["dur"]) + 0.07 * max(0.0, 1 - (lt - ref) / 0.35)
            if z > 1.001:
                nw, nh = W / z, H / z
                cxm = W / 2 + max(-60, min(60, (cam - W / 2) * 0.25))
                left, top_ = min(max(0.0, cxm - nw / 2), W - nw), min(max(0.0, 950 - nh / 2), H - nh)
                img = img.crop((left, top_, left + nw, top_ + nh)).resize((W, H), Image.BILINEAR)
                dr = ImageDraw.Draw(img)
            if prev_last is not None and lt < 0.22:  # chuyển cảnh mềm thay vì cắt cụt
                img = Image.blend(prev_last, img, smooth(lt / 0.22))
                dr = ImageDraw.Draw(img)
            text_outline(dr, (120, 215), C.STICK_SERIES.upper(), font(44), fill=(255, 255, 255), outline=(30, 20, 40), width=6, anchor="lm")
            if story.get("episode"):  # nhãn số tập ngay dưới tên series
                text_outline(dr, (120, 262), f"TẬP {story['episode']}", font(38), fill=(255, 235, 80), outline=(30, 20, 40), width=6, anchor="lm")
            if T < 2.8:
                pop = smooth(T / 0.2)
                f = font(int(112 * (0.8 + 0.2 * pop)))
                if f:
                    for li, ln in enumerate(wrap(dr, hook, f, 940)[:3]):
                        text_outline(dr, (W / 2, 330 + 126 * li), ln, f, fill=(255, 235, 80), outline=(30, 20, 40), width=10)
            stamp(img, logo)
            last = img
            yield img

    if voice:
        flt = ("[1:a]aresample=48000,asplit=2[v1][v2];[2:a]aresample=48000,volume=0.5[m];"
               "[m][v1]sidechaincompress=threshold=0.03:ratio=10:attack=15:release=300[md];"
               "[3:a]aresample=48000,volume=0.7[sx];"
               "[md][v2][sx]amix=inputs=3:duration=longest:normalize=0,aformat=channel_layouts=stereo[a]")
        video = _encode(frames(), total, [nar, mus, sfx_wav], flt, out_dir / f"{name}.mp4", ass=ass, label="kể chuyện ")
    else:
        flt = ("[1:a]aresample=48000,volume=0.85[m];[2:a]aresample=48000,volume=0.7[sx];"
               "[m][sx]amix=inputs=2:duration=longest:normalize=0,aformat=channel_layouts=stereo[a]")
        video = _encode(frames(), total, [mus, sfx_wav], flt, out_dir / f"{name}.mp4", ass=ass, label="kể chuyện ")
    timeline = {"name": name, "fps": FPS, "total": total_s, "voice": bool(voice),
                "scenes": [{"t0": sc["t0"], "dur": sc["dur"], "background": sc["background"],
                            "beats": [{"t0": b["t0"], "vdur": b["vdur"], "text": b["text"]} for b in sc["beats"]],
                            "props": [{"name": p["name"], "t0": sc["t0"] + p["lt0"], "carried": bool(p.get("carried"))} for p in sc["props"]],
                            "characters": [{"name": c["name"], "enter": c["enter"], "segs": [(sc["t0"] + t_, a_) for t_, a_ in c["segs"]]}
                                           for c in sc["characters"]]} for sc in scenes],
                "sfx": [(round(t_, 2), k_) for t_, k_, _ in events]}
    (out_dir / "timeline.json").write_text(json.dumps(timeline, ensure_ascii=False, indent=1), encoding="utf-8")
    res = {"video": video, "duration": total_s, "music": src, "story": story}
    try:
        import qa
        res["qa"] = qa.check(out_dir)
        print("   " + qa.summary(res["qa"]))
    except Exception as e:  # kiểm tra chỉ để báo, không làm hỏng video
        print(f"   (bỏ qua bước tự kiểm tra đồng bộ: {e})")
    return res


# ============================================================ AI viết kịch bản và caption
SYNOPSIS_PROMPT = """Chủ đề: {topic}

Viết CỐT TRUYỆN cực ngắn cho một truyện hoạt hình người que vui (tổng dưới 90 chữ), đúng 5 dòng:
1. Mở đầu: nhân vật là ai, đang muốn gì.
2. Rắc rối: chuyện gì xảy ra cản trở họ.
3. Cao trào: nhân vật làm gì để giải quyết (có thể hài hước).
4. Kết: cái kết bất ngờ hoặc một bài học nhỏ.
5. Câu mở đầu giật gân: MỘT câu hỏi hoặc lời tuyên bố gây tò mò, tối đa 8 chữ, sẽ hiện thật to ở đầu video (ví dụ "Con mèo này làm gì thế?").
Chỉ 1 đến 3 nhân vật, CHỌN trong dàn nhân vật cố định của kênh: Tí Tếu (chàng xanh hay hậu đậu), Mít Ướt (bạn đỏ hay khóc nhè), Gấu Trúc Bông, Mèo Mướp, Cún Vàng, Thỏ Bông. TUYỆT ĐỐI không đặt tên chung chung như "người que" hay "robot que".
Chỉ viết 5 dòng, không giải thích."""

STORY_PROMPT = """Bạn là biên kịch phim hoạt hình người que ngắn, vui, cho Facebook Reels, viết bằng tiếng Việt.
Chủ đề: {topic}

CỐT TRUYỆN (phải bám sát, không đổi nhân vật):
{synopsis}

Viết kịch bản đúng {n} cảnh, mỗi cảnh MỘT dòng, các phần cách nhau bằng dấu | :
lời kể | nền | Tên:hành động, Tên:hành động | Tên: câu thoại ngắn

Nhiệm vụ từng cảnh:
{beats}

Quy tắc:
- Dòng đầu tiên: # tiêu đề: <tiêu đề hấp dẫn>
- lời kể: MỘT câu ngắn 8-16 chữ, giọng kể vui, vào chuyện ngay. Cảnh 1 phải bắt đầu bằng một sự việc bất ngờ hoặc câu hỏi gây tò mò, KHÔNG giới thiệu dài dòng. Lời kể PHẢI nói rõ nhân vật đang LÀM GÌ trong cảnh (chạy, khóc, cười, ngã, nghĩ, chỉ tay, ngạc nhiên...) vì hình vẽ sẽ diễn đúng theo lời kể.
- Các cảnh nối tiếp nhau liền mạch, dùng lại ĐÚNG tên nhân vật ở mọi cảnh. Chỉ dùng tên trong dàn nhân vật: Tí Tếu, Mít Ướt, Gấu Trúc Bông, Mèo Mướp, Cún Vàng, Thỏ Bông.
- nền: một trong {bgs}
- hành động: một trong {acts}
- câu thoại có thể bỏ trống, tối đa 8 chữ.
- Không viết gì ngoài định dạng trên.

Ví dụ:
# tiêu đề: Mèo Mun đòi lại cá
Mèo Mun ngửi thấy mùi cá thơm từ nhà bếp. | indoor | Mèo Mun:think
Chó Bông ăn trộm miếng cá và bỏ chạy. | indoor | Mèo Mun:surprise, Chó Bông:run | Mèo Mun: Cá của tôi!"""

_BEATS = ["Mở đầu: giới thiệu nhân vật và điều họ muốn", "Rắc rối xuất hiện cản trở nhân vật",
          "Nhân vật thử một cách giải quyết", "Tình huống trở nên hài hước hoặc căng thẳng hơn",
          "Cao trào: khoảnh khắc quyết định", "Kết bất ngờ, thú vị hoặc một bài học nhỏ"]


def llm_story(topic, n_scenes=6):
    """Viết truyện hai bước cho model nhỏ khỏi lan man: (1) cốt truyện 4 ý, (2) triển khai thành từng cảnh bám cốt truyện.
    Sau đó tự khớp hình với lời kể và kiểm tra chất lượng; chưa đạt thì báo lỗi để thử lại."""
    import ai
    syn = ai._chat([{"role": "user", "content": SYNOPSIS_PROMPT.format(topic=topic)}], temperature=0.9, max_tokens=350)
    syn = "\n".join(x.strip() for x in syn.splitlines() if x.strip())[:800]
    beats = "\n".join(f"- Cảnh {k + 1}: {_BEATS[int(k * (len(_BEATS) - 1) / max(1, n_scenes - 1) + 0.5)]}" for k in range(n_scenes))
    raw = ai._chat([{"role": "user", "content": STORY_PROMPT.format(
        topic=topic, synopsis=syn, n=n_scenes, beats=beats, bgs=", ".join(BACKGROUNDS), acts=", ".join(ACTIONS))}],
        temperature=0.7, max_tokens=1800)
    keep = [ln for ln in raw.splitlines() if ln.strip().startswith("#") or ln.count("|") >= 1]
    st = parse_script("\n".join(keep))
    st["from_llm"] = True
    st = align_story(st)
    problems = story_problems(st, n_scenes)
    if problems:
        raise RuntimeError("Truyện AI viết chưa đạt: " + "; ".join(problems))
    st["synopsis"] = syn
    m = re.search(r"(?m)^\s*5[.)]\s*(.+)$", syn)
    hook = re.sub(r"^[^:]*giật gân\s*:\s*", "", m.group(1)).strip(" \"“”") if m else ""
    st["hook_text"] = hook if 3 <= len(hook) <= 70 else ""
    return st


STICK_SYSTEM = """Bạn viết bài đăng Facebook Reels cho một Page chuyên hoạt hình hài ngắn, kết bất ngờ, viết bằng {target}.
Bài đăng phải nói ĐÚNG nội dung video được mô tả bên dưới, không bịa chi tiết khác (không thêm mùa, địa điểm, nhân vật không có trong video).
Không viết như bài review phim. Caption ngắn, 2 câu, câu đầu gây tò mò, câu cuối mời người xem bình luận."""
_OK_TAGS = {"#nhaydance", "#thachthuc", "#haihuoc", "#giaitri", "#vuive", "#hoathinh", "#meocon", "#chocon", "#gautruc", "#thocon", "#thucung", "#baihoc"}


def stick_tags(extra=()):
    """Hashtag cố định của kênh + tối đa 2 hashtag có nghĩa theo chủ đề. AI hay bịa hashtag vô nghĩa (#haimuoc, #hoatdong)
    hoặc sai chủ đề (#reviewphim, #xuhuong, #viral) nên chỉ nhận những hashtag trong danh sách cho phép."""
    base = [t.strip() for t in (C.STICK_HASHTAGS or "").split(",") if t.strip()]
    more = [t if t.startswith("#") else f"#{t}" for t in extra]
    more = [t for t in more if t.lower() in _OK_TAGS and t not in base][:2]
    return list(dict.fromkeys(base + more))[:5]


def write_post(kind, topic="", story=None):
    """Tiêu đề, câu mở đầu, caption, hashtag cho bài đăng. Caption bám đúng nội dung truyện. AI không trả lời được thì dùng mẫu."""
    import ai
    from pydantic import BaseModel, Field

    class _StickPost(BaseModel):
        title: str = Field(description="Tiêu đề ngắn dưới 70 ký tự")
        hook: str = Field(description="Câu mở đầu gây tò mò, 1 câu, dưới 15 chữ")
        caption: str = Field(description="Caption 2 câu bám đúng nội dung video, không hashtag, không link")
        hashtags: list[str] = Field(description="2 hashtag theo chủ đề video, có dấu #")

    sig = f"Theo dõi {C.STICK_SERIES} để xem tập mới mỗi ngày nhé!"
    if kind == "story" and story.get("episode"):  # một tập của bộ truyện dài tập
        n, tot = story["episode"], story["episodes"]
        nxt = "Theo dõi để xem tập tiếp theo nhé!" if n < tot else "Hẹn gặp lại ở mùa sau nhé!"
        return {"title": f"Tập {n}: {story['title']}", "hook": story["hook_text"],
                "caption": f"{story['caption']}\n\n📺 {C.STICK_SERIES} {story['season']} · Tập {n}/{tot} · {story['arc']}. {nxt}",
                "hashtags": stick_tags(story["hashtags"] + ["#hoathinh"])}
    if kind == "story" and story.get("library_id"):  # truyện viết sẵn: tiêu đề, câu mở đầu, caption đều viết tay, khỏi nhờ AI
        return {"title": story["title"], "hook": story["hook_text"], "caption": f"{story['caption']}\n\n{sig}",
                "hashtags": stick_tags(story["hashtags"])}
    if kind == "battle":  # không cần AI: caption mời bình chọn 1 hoặc 2 để kéo bình luận
        a_, b_ = gags.CAST["A"], gags.CAST["B"]
        return {"title": f"Đại chiến vũ đạo: {a_} và {b_}", "hook": "Ai nhảy đỉnh hơn?",
                "caption": f"{a_} hay {b_} nhảy đỉnh hơn? Bình luận số 1 hoặc 2 để chọn nhé! Tag người bạn nhảy giỏi nhất vào đây!\n\n{sig}",
                "hashtags": stick_tags(["#nhaydance"])}
    if kind == "dance":
        fallback = {"title": "Điệu nhảy cực cuốn", "hook": "Xem một lần là muốn nhảy theo luôn!",
                    "caption": "Bạn nhảy được bao nhiêu nhịp? Tag người bạn thân vào nhảy cùng nhé!",
                    "hashtags": stick_tags(["#nhaynguoique"])}
        ask = "Video: ba nhân vật nhảy dance theo nhạc sôi động, dài khoảng 30 giây."
    else:
        scenes = story["scenes"]
        gist = "\n".join(f"- {s['narration']}" for s in scenes)
        fallback = {"title": story["title"], "hook": story.get("hook_text") or scenes[0]["narration"],
                    "caption": story["caption"] or "Bạn nghĩ sao về câu chuyện này? Bình luận cho mình biết nhé!",
                    "hashtags": stick_tags(story["hashtags"])}
        ask = f"Video hoạt hình người que '{story['title']}'. Diễn biến:\n{gist}"
    try:
        out = ai._json_chat([
            {"role": "system", "content": STICK_SYSTEM.format(target=C.TARGET_LANG)},
            {"role": "user", "content": f"{ask}\nViết bài đăng Facebook cho video này."}],
            _StickPost, temperature=0.6, max_tokens=700)
        post = ai.fix_fields(out.model_dump(), ("title", "hook", "caption"))
        post["hashtags"] = stick_tags(post.get("hashtags", []))
        post["caption"] = f"{post['caption']}\n\n{sig}"
        return post
    except Exception:
        fallback["caption"] = f"{fallback['caption']}\n\n{sig}"
        return fallback


# ============================================================ tự chọn chủ đề (cho chế độ tự động)
THEMES = ["hài hước đời thường", "bài học cuộc sống nhẹ nhàng", "tình bạn", "chuyện học đường", "chuyện công sở",
          "động vật đáng yêu", "mẹo vặt vui", "chuyện gia đình", "phiêu lưu nhỏ", "kết thúc bất ngờ"]
BUILTIN_TOPICS = [
    "chú mèo lười nhất thế giới", "anh chàng quên mang ví khi đi ăn", "chiếc ô thần kỳ ngày mưa", "cậu bé và chú chó đi lạc",
    "ngày đầu đi làm của chàng nhân viên mới", "cô bé trồng cây và điều kỳ diệu", "hai người bạn thi nấu ăn",
    "chú robot học cách mỉm cười", "cuộc đua của rùa và thỏ phiên bản hiện đại", "chiếc xe buýt cuối cùng của đêm",
    "bạn học cùng bàn và tờ giấy bí mật", "ông già và chiếc diều bay xa", "chú chim nhỏ tập bay", "buổi sáng thứ hai uể oải",
    "cậu bé đi tìm ngôi sao rơi", "người bạn tưởng tượng của cô bé", "chuyến đi biển suýt hỏng của hai gia đình",
    "con mèo và chiếc hộp bí ẩn", "ngày sinh nhật không ai nhớ", "người hùng mặc áo mưa", "tiệm bánh nhỏ cuối phố",
    "thi chạy với chính cái bóng của mình", "chú vịt con lạc mẹ", "người lạ để quên chiếc cặp", "căn phòng có tiếng động lạ",
    "hai anh em và ván cờ cuối cùng", "cô giáo và bài kiểm tra bất ngờ", "chàng trai học nhảy lần đầu",
    "cơn mưa làm hỏng buổi dã ngoại", "chú gấu bông biết nói", "cuộc họp kéo dài mãi không hết", "chuyến tàu đêm và người bạn mới",
    "cậu bé sợ bóng tối", "cô gái và chú mèo hoang", "lần đầu xuống bếp nấu cơm", "người đưa thư nhớ mọi địa chỉ",
    "chú chó canh nhà mất ngủ", "ngày mất điện cả khu phố", "đôi giày cũ và hành trình dài", "hai chú ong và bông hoa cuối cùng",
    "gấu trúc gặp tuyết lần đầu", "chú heo con và cơn mưa bất chợt", "thỏ con và củ cà rốt biến mất"]
TOPIC_PROMPT = ("Hãy nghĩ ra MỘT chủ đề truyện ngắn vui cho hoạt hình người que (thể loại: {theme}). "
                "Chủ đề mới lạ, cụ thể, KHÔNG trùng ý với các chủ đề đã dùng: {recent}. "
                "Chỉ trả lời đúng MỘT dòng là chủ đề (dưới 12 chữ), không giải thích, không đánh số.")


def _words(t):
    return set(re.findall(r"\w+", t.lower()))


def similar(a, b):
    wa, wb = _words(a), _words(b)
    if not wa or not wb:
        return False
    return a.lower() in b.lower() or b.lower() in a.lower() or len(wa & wb) / len(wa | wb) >= 0.6


def pick_topic(history, topics_file=None, rnd=None):
    """Chọn chủ đề mới chưa dùng: ưu tiên file topics.txt (hoặc topic.txt) của bạn, rồi AI nghĩ ra, cuối cùng là danh sách có sẵn.
    Trả về (chủ đề, nguồn)."""
    rnd = rnd or random
    used = list(history)[-80:]
    files = topics_file if isinstance(topics_file, (list, tuple)) else [topics_file]
    topics_file = next((f for f in files if f and Path(f).exists()), None)
    if topics_file:
        lines = [x.strip() for x in Path(topics_file).read_text(encoding="utf-8").splitlines()
                 if x.strip() and not x.strip().startswith("#")]
        fresh = [x for x in lines if not any(similar(x, u) for u in used)]
        if fresh:
            return fresh[0], f"{Path(topics_file).name} của bạn"
        if lines:
            return rnd.choice(lines), f"{Path(topics_file).name} (đã dùng hết, quay lại từ đầu)"
    try:
        import ai
        for _ in range(3):
            theme = rnd.choice(THEMES)
            out = ai._chat([{"role": "user", "content": TOPIC_PROMPT.format(
                theme=theme, recent="; ".join(used[-15:]) or "(chưa có)")}], temperature=1.0, max_tokens=60)
            lines = [x for x in out.splitlines() if x.strip()]
            if not lines:
                continue
            t = re.sub(r"^\s*(?:[-*•]|\d+[.)])\s*", "", lines[0]).strip(" \"“”`")
            if 3 <= len(t) <= 100 and not any(similar(t, u) for u in used):
                return t, f"AI nghĩ ra (thể loại {theme})"
    except Exception:
        pass
    fresh = [x for x in BUILTIN_TOPICS if not any(similar(x, u) for u in used)] or BUILTIN_TOPICS
    return rnd.choice(fresh), "danh sách chủ đề có sẵn"


# ============================================================ truyện viết sẵn (thư viện gags.py)
def library_story(history, rnd=None):
    """Lấy một truyện hài viết sẵn chưa đăng gần đây, đã gắn dàn nhân vật cố định, câu giật gân và caption."""
    g = gags.pick_gag(history, rnd)
    st = parse_script(gags.script_text(g))
    st["hook_text"] = g["hook"]
    st["caption"] = g["caption"]
    st["hashtags"] = list(g["tags"])
    st["library_id"] = g["id"]
    return align_story(st)


# ============================================================ bộ truyện dài tập (series.py)
def series_story(n):
    """Tập thứ n của bộ truyện, đã gắn nhân vật cố định, câu giật gân, caption và số tập."""
    import series
    ep = series.EPISODES[n - 1]
    st = parse_script(gags.script_text(ep))
    st.update({"hook_text": ep["hook"], "caption": ep["caption"], "hashtags": list(ep["tags"]), "library_id": ep["id"],
               "episode": n, "episodes": len(series.EPISODES), "arc": series.arc_of(n), "season": series.SEASON})
    return align_story(st)
