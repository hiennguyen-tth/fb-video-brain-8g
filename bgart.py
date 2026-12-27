"""Nền (bối cảnh) hoạt hình vẽ hoàn toàn bằng code, nhiều lớp: trời, mây, núi/đồi xa, nhà/cây tầng giữa, mặt đất có chi tiết.

- Nền tĩnh được vẽ MỘT lần ở độ phân giải gấp đôi rồi thu nhỏ (cho nét mịn, không răng cưa) và cache lại: dựng video không tốn thêm.
- Chuyển động nhẹ (mây trôi, mưa, tuyết, sóng, sao nhấp nháy, đom đóm...) nằm trong animate(): mỗi khung chỉ dán vài hình nhỏ đã vẽ sẵn.
- Bố cục: nhân vật đứng quanh y = ground (1200), tên nhân vật dưới chân (~1230-1300), phụ đề y ~1450-1800: vùng đó để phẳng, ít chi tiết.
  Hai mép trái/phải 110px chỉ để đồ trang trí không quan trọng. Đồ lớn đặt phía sau (cao hơn) đường chân nhân vật.
"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw

W, H = 1080, 1920
K = 2   # độ phân giải vẽ gấp đôi rồi thu nhỏ


# ============================================================ tiện ích màu
def mix(a, b, k):
    return tuple(int(a[i] * (1 - k) + b[i] * k) for i in range(3))


def dark(c, k=0.2):    # tối đi, ngả tím nhẹ cho bóng đổ dễ nhìn
    return mix(c, (34, 28, 70), k)


def light(c, k=0.3):
    return mix(c, (255, 255, 255), k)


def grayer(c, k=0.5, to=(128, 134, 148)):
    return mix(c, to, k)


class Cv:
    """Bút vẽ theo toạ độ 1080x1920 nhưng vẽ lên ảnh gấp K lần."""

    def __init__(self, w=W, h=H, mode="RGB", fill=(0, 0, 0)):
        self.img = Image.new(mode, (w * K, h * K), fill)
        self.d = ImageDraw.Draw(self.img)

    @staticmethod
    def _c(xy):
        out = []
        for v in xy:
            if isinstance(v, (tuple, list)):
                out.extend((v[0] * K, v[1] * K))
            else:
                out.append(v * K)
        return out

    def ell(self, xy, fill=None, ol=None, w=0):
        xy = [min(xy[0], xy[2]), min(xy[1], xy[3]), max(xy[0], xy[2]), max(xy[1], xy[3])]
        self.d.ellipse(self._c(xy), fill=fill, outline=ol, width=int(w * K))

    def rect(self, xy, fill=None, ol=None, w=0, r=0):
        xy = [min(xy[0], xy[2]), min(xy[1], xy[3]), max(xy[0], xy[2]), max(xy[1], xy[3])]
        if r:
            self.d.rounded_rectangle(self._c(xy), radius=r * K, fill=fill, outline=ol, width=int(w * K))
        else:
            self.d.rectangle(self._c(xy), fill=fill, outline=ol, width=int(w * K))

    def poly(self, pts, fill=None, ol=None, w=2):
        self.d.polygon(self._c(pts), fill=fill)
        if ol:
            p = list(pts) + [pts[0]]
            self.d.line(self._c(p), fill=ol, width=int(w * K), joint="curve")

    def line(self, pts, fill, w=2):
        self.d.line(self._c(pts), fill=fill, width=max(1, int(w * K)), joint="curve")

    def arc(self, xy, a0, a1, fill, w=2):
        self.d.arc(self._c(xy), a0, a1, fill=fill, width=int(w * K))

    def pie(self, xy, a0, a1, fill=None, ol=None, w=0):
        self.d.pieslice(self._c(xy), a0, a1, fill=fill, outline=ol, width=int(w * K))

    def done(self):
        return self.img.resize((W, H), Image.LANCZOS)

    def done_sized(self, w, h):
        return self.img.resize((w, h), Image.LANCZOS)


def vgrad(cv, y0, y1, c0, c1, x0=0, x1=W):
    """Dải màu chuyển dọc từ y0 đến y1."""
    h = max(1, int((y1 - y0) * K))
    t = np.linspace(0, 1, h)[:, None, None]
    arr = np.array(c0, float)[None, None, :] * (1 - t) + np.array(c1, float)[None, None, :] * t
    arr = np.repeat(arr, int((x1 - x0) * K), axis=1).astype("uint8")
    cv.img.paste(Image.fromarray(arr, "RGB"), (int(x0 * K), int(y0 * K)))


def glow(cv, cx, cy, r, col, a=0.6, power=2.0):
    """Quầng sáng mềm (tròn, mờ dần ra rìa)."""
    n = int(r * K)
    if n < 2:
        return
    yy, xx = np.mgrid[-n:n, -n:n]
    dd = np.clip(1 - np.sqrt(xx * xx + yy * yy) / n, 0, 1) ** power * a
    mask = Image.fromarray((dd * 255).astype("uint8"), "L")
    cv.img.paste(Image.new("RGB", (2 * n, 2 * n), col), (int(cx * K) - n, int(cy * K) - n), mask)


def ellipse_glow(cv, cx, cy, rx, ry, col, a=0.5, power=1.5):
    nx, ny = int(rx * K), int(ry * K)
    yy, xx = np.mgrid[-ny:ny, -nx:nx]
    dd = np.clip(1 - np.sqrt((xx / nx) ** 2 + (yy / ny) ** 2), 0, 1) ** power * a
    mask = Image.fromarray((dd * 255).astype("uint8"), "L")
    cv.img.paste(Image.new("RGB", (2 * nx, 2 * ny), col), (int(cx * K) - nx, int(cy * K) - ny), mask)


def hills(cv, base, amp, col, seed, bottom=H, step=8, freq=1.0):
    rnd = random.Random(seed)
    ph = [rnd.uniform(0, 6.28) for _ in range(3)]
    pts = [(-10, bottom)]
    for x in range(-10, W + 20, step):
        y = base - amp * (0.55 * math.sin(x / 330 * freq + ph[0]) + 0.3 * math.sin(x / 140 * freq + ph[1]) + 0.15 * math.sin(x / 61 + ph[2]))
        pts.append((x, y))
    pts.append((W + 10, bottom))
    cv.poly(pts, fill=col)


# ============================================================ cây, bụi, hoa
def crown(cv, cx, cy, r, col, rnd, outline=True):
    """Tán cây tròn kiểu hoạt hình: lớp tối, lớp giữa, mảng sáng, vài chấm lá."""
    offs = [(0, 0, 1.0), (-0.62, 0.22, 0.68), (0.62, 0.22, 0.7), (-0.3, -0.42, 0.62), (0.34, -0.38, 0.6)]
    ol = dark(col, 0.55)
    for dx, dy, k in offs:
        cv.ell([cx + dx * r - r * k, cy + dy * r - r * k, cx + dx * r + r * k, cy + dy * r + r * k], fill=dark(col, 0.28), ol=ol if outline else None, w=3)
    for dx, dy, k in offs:
        cv.ell([cx + dx * r - r * k * 0.92 - r * 0.05, cy + dy * r - r * k * 0.92 - r * 0.07, cx + dx * r + r * k * 0.92 - r * 0.05, cy + dy * r + r * k * 0.92 - r * 0.07], fill=col)
    # mảng sáng mềm phía trên-trái (một mảng lớn + một mảng nhỏ) cho tán cây có khối
    cv.ell([cx - r * 0.78, cy - r * 0.86, cx + r * 0.12, cy - r * 0.18], fill=light(col, 0.2))
    cv.ell([cx - r * 0.1, cy - r * 0.95, cx + r * 0.45, cy - r * 0.55], fill=light(col, 0.14))
    for _ in range(5):
        a = rnd.uniform(0, 6.28)
        rr = rnd.uniform(0.2, 0.85) * r
        px, py = cx + math.cos(a) * rr, cy + math.sin(a) * rr * 0.8
        cv.ell([px - 5, py - 3, px + 5, py + 3], fill=dark(col, 0.25))


def trunk(cv, x, base, h, wd, col=(142, 98, 62)):
    cv.poly([(x - wd / 2, base), (x - wd / 2 + 3, base - h), (x + wd / 2 - 3, base - h), (x + wd / 2, base)], fill=col, ol=dark(col, 0.5), w=3)
    cv.poly([(x + wd * 0.1, base), (x + wd * 0.1, base - h), (x + wd / 2 - 3, base - h), (x + wd / 2, base)], fill=dark(col, 0.2))


def tree_round(cv, x, base, h, col, rnd):
    wd = max(16, h * 0.09)
    trunk(cv, x, base, h * 0.5, wd)
    crown(cv, x, base - h * 0.68, h * 0.34, col, rnd)


def tree_tall(cv, x, base, h, col, rnd):
    trunk(cv, x, base, h * 0.35, max(14, h * 0.07))
    ol = dark(col, 0.55)
    cv.ell([x - h * 0.2, base - h, x + h * 0.2, base - h * 0.2], fill=dark(col, 0.25), ol=ol, w=3)
    cv.ell([x - h * 0.17, base - h * 0.97, x + h * 0.15, base - h * 0.28], fill=col)
    cv.ell([x - h * 0.13, base - h * 0.9, x - h * 0.02, base - h * 0.55], fill=light(col, 0.22))


def pine(cv, x, base, h, col, snow=False, wd=None):
    wd = wd or h * 0.42
    cv.rect([x - wd * 0.07, base - h * 0.18, x + wd * 0.07, base], fill=(120, 84, 58), ol=(70, 48, 40), w=3)
    tiers = 4
    for i in range(tiers):
        top = base - h * (0.2 + 0.8 * (i + 1) / tiers) - (h * 0.04 if i == tiers - 1 else 0)
        bot = base - h * (0.12 + 0.7 * i / tiers)
        half = wd * (1.0 - i * 0.2) / 2
        pts = [(x, top), (x + half, bot), (x - half, bot)]
        cv.poly(pts, fill=col, ol=dark(col, 0.5), w=3)
        cv.poly([(x, top), (x + half, bot), (x + half * 0.2, bot)], fill=dark(col, 0.2))
        if snow:
            sp = [(x, top), (x + half * 0.62, top + (bot - top) * 0.62), (x + half * 0.3, top + (bot - top) * 0.55), (x + half * 0.0, top + (bot - top) * 0.72),
                  (x - half * 0.3, top + (bot - top) * 0.55), (x - half * 0.62, top + (bot - top) * 0.62)]
            cv.poly(sp, fill=(247, 251, 255))


def bush(cv, x, base, r, col, rnd, flowers=None):
    for dx, dy, k in ((-0.9, 0.2, 0.7), (0.9, 0.2, 0.75), (0, 0, 1.0), (-0.45, -0.35, 0.65), (0.5, -0.3, 0.6)):
        cv.ell([x + dx * r - r * k, base - r * k * 1.6 + dy * r * 0.5, x + dx * r + r * k, base + dy * r * 0.3 + r * 0.1], fill=dark(col, 0.25), ol=dark(col, 0.55), w=3)
    for dx, dy, k in ((-0.9, 0.2, 0.7), (0.9, 0.2, 0.75), (0, 0, 1.0), (-0.45, -0.35, 0.65), (0.5, -0.3, 0.6)):
        cv.ell([x + dx * r - r * k * 0.85 - 3, base - r * k * 1.5 + dy * r * 0.5 - 4, x + dx * r + r * k * 0.85 - 3, base + dy * r * 0.3 - 6], fill=col)
    if flowers:
        for _ in range(int(r * 0.9)):
            a = rnd.uniform(0, 6.28)
            rr = rnd.uniform(0.15, 1.1) * r
            px, py = x + math.cos(a) * rr * 1.2, base - r * 0.7 + math.sin(a) * rr * 0.55
            c = rnd.choice(flowers)
            cv.ell([px - 6, py - 6, px + 6, py + 6], fill=c, ol=dark(c, 0.4), w=1.5)
            cv.ell([px - 2, py - 2, px + 2, py + 2], fill=(255, 240, 150))


def potted_plant(cv, x, base, s, leaf=(70, 160, 85), pot=(214, 120, 84)):
    """Chậu cây lá to (s = chiều cao tổng ~ 100*s)."""
    ol = dark(pot, 0.5)
    for ang, ln in ((-62, 0.85), (-30, 1.0), (0, 1.05), (30, 0.95), (62, 0.8), (-45, 0.6), (45, 0.62)):
        a = math.radians(ang - 90 + 90)
        tx, ty = x + math.sin(math.radians(ang)) * 70 * s * ln, base - 40 * s - math.cos(math.radians(ang)) * 78 * s * ln
        mx, my = (x + tx) / 2 + math.cos(math.radians(ang)) * 10 * s, (base - 40 * s + ty) / 2
        px, py = -(ty - (base - 40 * s)), (tx - x)
        nn = math.hypot(px, py) or 1
        wv = 20 * s
        cv.poly([(x, base - 38 * s), (mx + px / nn * wv, my + py / nn * wv), (tx, ty), (mx - px / nn * wv, my - py / nn * wv)], fill=mix(leaf, (40, 110, 70), (ang % 3) * 0.12), ol=dark(leaf, 0.5), w=2.5)
        cv.line([(x, base - 38 * s), (tx, ty)], dark(leaf, 0.3), 2)
    cv.poly([(x - 40 * s, base - 46 * s), (x + 40 * s, base - 46 * s), (x + 30 * s, base), (x - 30 * s, base)], fill=pot, ol=ol, w=3)
    cv.rect([x - 46 * s, base - 56 * s, x + 46 * s, base - 40 * s], fill=light(pot, 0.12), ol=ol, w=3, r=int(5 * s))


# ============================================================ mây (sprite vẽ sẵn, dán mỗi khung)
_sprites = {}


def cloud_sprite(w, col=(255, 255, 255), shade=(214, 230, 248), flat=False):
    key = ("cloud", w, col, shade)
    if key in _sprites:
        return _sprites[key]
    h = int(w * 0.5)
    cv = Cv(w + 20, h + 20, "RGBA", (0, 0, 0, 0))
    r = w * 0.17
    base = h + 4
    parts = [(0.22, 0.0, 0.9), (0.42, -0.35, 1.25), (0.64, -0.12, 1.05), (0.82, 0.05, 0.75), (0.1, 0.1, 0.6)]
    for fx, fy, k in parts:
        cx, cy = 10 + w * fx, base - r * 0.9 + fy * r * 1.0
        cv.ell([cx - r * k, cy - r * k, cx + r * k, cy + r * k], fill=shade)
    cv.rect([10 + w * 0.1 - r * 0.6, base - r * 1.0, 10 + w * 0.82 + r * 0.7, base + 2], fill=shade, r=int(r * 0.5))
    for fx, fy, k in parts:
        cx, cy = 10 + w * fx, base - r * 0.9 + fy * r * 1.0 - r * 0.1
        cv.ell([cx - r * k * 0.93, cy - r * k * 0.93, cx + r * k * 0.93, cy + r * k * 0.93], fill=col)
    cv.rect([10 + w * 0.1 - r * 0.55, base - r * 1.25, 10 + w * 0.82 + r * 0.65, base - r * 0.2], fill=col, r=int(r * 0.45))
    im = cv.done_sized(w + 20, h + 20)
    _sprites[key] = im
    return im


def paste_sprite(dr, sprite, x, y):
    """Dán hình RGBA đã vẽ sẵn lên khung đang vẽ (nhanh hơn vẽ lại bằng dr)."""
    im = getattr(dr, "_image", None)
    if im is None:
        return
    im.paste(sprite, (int(x), int(y)), sprite)


def soft_dot(r, col):
    key = ("dot", r, col)
    if key not in _sprites:
        n = int(r * 4)
        cv = Cv(n, n, "RGBA", (0, 0, 0, 0))
        cv.ell([n / 2 - r, n / 2 - r, n / 2 + r, n / 2 + r], fill=col + (255,))
        _sprites[key] = cv.done_sized(n, n)
    return _sprites[key]


def drifting_clouds(dr, t, specs, col=(255, 255, 255), shade=(214, 230, 248)):
    for cx, cy, w, sp in specs:
        x = (cx + t * sp) % (W + 500) - 350
        paste_sprite(dr, cloud_sprite(w, col, shade), x, cy)


# ============================================================ nhà phố
STREET_COLS = [(255, 216, 130), (248, 157, 150), (151, 214, 190), (150, 196, 240), (255, 183, 120), (203, 175, 232), (240, 233, 160), (244, 170, 198)]
AWN = [((230, 80, 80), (255, 255, 255)), ((60, 150, 220), (255, 255, 255)), ((70, 175, 110), (255, 255, 255)), ((250, 170, 50), (255, 250, 230))]


def window_pane(cv, x0, y0, x1, y1, mode, rnd, frame=(250, 248, 240), shutters=None):
    """Ô cửa sổ: khung, kính (có vệt sáng), thanh chia, bệ cửa. mode: day/night/rain (rain/night: có ô sáng đèn)."""
    lit = mode in ("night", "rain") and rnd.random() < 0.6
    if lit:
        glass = (255, 218, 128) if rnd.random() < 0.7 else (255, 184, 120)
    elif mode == "night":
        glass = (46, 58, 108)
    elif mode == "rain":
        glass = (126, 146, 170)
    else:
        glass = (170, 216, 242)
    if shutters:
        sw = (x1 - x0) * 0.42
        cv.rect([x0 - sw, y0, x0 - 2, y1], fill=shutters, ol=dark(shutters, 0.5), w=2.5)
        cv.rect([x1 + 2, y0, x1 + sw, y1], fill=shutters, ol=dark(shutters, 0.5), w=2.5)
        for k in range(1, 4):
            yy = y0 + (y1 - y0) * k / 4
            cv.line([(x0 - sw + 4, yy), (x0 - 4, yy)], dark(shutters, 0.3), 2)
            cv.line([(x1 + 4, yy), (x1 + sw - 4, yy)], dark(shutters, 0.3), 2)
    cv.rect([x0 - 5, y0 - 5, x1 + 5, y1 + 5], fill=frame if mode == "day" else mix(frame, (60, 66, 100), 0.5 if mode == "night" else 0.3), ol=dark(glass, 0.55), w=2.5, r=4)
    cv.rect([x0, y0, x1, y1], fill=glass)
    if not lit:
        cv.poly([(x0 + 4, y1 - 2), (x0 + (x1 - x0) * 0.45, y0 + 2), (x0 + (x1 - x0) * 0.62, y0 + 2), (x0 + 16, y1 - 2)], fill=light(glass, 0.3))
    else:
        cv.rect([x0 + 5, y0 + 5, x1 - 5, y0 + (y1 - y0) * 0.42], fill=light(glass, 0.35))
    mid = (x0 + x1) / 2
    cv.line([(mid, y0), (mid, y1)], dark(frame, 0.25) if mode == "day" else dark(glass, 0.5), 3)
    cv.rect([x0 - 10, y1 + 4, x1 + 10, y1 + 12], fill=light(frame, 0.0) if mode == "day" else mix(frame, (50, 55, 90), 0.5), ol=dark(glass, 0.55), w=2)


def awning(cv, x0, x1, y, cols, drop=36):
    n = max(4, int((x1 - x0) / 26))
    wd = (x1 - x0) / n
    cv.poly([(x0 - 8, y - 6), (x1 + 8, y - 6), (x1 + 14, y + drop - 8), (x0 - 14, y + drop - 8)], fill=cols[1])
    for i in range(0, n, 2):
        cv.poly([(x0 - 8 + (x1 - x0 + 16) * i / n, y - 6), (x0 - 8 + (x1 - x0 + 16) * (i + 1) / n, y - 6),
                 (x0 - 14 + (x1 - x0 + 28) * (i + 1) / n, y + drop - 8), (x0 - 14 + (x1 - x0 + 28) * i / n, y + drop - 8)], fill=cols[0])
    for i in range(n):
        cx = x0 - 14 + (x1 - x0 + 28) * (i + 0.5) / n
        cv.pie([cx - wd * 0.55, y + drop - 20, cx + wd * 0.55, y + drop + 6], 0, 180, fill=cols[i % 2 == 0 and 0 or 1])
    cv.line([(x0 - 14, y + drop - 8), (x1 + 14, y + drop - 8)], dark(cols[0], 0.5), 2)
    cv.line([(x0 - 8, y - 6), (x1 + 8, y - 6)], dark(cols[0], 0.5), 3)


def townhouse(cv, x, w, top, base, col, mode, rnd, roof="flat"):
    night = mode == "night"
    body = col
    dk = dark(col, 0.14 if mode == "day" else 0.1)
    ol = dark(col, 0.5)
    # thân nhà + mảng tối bên phải + viền
    cv.rect([x, top, x + w, base], fill=body, ol=ol, w=3)
    cv.rect([x + w - 16, top + 3, x + w - 2, base - 2], fill=dk)
    # mái
    if roof == "gable":
        pk = top - w * 0.32
        cv.poly([(x - 10, top + 2), (x + w / 2, pk), (x + w + 10, top + 2)], fill=mix((196, 90, 70), col, 0.1) if mode == "day" else mix((120, 64, 70), col, 0.2), ol=dark((196, 90, 70), 0.5), w=3)
        cv.poly([(x + w / 2, pk), (x + w + 10, top + 2), (x + w / 2 + 14, top + 2)], fill=dark((196, 90, 70), 0.22))
    else:
        cv.rect([x - 8, top - 22, x + w + 8, top + 6], fill=light(col, 0.4) if mode == "day" else mix(col, (255, 255, 255), 0.12), ol=ol, w=3, r=3)
        if rnd.random() < 0.4:   # bể nước trên mái
            tx = x + w * rnd.uniform(0.25, 0.6)
            cv.rect([tx, top - 62, tx + 44, top - 22], fill=mix((190, 196, 210), col, 0.2), ol=dark((190, 196, 210), 0.5), w=3, r=8)
            cv.rect([tx - 4, top - 70, tx + 48, top - 58], fill=(160, 168, 186), ol=dark((160, 168, 186), 0.5), w=2, r=5)
    # các tầng cửa sổ
    gf = 190    # chiều cao tầng trệt
    floor_top = top + 36
    floors = max(1, int((base - gf - floor_top) // 150))
    fh = (base - gf - floor_top) / floors
    cols_n = 1 if w < 190 else 2
    shut = rnd.choice([None, (86, 150, 120), (230, 120, 90), (80, 130, 190)]) if rnd.random() < 0.45 else None
    for f in range(floors):
        yy = floor_top + f * fh + 18
        ph = min(fh - 54, 92)
        for c in range(cols_n):
            cx = x + w * (c + 0.5) / cols_n
            ww = min(54, w / cols_n * 0.5)
            window_pane(cv, cx - ww / 2, yy, cx + ww / 2, yy + ph, mode, rnd, shutters=shut if cols_n == 1 or c == 0 else None)
        if f == 1 and rnd.random() < 0.6:   # ban công có chậu cây
            by = yy + ph + 18
            cv.rect([x + 10, by - 10, x + w - 10, by + 2], fill=dark(col, 0.25), ol=ol, w=2)
            for px in range(int(x + 16), int(x + w - 10), 16):
                cv.line([(px, by - 10), (px, by + 26)], dark(col, 0.4), 2)
            cv.rect([x + 8, by + 24, x + w - 8, by + 32], fill=dark(col, 0.3), ol=ol, w=2)
            for px in (x + w * 0.25, x + w * 0.62):
                cv.ell([px - 17, by - 26, px + 17, by - 4], fill=(72, 160, 90) if mode == "day" else (44, 96, 84), ol=dark((72, 160, 90), 0.5), w=2)
    # tầng trệt: cửa tiệm
    gy = base - gf
    cv.rect([x + 4, gy, x + w - 4, base - 2], fill=mix(col, (255, 255, 255), 0.1 if mode == "day" else 0.0))
    kind = rnd.choice(["door", "shop", "shop"])
    sign_col = rnd.choice([(235, 84, 84), (60, 150, 215), (70, 170, 110), (250, 175, 50), (150, 95, 190)])
    if mode == "night":
        sign_col = mix(sign_col, (255, 230, 150), 0.2)
    cv.rect([x + 14, gy + 8, x + w - 14, gy + 44], fill=sign_col, ol=dark(sign_col, 0.55), w=3, r=6)
    ic = rnd.randrange(3)
    cx, cy = x + w / 2, gy + 26
    if ic == 0:
        cv.ell([cx - 10, cy - 10, cx + 10, cy + 10], fill=(255, 255, 255))
    elif ic == 1:
        cv.poly([(cx, cy - 11), (cx + 12, cy + 9), (cx - 12, cy + 9)], fill=(255, 255, 255))
    else:
        cv.rect([cx - 11, cy - 8, cx + 11, cy + 8], fill=(255, 255, 255), r=3)
    for sx in (-1, 1):
        cv.line([(x + w / 2 + sx * (w / 2 - 30), gy + 44), (x + w / 2 + sx * (w / 2 - 30), gy + 56)], dark(sign_col, 0.5), 2)
    awn = rnd.choice(AWN)
    if mode == "night":
        awn = (mix(awn[0], (60, 60, 100), 0.35), mix(awn[1], (100, 100, 150), 0.35))
    elif mode == "rain":
        awn = (grayer(awn[0], 0.35), grayer(awn[1], 0.25))
    awning(cv, x + 12, x + w - 12, gy + 56, awn, drop=30)
    if kind == "door":
        dw = 56
        cv.rect([x + w / 2 - dw / 2, gy + 94, x + w / 2 + dw / 2, base - 4], fill=(152, 100, 62) if mode == "day" else (96, 70, 70), ol=(60, 40, 34), w=3, r=3)
        cv.rect([x + w / 2 - dw / 2 + 8, gy + 102, x + w / 2 + dw / 2 - 8, gy + 128], fill=(255, 220, 130) if mode != "day" else (180, 220, 240), ol=(60, 40, 34), w=2)
        cv.ell([x + w / 2 + dw / 2 - 14, base - 50, x + w / 2 + dw / 2 - 6, base - 42], fill=(250, 210, 70))
    else:
        cv.rect([x + 16, gy + 96, x + w - 16, base - 14], fill=(255, 214, 120) if mode == "night" else ((196, 224, 240) if mode == "day" else (214, 190, 130)), ol=dark(col, 0.55), w=3, r=3)
        cv.poly([(x + 22, base - 20), (x + 22 + 28, gy + 100), (x + 22 + 48, gy + 100), (x + 22 + 20, base - 20)], fill=light((196, 224, 240) if mode == "day" else (255, 230, 160), 0.4))
        for i in range(3):
            sx = x + 30 + i * (w - 60) / 3
            cv.rect([sx, base - 66, sx + (w - 60) / 3 - 12, base - 20], fill=rnd.choice([(235, 120, 100), (130, 190, 120), (250, 200, 90)]), ol=dark(col, 0.5), w=2, r=5)
        cv.rect([x + 16, base - 22, x + w - 16, base - 12], fill=dark(col, 0.2))


def house_row(cv, base, seed, mode="day", top_min=520, top_max=760, x_start=-40, pal=None, vary=1.0):
    rnd = random.Random(seed)
    pal = pal or STREET_COLS
    x = x_start
    i = 0
    while x < W + 20:
        w = rnd.randint(168, 232)
        top = base - rnd.randint(int(base - top_max), int(base - top_min)) * vary if vary != 1.0 else rnd.randint(top_min, top_max)
        col = rnd.choice(pal)
        if mode == "night":
            col = mix(col, (60, 66, 128), 0.68)
        elif mode == "rain":
            col = grayer(col, 0.45, (132, 140, 156))
            col = mix(col, (60, 68, 90), 0.18)
        townhouse(cv, x, w, top, base, col, mode, rnd, roof="gable" if rnd.random() < 0.25 else "flat")
        x += w + rnd.randint(0, 6)
        i += 1


def power_lines(cv, y_pole, col, seed, birds=True):
    rnd = random.Random(seed)
    for ys, sag in ((0, 26), (18, 22), (36, 30)):
        pts = []
        for i in range(0, 41):
            x = -10 + (W + 20) * i / 40
            pts.append((x, y_pole + ys + math.sin(i / 40 * math.pi) * sag))
        cv.line(pts, col, 2.5)
    if birds:
        for bx in (rnd.randint(150, 300), rnd.randint(500, 700), rnd.randint(820, 940)):
            u = (bx + 10) / (W + 20)
            by = y_pole + math.sin(u * math.pi) * 26 - 2
            cv.ell([bx - 11, by - 20, bx + 11, by - 2], fill=col)
            cv.ell([bx + 6, by - 26, bx + 18, by - 14], fill=col)
            cv.poly([(bx - 10, by - 12), (bx - 26, by - 8), (bx - 10, by - 6)], fill=col)
            cv.line([(bx, by - 2), (bx, by + 4)], col, 2)


def lamp_post(cv, x, base, h, col=(70, 78, 96), lit=False, head=(255, 236, 160)):
    ol = dark(col, 0.5)
    cv.rect([x - 15, base - 18, x + 15, base], fill=col, ol=ol, w=3, r=4)
    cv.rect([x - 7, base - h, x + 7, base - 14], fill=col, ol=ol, w=3)
    cv.line([(x, base - h + 6), (x + 38, base - h - 6)], col, 8)
    cv.ell([x + 22, base - h - 18, x + 66, base - h + 14], fill=head if lit else (225, 228, 235), ol=ol, w=3)
    cv.ell([x + 30, base - h - 14, x + 50, base - h], fill=light(head, 0.6) if lit else (250, 252, 255))
    return x + 44, base - h - 2


# ============================================================ PARK (công viên)
def park(g):
    cv = Cv()
    rnd = random.Random(11)
    hz = g - 90
    vgrad(cv, 0, hz, (96, 176, 240), (206, 238, 250))
    glow(cv, 850, 250, 230, (255, 244, 190), 0.55, 2.2)
    cv.ell([850 - 62, 250 - 62, 850 + 62, 250 + 62], fill=(255, 226, 96), ol=(255, 205, 70), w=4)
    cv.ell([850 - 46, 250 - 50, 850 + 40, 250 + 36], fill=(255, 240, 150))
    hills(cv, hz - 290, 120, (176, 220, 214), 1)
    hills(cv, hz - 200, 100, (150, 208, 168), 2)
    hills(cv, hz - 120, 60, (126, 198, 132), 3)
    # hàng cây tầng giữa (nhiều kiểu)
    kinds = [("round", (82, 178, 96)), ("tall", (58, 150, 96)), ("pine", (46, 140, 102)), ("round", (110, 196, 90)), ("cherry", (250, 170, 196)),
             ("round", (70, 168, 104)), ("tall", (76, 160, 90)), ("round", (240, 176, 82)), ("pine", (52, 146, 98)), ("round", (92, 186, 100))]
    xs = [30, 150, 262, 372, 470, 590, 700, 800, 905, 1010]
    for (kd, col), x in zip(kinds, xs):
        hh = rnd.randint(250, 400)
        b = hz + 8 + rnd.randint(-6, 8)
        if kd == "round":
            tree_round(cv, x, b, hh, col, rnd)
        elif kd == "tall":
            tree_tall(cv, x, b, hh * 1.05, col, rnd)
        elif kd == "pine":
            pine(cv, x, b, hh * 1.0, col)
        else:
            tree_round(cv, x, b, hh * 0.9, col, rnd)
    # mặt cỏ: dải sọc cắt cỏ theo phối cảnh
    vgrad(cv, hz + 14, H, (126, 205, 104), (92, 168, 90))
    ys = [hz + 14]
    for k in range(1, 20):
        ys.append(hz + 14 + (H - hz - 14) * (k / 19) ** 1.7)
    for a, b in zip(ys[0::2], ys[1::2]):
        cv.rect([0, a, W, b], fill=(118, 198, 100) if a < 1500 else (102, 182, 94))
    # hàng rào gỗ
    fy = hz + 36
    cv.rect([-10, fy - 52, W + 10, fy - 42], fill=(250, 244, 230), ol=(150, 130, 110), w=3)
    cv.rect([-10, fy - 22, W + 10, fy - 12], fill=(250, 244, 230), ol=(150, 130, 110), w=3)
    for x in range(-6, W + 20, 46):
        cv.poly([(x, fy + 6), (x, fy - 60), (x + 15, fy - 74), (x + 30, fy - 60), (x + 30, fy + 6)], fill=(252, 247, 236), ol=(150, 130, 110), w=3)
        cv.rect([x + 22, fy - 58, x + 30, fy + 4], fill=(232, 222, 204))
    cv.rect([-10, fy + 6, W + 10, fy + 14], fill=(96, 164, 92))   # chân rào chạm cỏ
    # lối đi
    cx0, cx1 = 640, 470
    pts_l, pts_r = [], []
    for i in range(0, 25):
        t = i / 24
        y = fy + 10 + (H - fy - 10) * t
        cx = cx0 + (cx1 - cx0) * t ** 0.8
        hw = 54 + 430 * t ** 1.0
        pts_l.append((cx - hw, y))
        pts_r.append((cx + hw, y))
    cv.poly(pts_l + pts_r[::-1], fill=(236, 214, 166))
    cv.line(pts_l, (202, 178, 128), 4)
    cv.line(pts_r, (202, 178, 128), 4)
    # vài viên đá nhỏ trên lối đi (nhạt)
    for _ in range(26):
        t = rnd.uniform(0.02, 0.5)
        y = fy + 10 + (H - fy - 10) * t
        cx = cx0 + (cx1 - cx0) * t ** 0.8
        hw = (54 + 760 * t ** 1.05) * 0.9
        x = cx + rnd.uniform(-hw, hw)
        r = 4 + 12 * t
        cv.ell([x - r, y - r * 0.5, x + r, y + r * 0.5], fill=(222, 198, 148))
    # bụi hoa
    bush(cv, 118, fy + 36, 62, (66, 160, 88), rnd, [(255, 110, 130), (255, 214, 80), (255, 255, 255), (190, 120, 235)])
    bush(cv, 976, fy + 40, 66, (62, 154, 90), rnd, [(255, 120, 140), (255, 190, 80), (255, 255, 255), (130, 170, 250)])
    bush(cv, 330, fy + 20, 40, (80, 172, 96), rnd, [(255, 214, 80), (255, 255, 255)])
    # cầu trượt (trái, sau cây) và ghế đá (phải)
    slide(cv, 30, fy + 8)
    bench(cv, 905, fy + 76)
    # vài chùm hoa nhỏ rải trên cỏ (ngoài lối đi, tránh vùng phụ đề)
    for _ in range(16):
        x, y = rnd.choice([rnd.uniform(0, 250), rnd.uniform(850, 1080)]), rnd.uniform(fy + 90, 1380)
        c = rnd.choice([(255, 255, 255), (255, 220, 90), (255, 140, 170)])
        cv.ell([x - 6, y - 4, x + 6, y + 4], fill=c)
        cv.ell([x - 2, y - 2, x + 2, y + 1], fill=(250, 190, 60))
    return cv.done()


def slide(cv, x, base):
    """Cầu trượt: thang bên trái, sàn, máng trượt nghiêng bên phải."""
    ol = (60, 56, 80)
    cv.line([(x + 12, base), (x + 18, base - 190)], (200, 70, 70), 10)
    cv.line([(x + 78, base), (x + 84, base - 190)], (200, 70, 70), 10)
    for k in range(5):
        yy = base - 24 - k * 36
        cv.line([(x + 14, yy), (x + 80, yy)], (250, 250, 250), 7)
    cv.rect([x + 6, base - 206, x + 102, base - 186], fill=(250, 200, 60), ol=ol, w=3, r=4)
    cv.poly([(x + 98, base - 206), (x + 112, base - 190), (x + 250, base - 8), (x + 218, base - 4)], fill=(70, 170, 235), ol=ol, w=3)
    cv.line([(x + 106, base - 212), (x + 232, base - 20)], (50, 130, 200), 5)
    cv.line([(x + 6, base - 260), (x + 6, base - 206)], (200, 70, 70), 8)
    cv.line([(x + 100, base - 260), (x + 100, base - 206)], (200, 70, 70), 8)
    cv.poly([(x - 10, base - 258), (x + 55, base - 300), (x + 116, base - 258)], fill=(250, 112, 98), ol=ol, w=3)


def bench(cv, x, base):
    wood, wd = (186, 128, 76), (110, 70, 44)
    for dx in (-86, 84):
        cv.rect([x + dx - 6, base - 50, x + dx + 6, base], fill=(70, 74, 92), ol=(40, 42, 56), w=2.5)
    cv.rect([x - 100, base - 94, x + 100, base - 80], fill=wood, ol=wd, w=3, r=3)
    cv.rect([x - 100, base - 118, x + 100, base - 104], fill=wood, ol=wd, w=3, r=3)
    cv.rect([x - 100, base - 62, x + 100, base - 48], fill=wood, ol=wd, w=3, r=3)
    cv.rect([x - 94, base - 126, x - 82, base - 50], fill=(70, 74, 92), ol=(40, 42, 56), w=2.5)
    cv.rect([x + 82, base - 126, x + 94, base - 50], fill=(70, 74, 92), ol=(40, 42, 56), w=2.5)


# ============================================================ STREET (đường phố ban ngày)
def street(g):
    cv = Cv()
    hz = g - 70
    vgrad(cv, 0, hz, (118, 190, 244), (222, 240, 250))
    glow(cv, 200, 300, 260, (255, 244, 200), 0.35, 2.2)
    # nhà xa mờ (thành phố nền)
    rnd = random.Random(5)
    x = -20
    while x < W:
        bw, bh = rnd.randint(70, 150), rnd.randint(300, 560)
        col = mix((176, 200, 226), (200, 214, 232), rnd.random())
        cv.rect([x, hz - bh, x + bw, hz], fill=col)
        for wy in range(int(hz - bh + 24), int(hz - 80), 40):
            for wx in range(int(x + 14), int(x + bw - 20), 28):
                cv.rect([wx, wy, wx + 12, wy + 20], fill=mix(col, (255, 255, 255), 0.4))
        x += bw + rnd.randint(-10, 8)
    # dãy nhà phố nhiều màu
    house_row(cv, hz, 7, "day", 440, 700)
    # vỉa hè
    sy0, sy1 = hz, g + 150
    vgrad(cv, sy0, sy1, (226, 220, 210), (208, 201, 192))
    cv.rect([0, sy0, W, sy0 + 10], fill=(176, 170, 162))
    vp = (540, hz - 380)
    for k in range(-9, 22):
        bx = 540 + k * 190
        cv.line([(vp[0] + (bx - vp[0]) * (sy0 + 10 - vp[1]) / (H - vp[1]), sy0 + 10), (bx, sy1)], (196, 189, 180), 2)
    for k in range(1, 5):
        yy = sy0 + 10 + (sy1 - sy0 - 10) * (k / 5) ** 1.4
        cv.line([(0, yy), (W, yy)], (196, 189, 180), 2)
    # lề đường (bó vỉa) và mặt đường
    cv.rect([0, sy1, W, sy1 + 22], fill=(244, 240, 232), ol=(160, 154, 146), w=2.5)
    cv.rect([0, sy1 + 22, W, sy1 + 34], fill=(150, 144, 140))
    vgrad(cv, sy1 + 34, H, (98, 102, 118), (80, 84, 100))
    cv.rect([0, sy1 + 58, W, sy1 + 64], fill=(236, 232, 224))   # vạch mép đường
    for dx in range(-40, W, 260):   # vạch kẻ đứt giữa đường (nhạt vì nằm ở vùng phụ đề)
        cv.poly([(dx + 20, 1700), (dx + 190, 1700), (dx + 205, 1722), (dx + 5, 1722)], fill=(138, 142, 156))
    # cột đèn đường ở mép phải, cây trong chậu ở mép trái (chỉ là trang trí)
    lamp_post(cv, 1032, g + 120, 640, (80, 90, 110), lit=False)
    planter_tree(cv, 44, g + 110, rnd)
    power_lines(cv, 470, (66, 70, 86), 3)
    return cv.done()


def planter_tree(cv, x, base, rnd):
    trunk(cv, x, base - 40, 230, 22)
    crown(cv, x, base - 330, 100, (86, 176, 96), rnd)
    cv.rect([x - 50, base - 46, x + 50, base], fill=(190, 110, 80), ol=(110, 62, 50), w=3.5, r=6)
    cv.rect([x - 56, base - 56, x + 56, base - 40], fill=(210, 128, 94), ol=(110, 62, 50), w=3.5, r=5)


# ============================================================ NIGHT (phố ban đêm)
def night(g):
    cv = Cv()
    hz = g - 70
    vgrad(cv, 0, hz, (10, 14, 52), (66, 52, 128))
    glow(cv, 300, hz - 60, 420, (110, 70, 150), 0.4, 2.0)
    rnd = random.Random(21)
    # sao tĩnh (sao nhấp nháy vẽ ở animate)
    for _ in range(120):
        x, y = rnd.randint(10, W - 10), rnd.randint(30, 760)
        r = rnd.choice([1.2, 1.5, 2.0, 2.4])
        cv.ell([x - r, y - r, x + r, y + r], fill=mix((120, 120, 180), (255, 255, 235), rnd.random()))
    # trăng
    mx, my = 790, 300
    glow(cv, mx, my, 280, (180, 190, 255), 0.5, 2.0)
    cv.ell([mx - 86, my - 86, mx + 86, my + 86], fill=(255, 248, 214), ol=(255, 236, 170), w=4)
    for (dx, dy, r) in ((-24, -26, 20), (30, 14, 26), (-30, 34, 12), (22, -44, 10)):
        cv.ell([mx + dx - r, my + dy - r, mx + dx + r, my + dy + r], fill=(238, 226, 186))
    # mây đêm mỏng (tĩnh) + đồi tối
    hills(cv, hz - 160, 80, (50, 52, 112), 4)
    hills(cv, hz - 90, 60, (38, 42, 96), 6)
    # dãy nhà đêm có cửa sổ sáng
    house_row(cv, hz, 9, "night", 450, 700)
    # mặt đất: vỉa hè tối + đường, ánh đèn
    vgrad(cv, hz, g + 150, (66, 72, 120), (52, 56, 100))
    cv.rect([0, hz, W, hz + 10], fill=(44, 46, 86))
    for k in range(1, 5):
        yy = hz + 10 + (g + 150 - hz - 10) * (k / 5) ** 1.4
        cv.line([(0, yy), (W, yy)], (60, 64, 110), 2)
    cv.rect([0, g + 150, W, g + 172], fill=(96, 100, 150), ol=(40, 44, 84), w=2.5)
    vgrad(cv, g + 172, H, (36, 38, 76), (26, 28, 58))
    for dx in range(-40, W, 260):
        cv.poly([(dx + 20, 1700), (dx + 190, 1700), (dx + 205, 1722), (dx + 5, 1722)], fill=(56, 58, 96))
    # đèn đường: quầng sáng trên vỉa hè
    for lx in (130, 960):
        ellipse_glow(cv, lx, g + 60, 250, 60, (255, 222, 130), 0.55, 1.4)
    for lx, hgt in ((88, 600), (1000, 640)):
        hx, hy = lamp_post(cv, lx, g + 100, hgt, (44, 48, 80), lit=True)
        glow(cv, hx, hy, 170, (255, 224, 140), 0.65, 2.0)
        cv.ell([hx - 20, hy - 14, hx + 20, hy + 14], fill=(255, 246, 200))
    return cv.done()


# ============================================================ INDOOR (phòng khách)
def indoor(g):
    cv = Cv()
    fl = g - 90   # đường chân tường
    # tường: màu kem ấm + sọc giấy dán tường nhạt
    vgrad(cv, 0, fl, (250, 232, 206), (244, 220, 190))
    for x in range(0, W, 54):
        cv.rect([x, 0, x + 26, fl - 170], fill=(248, 228, 200))
    # ốp tường dưới (wainscot)
    cv.rect([0, fl - 170, W, fl], fill=(222, 178, 140))
    cv.rect([0, fl - 176, W, fl - 160], fill=(240, 214, 184), ol=(176, 134, 104), w=2.5)
    for x in range(30, W, 150):
        cv.rect([x, fl - 148, x + 110, fl - 14], fill=(228, 186, 148), ol=(190, 146, 112), w=3, r=4)
    cv.rect([0, fl - 16, W, fl], fill=(246, 238, 226), ol=(176, 134, 104), w=2.5)    # len chân tường
    # gờ trần
    cv.rect([0, 0, W, 54], fill=(250, 244, 232))
    cv.rect([0, 54, W, 66], fill=(224, 196, 164))
    # sàn gỗ phối cảnh
    vgrad(cv, fl, H, (204, 150, 104), (176, 126, 88))
    vp = (540, fl - 600)
    for k in range(-14, 26):
        bx = 540 + k * 130
        x0 = vp[0] + (bx - vp[0]) * (fl - vp[1]) / (H - vp[1])
        cv.line([(x0, fl), (bx, H)], (188, 136, 94), 2.5)
    for k in range(1, 9):
        yy = fl + (H - fl) * (k / 9) ** 1.5
        cv.line([(0, yy), (W, yy)], (190, 138, 96), 2)
    # tia nắng từ cửa sổ rọi xuống sàn (vệt sáng)
    cv.poly([(250, fl), (460, fl), (690, 1560), (470, 1560)], fill=(214, 164, 116))
    # cửa sổ ở giữa có rèm
    wx0, wx1, wy0, wy1 = 360, 720, 250, 690
    cv.rect([wx0 - 14, wy0 - 14, wx1 + 14, wy1 + 14], fill=(250, 246, 236), ol=(160, 120, 96), w=4, r=6)
    vgrad(cv, wy0, wy1, (130, 198, 246), (214, 238, 252), wx0, wx1)
    cv.rect([wx0, 520, wx1, wy1], fill=(176, 222, 160))
    for hx, hy, hr, hc in ((460, 590, 130, (140, 200, 140)), (640, 600, 150, (120, 188, 130))):
        cv.pie([hx - hr, hy - hr, hx + hr, hy + hr * 0.8], 180, 360, fill=hc)
    cv.ell([580, 296, 640, 356], fill=(255, 232, 120))
    cv.ell([390, 330, 500, 380], fill=(255, 255, 255))
    cv.ell([420, 316, 520, 372], fill=(255, 255, 255))
    cv.rect([wx0, wy0, wx1, wy1], ol=(250, 246, 236), w=6)
    cv.line([((wx0 + wx1) / 2, wy0), ((wx0 + wx1) / 2, wy1)], (250, 246, 236), 10)
    cv.line([(wx0, 470), (wx1, 470)], (250, 246, 236), 10)
    cv.rect([wx0 - 26, wy1 + 14, wx1 + 26, wy1 + 34], fill=(250, 246, 236), ol=(160, 120, 96), w=3.5, r=5)
    # rèm hai bên
    curtain = (226, 92, 100)
    cv.rect([wx0 - 90, wy0 - 62, wx1 + 90, wy0 - 46], fill=(150, 104, 70), ol=(90, 60, 44), w=3, r=7)
    for ex in (wx0 - 96, wx1 + 96):
        cv.ell([ex - 12, wy0 - 66, ex + 12, wy0 - 42], fill=(240, 190, 80), ol=(150, 104, 70), w=3)
    for side in (-1, 1):
        xin = wx0 - 4 if side < 0 else wx1 + 4
        xout = wx0 - 84 if side < 0 else wx1 + 84
        xa, xb = sorted((xin, xout))
        cv.poly([(xa, wy0 - 48), (xb, wy0 - 48), (xb + side * 8, wy1 + 24), (xa + side * 8, wy1 + 24)], fill=curtain, ol=dark(curtain, 0.5), w=3)
        for k in range(1, 4):
            fx = xa + (xb - xa) * k / 4
            cv.line([(fx, wy0 - 44), (fx + side * 8, wy1 + 20)], dark(curtain, 0.22), 4)
        cy_ = (wy0 + wy1) / 2 + 40
        cv.poly([(xa, cy_ - 14), (xb, cy_ - 14), (xb, cy_ + 12), (xa, cy_ + 12)], fill=light(curtain, 0.0), ol=dark(curtain, 0.5), w=3)
        cv.rect([xa - 2, cy_ - 8, xb + 2, cy_ + 6], fill=(250, 214, 110), ol=(170, 120, 50), w=2.5, r=5)
    # đèn thả trên trần
    cv.line([(540, 66), (540, 168)], (80, 66, 70), 4)
    glow(cv, 540, 230, 190, (255, 238, 170), 0.35, 2.0)
    cv.poly([(486, 232), (594, 232), (568, 168), (512, 168)], fill=(250, 190, 70), ol=(150, 100, 40), w=3.5)
    cv.ell([508, 224, 572, 244], fill=(255, 244, 190), ol=(150, 100, 40), w=2.5)
    # kệ sách bên trái
    shelf(cv, 28, fl - 6)
    # sofa bên phải + tranh trên sofa + đèn đứng
    for (px0, py0, px1, py1, art) in ((760, 400, 880, 520, 0), (904, 440, 1026, 556, 1)):
        cv.rect([px0, py0, px1, py1], fill=(254, 250, 240), ol=(140, 96, 66), w=5, r=3)
        cv.rect([px0 + 10, py0 + 10, px1 - 10, py1 - 10], fill=(168, 218, 244) if art == 0 else (252, 218, 150))
        if art == 0:
            cv.poly([(px0 + 10, py1 - 10), (px0 + 52, py0 + 54), (px0 + 90, py1 - 10)], fill=(104, 176, 128))
            cv.ell([px1 - 44, py0 + 18, px1 - 20, py0 + 42], fill=(255, 236, 130))
        else:
            cv.ell([px0 + 34, py0 + 24, px0 + 90, py0 + 80], fill=(240, 120, 120))
            cv.rect([px0 + 56, py0 + 70, px0 + 64, py1 - 10], fill=(106, 160, 110))
    sofa(cv, 910, fl + 6)
    floor_lamp(cv, 620, fl + 4)
    potted_plant(cv, 316, fl + 10, 1.35)
    # thảm giữa phòng (vùng nhân vật đứng; màu nhạt để nhân vật nổi)
    cv.ell([130, 1120, 950, 1400], fill=(214, 108, 104), ol=(150, 70, 74), w=5)
    cv.ell([176, 1146, 904, 1374], fill=(240, 196, 150))
    cv.ell([226, 1172, 854, 1348], fill=(222, 120, 114), ol=(250, 224, 190), w=5)
    for k in range(18):
        a = k / 18 * 6.28
        cv.ell([540 + math.cos(a) * 390 - 8, 1260 + math.sin(a) * 112 - 5, 540 + math.cos(a) * 390 + 8, 1260 + math.sin(a) * 112 + 5], fill=(252, 226, 190))
    return cv.done()


def shelf(cv, x, base):
    wood, ol = (170, 112, 72), (100, 64, 44)
    cv.rect([x, base - 740, x + 220, base], fill=wood, ol=ol, w=4, r=4)
    cv.rect([x + 12, base - 728, x + 208, base - 12], fill=(124, 80, 54))
    rnd = random.Random(3)
    for i in range(4):
        y1 = base - 18 - i * 180
        cv.rect([x + 8, y1 - 8, x + 212, y1 + 4], fill=wood, ol=ol, w=3)
        xx = x + 20
        while xx < x + 190:
            bw = rnd.randint(16, 30)
            bh = rnd.randint(84, 150)
            c = rnd.choice([(230, 90, 90), (80, 150, 220), (250, 200, 70), (110, 190, 130), (180, 120, 210), (250, 150, 80)])
            if i == 2 and 110 < xx - x < 150:
                xx += 36
                continue
            cv.rect([xx, y1 - 8 - bh, xx + bw, y1 - 8], fill=c, ol=dark(c, 0.5), w=2.5, r=2)
            cv.line([(xx + 4, y1 - 16 - bh * 0.5), (xx + bw - 4, y1 - 16 - bh * 0.5)], light(c, 0.5), 3)
            xx += bw + 2
    # đồ trang trí trên kệ: hộp, quả địa cầu
    cv.rect([x + 112, base - 8 - 372 - 70, x + 168, base - 8 - 372], fill=(250, 200, 70), ol=(160, 110, 40), w=3, r=4)
    cv.ell([x + 124, base - 8 - 372 - 92, x + 156, base - 8 - 372 - 60], fill=(90, 160, 230), ol=(40, 80, 140), w=3)


def sofa(cv, cx, base):
    col = (84, 150, 210)
    ol = dark(col, 0.55)
    # lưng tựa, thân, tay vịn, đệm, chân
    cv.rect([cx - 215, base - 250, cx + 215, base - 60], fill=col, ol=ol, w=5, r=36)
    cv.rect([cx - 215, base - 250, cx + 215, base - 215], fill=light(col, 0.12), r=30)
    for k in (-1, 1):
        cv.rect([cx + k * 108 - 92, base - 200, cx + k * 108 + 92, base - 112], fill=light(col, 0.1), ol=ol, w=4, r=22)
    cv.rect([cx - 240, base - 160, cx - 188, base - 12], fill=dark(col, 0.1), ol=ol, w=5, r=22)
    cv.rect([cx + 188, base - 160, cx + 240, base - 12], fill=dark(col, 0.1), ol=ol, w=5, r=22)
    cv.rect([cx - 196, base - 124, cx + 196, base - 32], fill=col, ol=ol, w=5, r=22)
    cv.line([(cx, base - 124), (cx, base - 34)], dark(col, 0.3), 4)
    cv.rect([cx - 210, base - 22, cx - 192, base + 2], fill=(110, 72, 48))
    cv.rect([cx + 192, base - 22, cx + 210, base + 2], fill=(110, 72, 48))
    # gối
    cv.poly([(cx - 150, base - 190), (cx - 80, base - 200), (cx - 70, base - 130), (cx - 140, base - 120)], fill=(250, 200, 80), ol=(160, 110, 40), w=3.5)
    cv.poly([(cx + 80, base - 196), (cx + 150, base - 190), (cx + 142, base - 124), (cx + 72, base - 130)], fill=(240, 110, 120), ol=(150, 60, 70), w=3.5)


def floor_lamp(cv, x, base):
    glow(cv, x, base - 540, 150, (255, 236, 170), 0.35, 2.0)
    cv.ell([x - 32, base - 6, x + 32, base + 10], fill=(70, 60, 70), ol=(40, 34, 44), w=3)
    cv.rect([x - 5, base - 500, x + 5, base], fill=(90, 80, 90), ol=(40, 34, 44), w=2.5)
    cv.poly([(x - 52, base - 440), (x + 52, base - 440), (x + 34, base - 530), (x - 34, base - 530)], fill=(252, 220, 130), ol=(160, 110, 50), w=4)
    cv.poly([(x + 8, base - 440), (x + 52, base - 440), (x + 34, base - 530), (x + 8, base - 530)], fill=(236, 190, 100))


# ============================================================ BEACH (biển)
def beach(g):
    cv = Cv()
    rnd = random.Random(31)
    sea0, shore = g - 380, g - 85
    vgrad(cv, 0, sea0 + 10, (96, 194, 244), (214, 242, 252))
    glow(cv, 190, 330, 260, (255, 246, 190), 0.55, 2.2)
    for i in range(12):   # tia nắng
        a = i / 12 * 6.28
        cv.poly([(190 + math.cos(a - 0.05) * 90, 330 + math.sin(a - 0.05) * 90), (190 + math.cos(a + 0.05) * 90, 330 + math.sin(a + 0.05) * 90),
                 (190 + math.cos(a) * 130, 330 + math.sin(a) * 130)], fill=(255, 236, 130))
    cv.ell([190 - 74, 330 - 74, 190 + 74, 330 + 74], fill=(255, 226, 96), ol=(255, 200, 70), w=4)
    cv.ell([190 - 56, 330 - 60, 190 + 46, 330 + 40], fill=(255, 240, 150))
    # đảo xa
    hills(cv, sea0 + 6, 40, (136, 190, 190), 9, bottom=sea0 + 12, freq=0.7)
    # biển nhiều dải màu
    vgrad(cv, sea0 + 10, shore + 4, (84, 204, 224), (30, 150, 206))
    for i in range(7):
        y = sea0 + 30 + i * 28
        cv.rect([0, y, W, y + 8], fill=mix((84, 204, 224), (30, 150, 206), i / 7 * 0.7 + 0.1))
    for _ in range(28):
        x, y = rnd.randint(0, W), rnd.randint(int(sea0 + 20), int(shore - 20))
        cv.line([(x, y), (x + rnd.randint(30, 80), y)], (190, 238, 248), 4)
    # thuyền buồm
    boat(cv, 760, sea0 + 78, 1.0)
    boat(cv, 330, sea0 + 36, 0.5)
    # cát
    vgrad(cv, shore, H, (246, 226, 168), (226, 200, 138))
    # dải cát ướt
    cv.poly([(0, shore), (W, shore), (W, shore + 46), (0, shore + 46)], fill=(214, 186, 130))
    for _ in range(80):
        x, y = rnd.randint(0, W), rnd.randint(int(shore + 70), 1360)
        cv.ell([x - 3, y - 1.5, x + 3, y + 1.5], fill=(224, 200, 140))
    # dừa (mép phải, mép trái), ô bãi biển, khăn, vỏ sò, sao biển
    palm(cv, 960, g - 50, 620, -1)
    palm(cv, 40, g - 40, 480, 1)
    cv.ell([620, g + 40, 800, g + 62], fill=(214, 188, 130))
    beach_umbrella(cv, 150, g - 20)
    cv.poly([(840, g - 30), (990, g - 30), (1040, g + 20), (880, g + 20)], fill=(255, 130, 130), ol=(170, 70, 80), w=3.5)
    for k in range(4):
        cv.poly([(840 + k * 38 + 0, g - 30), (840 + k * 38 + 19, g - 30), (880 + k * 40 + 20, g + 20), (880 + k * 40 + 0, g + 20)], fill=(255, 245, 235)) if k % 2 == 0 else None
    cv.ell([420, g + 80, 454, g + 100], fill=(250, 190, 200), ol=(190, 120, 130), w=2.5)
    star(cv, 700, g + 90, 22)
    return cv.done()


def star(cv, x, y, r, fill=(255, 140, 90)):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((x + math.cos(a) * rr, y + math.sin(a) * rr))
    cv.poly(pts, fill=fill, ol=dark(fill, 0.4), w=2.5)


def boat(cv, x, y, s):
    hull = (232, 90, 84)
    cv.poly([(x - 90 * s, y), (x + 90 * s, y), (x + 62 * s, y + 34 * s), (x - 60 * s, y + 34 * s)], fill=hull, ol=dark(hull, 0.5), w=3.5 * s)
    cv.line([(x - 80 * s, y + 10 * s), (x + 80 * s, y + 10 * s)], (255, 240, 220), 4 * s)
    cv.line([(x, y), (x, y - 190 * s)], (110, 76, 54), 6 * s)
    cv.poly([(x + 6 * s, y - 186 * s), (x + 6 * s, y - 14 * s), (x + 100 * s, y - 14 * s)], fill=(255, 255, 255), ol=(130, 140, 170), w=3 * s)
    cv.poly([(x - 6 * s, y - 150 * s), (x - 6 * s, y - 14 * s), (x - 70 * s, y - 14 * s)], fill=(255, 218, 110), ol=(190, 140, 50), w=3 * s)
    cv.poly([(x, y - 190 * s), (x + 36 * s, y - 180 * s), (x, y - 168 * s)], fill=(235, 80, 80))
    cv.ell([x - 100 * s, y + 28 * s, x + 100 * s, y + 46 * s], fill=(52, 168, 214))


def palm(cv, x, base, h, lean):
    ol = (92, 62, 44)
    pts = []
    n = 14
    for i in range(n + 1):
        t = i / n
        pts.append((x + lean * 70 * (t ** 1.6) * (h / 600), base - h * t))
    for i in range(n):
        a, b = pts[i], pts[i + 1]
        wd = 24 - 10 * i / n
        cv.line([a, b], ol, wd + 6)
    for i in range(n):
        a, b = pts[i], pts[i + 1]
        wd = 24 - 10 * i / n
        cv.line([a, b], (176, 124, 82), wd)
        cv.line([(a[0] + 5, a[1]), (b[0] + 5, b[1])], (150, 102, 66), wd * 0.35)
        if i % 2 == 0:
            cv.line([(a[0] - wd / 2, a[1]), (a[0] + wd / 2, a[1])], (130, 88, 58), 3)
    tx, ty = pts[-1]
    for ang in (-170, -140, -105, -75, -40, -10, 18, -125, -55):
        L = 190 if ang % 2 == 0 else 160
        a = math.radians(ang)
        ex, ey = tx + math.cos(a) * L, ty + math.sin(a) * L * 0.55 + 70 * (1 if abs(math.cos(a)) > 0.6 else 0.2)
        mx, my = tx + math.cos(a) * L * 0.5, ty + math.sin(a) * L * 0.5 - 40
        nx, ny = -(ey - ty), (ex - tx)
        nn = math.hypot(nx, ny)
        wv = 34
        cv.poly([(tx, ty), (mx + nx / nn * wv, my + ny / nn * wv), (ex, ey), (mx - nx / nn * wv * 0.4, my - ny / nn * wv * 0.4)], fill=(70, 170, 92), ol=(36, 104, 68), w=3.5)
        cv.line([(tx, ty), (ex, ey)], (40, 118, 76), 3)
    for dx in (-18, 12, -2):
        cv.ell([tx + dx - 18, ty + 6, tx + dx + 18, ty + 42], fill=(140, 96, 60), ol=ol, w=3)


def beach_umbrella(cv, x, base):
    cv.line([(x, base), (x - 10, base - 300)], (120, 86, 60), 9)
    cols = [(240, 80, 80), (255, 255, 255)]
    cx, cy = x - 10, base - 300
    for k in range(6):
        a0, a1 = 180 + k * 30, 210 + k * 30
        cv.pie([cx - 190, cy - 110, cx + 190, cy + 110], a0, a1, fill=cols[k % 2], ol=(150, 70, 70), w=3)
    cv.ell([cx - 8, cy - 118, cx + 8, cy - 102], fill=(120, 86, 60))


# ============================================================ WINTER (tuyết)
def winter(g):
    cv = Cv()
    rnd = random.Random(41)
    hz = g - 90
    vgrad(cv, 0, hz, (176, 200, 232), (246, 232, 240))
    glow(cv, 780, 360, 240, (255, 240, 230), 0.6, 2.0)
    cv.ell([780 - 48, 360 - 48, 780 + 48, 360 + 48], fill=(255, 250, 240))
    hills(cv, hz - 150, 80, (214, 226, 244), 12)
    hills(cv, hz - 90, 60, (232, 240, 252), 13)
    for x, h in ((60, 300), (180, 360), (290, 280), (800, 330), (930, 380), (1030, 290)):   # rừng thông xa
        pine(cv, x, hz - 40 + rnd.randint(-10, 10), h * 0.85, (96, 150, 150), snow=True)
    # nhà gỗ xa bên trái
    cabin(cv, 190, hz - 30)
    vgrad(cv, hz - 20, hz + 130, (240, 246, 254), (248, 251, 255))
    hills(cv, hz + 40, 18, (248, 251, 255), 14, bottom=hz + 130, step=12, freq=1.6)
    vgrad(cv, hz + 130, H, (248, 251, 255), (186, 206, 236))
    # bóng xanh trên tuyết, gò tuyết
    ellipse_glow(cv, 540, g + 60, 520, 70, (200, 214, 240), 0.5, 1.2)
    for _ in range(40):
        x, y = rnd.randint(0, W), rnd.randint(int(hz + 40), 1380)
        cv.ell([x - 4, y - 2, x + 4, y + 2], fill=(214, 226, 246))
    # cây trụi lá có tuyết đọng (trái), người tuyết (phải), thông lớn ở mép
    for x, bs in ((44, 1.0),):
        bare_tree(cv, x, g - 40, 420 * bs)
    pine(cv, 1030, g - 100, 560, (70, 130, 130), snow=True, wd=260)
    snowman(cv, 905, g + 30, 1.0)
    return cv.done()


def cabin(cv, x, base):
    ol = (96, 60, 48)
    cv.rect([x - 120, base - 150, x + 120, base], fill=(190, 120, 84), ol=ol, w=4)
    for k in range(1, 5):
        cv.line([(x - 120, base - 150 + k * 30), (x + 120, base - 150 + k * 30)], (160, 96, 68), 3)
    cv.poly([(x - 150, base - 144), (x, base - 250), (x + 150, base - 144)], fill=(250, 252, 255), ol=(150, 160, 190), w=4)
    cv.poly([(x - 150, base - 144), (x, base - 250), (x, base - 232), (x - 130, base - 144)], fill=(214, 120, 96))
    cv.rect([x - 22, base - 100, x + 22, base], fill=(120, 70, 50), ol=ol, w=3)
    cv.rect([x + 56, base - 110, x + 100, base - 66], fill=(255, 220, 130), ol=ol, w=3)
    cv.rect([x - 100, base - 110, x - 58, base - 66], fill=(255, 220, 130), ol=ol, w=3)
    cv.rect([x + 70, base - 290, x + 96, base - 210], fill=(176, 108, 90), ol=ol, w=3)
    cv.rect([x + 64, base - 300, x + 102, base - 284], fill=(250, 252, 255), ol=(150, 160, 190), w=2.5)


def bare_tree(cv, x, base, h):
    br = (112, 82, 66)
    cv.poly([(x - 20, base), (x - 8, base - h * 0.55), (x + 8, base - h * 0.55), (x + 20, base)], fill=br, ol=dark(br, 0.5), w=3)
    for ex, ey, wd in ((-130, 0.95, 12), (120, 1.0, 12), (-90, 0.78, 10), (100, 0.8, 10), (-40, 1.05, 9), (36, 1.1, 9)):
        cv.line([(x, base - h * 0.5), (x + ex, base - h * ey)], br, wd)
        cv.ell([x + ex - 24, base - h * ey - 12, x + ex + 24, base - h * ey + 6], fill=(250, 252, 255), ol=(170, 182, 210), w=2)
    cv.ell([x - 26, base - h * 0.6, x + 26, base - h * 0.5], fill=(250, 252, 255))


def snowman(cv, x, base, s):
    ol = (120, 140, 180)
    cv.ell([x - 70 * s, base - 120 * s, x + 70 * s, base + 4 * s], fill=(250, 252, 255), ol=ol, w=3.5)
    cv.ell([x - 54 * s, base - 220 * s, x + 54 * s, base - 108 * s], fill=(250, 252, 255), ol=ol, w=3.5)
    cv.ell([x - 40 * s, base - 292 * s, x + 40 * s, base - 208 * s], fill=(250, 252, 255), ol=ol, w=3.5)
    cv.ell([x - 36 * s, base - 110 * s, x - 6 * s, base - 8 * s], fill=(226, 234, 248))
    for dx in (-16, 14):
        cv.ell([x + dx * s - 5 * s, base - 262 * s, x + dx * s + 5 * s, base - 252 * s], fill=(40, 40, 60))
    cv.poly([(x, base - 250 * s), (x + 48 * s, base - 242 * s), (x, base - 236 * s)], fill=(255, 140, 50), ol=(180, 80, 30), w=2)
    for k in range(3):
        cv.ell([x - 5 * s, base - 192 * s + k * 34 * s, x + 5 * s, base - 182 * s + k * 34 * s], fill=(50, 50, 70))
    cv.rect([x - 44 * s, base - 296 * s, x + 44 * s, base - 282 * s], fill=(80, 90, 130), ol=(40, 44, 70), w=2.5)
    cv.rect([x - 28 * s, base - 346 * s, x + 28 * s, base - 292 * s], fill=(80, 90, 130), ol=(40, 44, 70), w=3)
    cv.rect([x - 28 * s, base - 316 * s, x + 28 * s, base - 304 * s], fill=(226, 80, 90))
    cv.poly([(x - 36 * s, base - 206 * s), (x + 36 * s, base - 206 * s), (x + 30 * s, base - 190 * s), (x - 30 * s, base - 190 * s)], fill=(226, 80, 90), ol=(140, 40, 56), w=2.5)
    cv.line([(x - 54 * s, base - 168 * s), (x - 110 * s, base - 214 * s)], (112, 82, 66), 7 * s)
    cv.line([(x + 54 * s, base - 168 * s), (x + 110 * s, base - 206 * s)], (112, 82, 66), 7 * s)


# ============================================================ RAIN (mưa)
def rain(g):
    cv = Cv()
    hz = g - 70
    vgrad(cv, 0, hz, (84, 94, 118), (150, 160, 178))
    rnd = random.Random(51)
    # lớp mây dày xám (tĩnh) — các lớp mây di động vẽ ở animate
    for cx, cy, r in ((120, 160, 220), (420, 110, 260), (760, 150, 240), (1000, 230, 200), (300, 300, 200), (640, 330, 220)):
        cv.ell([cx - r, cy - r * 0.45, cx + r, cy + r * 0.45], fill=(110, 118, 140))
    for cx, cy, r in ((60, 60, 220), (380, 30, 240), (720, 50, 260), (1020, 90, 220)):
        cv.ell([cx - r, cy - r * 0.45, cx + r, cy + r * 0.45], fill=(86, 94, 116))
    hills(cv, hz - 140, 60, (128, 140, 160), 22)
    house_row(cv, hz, 17, "rain", 440, 700)
    # vỉa hè ướt
    vgrad(cv, hz, g + 150, (150, 158, 172), (126, 134, 150))
    cv.rect([0, hz, W, hz + 10], fill=(110, 116, 132))
    for k in range(1, 5):
        yy = hz + 10 + (g + 150 - hz - 10) * (k / 5) ** 1.4
        cv.line([(0, yy), (W, yy)], (132, 140, 156), 2)
    cv.rect([0, g + 150, W, g + 172], fill=(182, 188, 200), ol=(100, 106, 122), w=2.5)
    vgrad(cv, g + 172, H, (88, 94, 112), (70, 76, 96))
    for dx in range(-40, W, 260):
        cv.poly([(dx + 20, 1700), (dx + 190, 1700), (dx + 205, 1722), (dx + 5, 1722)], fill=(104, 110, 128))
    # phản chiếu đèn/mái hiên trên mặt đường ướt
    for lx, col in ((300, (255, 214, 140)), (760, (255, 190, 130))):
        ellipse_glow(cv, lx, g + 70, 160, 30, col, 0.35, 1.5)
    # vũng nước (sóng gợn vẽ ở animate)
    for px, py, rx, ry in PUDDLES:
        cv.ell([px - rx, py - ry, px + rx, py + ry], fill=(112, 130, 158), ol=(92, 108, 134), w=3)
        cv.ell([px - rx * 0.78, py - ry * 0.55, px + rx * 0.2, py - ry * 0.12], fill=(158, 176, 202))
    # cột đèn, cây trong chậu bên mép
    hx, hy = lamp_post(cv, 1030, g + 120, 640, (66, 72, 92), lit=True, head=(255, 226, 150))
    glow(cv, hx, hy, 140, (255, 226, 160), 0.45, 2.0)
    planter_tree_gray(cv, 44, g + 110, rnd)
    power_lines(cv, 470, (54, 58, 76), 4)
    return cv.done()


PUDDLES = [(230, 1292, 140, 26), (860, 1272, 120, 22), (560, 1400, 170, 30)]


def planter_tree_gray(cv, x, base, rnd):
    trunk(cv, x, base - 40, 230, 22, (112, 90, 74))
    crown(cv, x, base - 330, 100, (78, 128, 96), rnd)
    cv.rect([x - 50, base - 46, x + 50, base], fill=(150, 100, 86), ol=(90, 60, 56), w=3.5, r=6)
    cv.rect([x - 56, base - 56, x + 56, base - 40], fill=(170, 112, 96), ol=(90, 60, 56), w=3.5, r=5)


# ============================================================ API
_BUILD = {"park": park, "street": street, "indoor": indoor, "night": night, "beach": beach, "winter": winter, "rain": rain}


def build(name, ground):
    """Vẽ nền tĩnh cho một loại cảnh (không có thì dùng công viên)."""
    return _BUILD.get(name, park)(ground)


def _sprite_snow(r):
    key = ("snow", r)
    if key not in _sprites:
        n = int(r * 4 + 4)
        cv = Cv(n, n, "RGBA", (0, 0, 0, 0))
        cv.ell([n / 2 - r - 2, n / 2 - r - 2, n / 2 + r + 2, n / 2 + r + 2], fill=(255, 255, 255, 70))
        cv.ell([n / 2 - r, n / 2 - r, n / 2 + r, n / 2 + r], fill=(255, 255, 255, 255))
        _sprites[key] = cv.done_sized(n, n)
    return _sprites[key]


def animate(name, dr, t, g=1200):
    """Chuyển động nhẹ chồng lên nền tĩnh, mỗi khung vẽ rất ít."""
    if name == "winter":
        for i in range(70):   # tuyết hai lớp: hạt to rơi nhanh, hạt nhỏ rơi chậm
            big = i % 3 == 0
            sp = 120 + (i % 5) * 20 if big else 55 + (i % 4) * 12
            x = (i * 97.3 + 26 * math.sin(t * 0.9 + i) + t * (8 + i % 4 * 4)) % (W + 40) - 20
            y = (i * 53.7 + t * sp) % (H + 40) - 20
            paste_sprite(dr, _sprite_snow(7 if big else 4), x - (7 if big else 4) * 2 - 2, y - (7 if big else 4) * 2 - 2)
    elif name == "rain":
        drifting_clouds(dr, t, ((100, 120, 440, 14), (700, 200, 380, 10)), col=(124, 132, 152), shade=(100, 108, 130))
        for i in range(120):
            x = (i * 131.7 + t * 90) % (W + 60) - 30
            ln = 38 + (i % 3) * 14
            y = (i * 71.3 + t * (1250 + (i % 4) * 150)) % (H + 80) - 40
            c = (200, 218, 242) if i % 3 else (232, 242, 255)
            dr.line([(x, y), (x - ln * 0.28, y + ln)], fill=c, width=3 if i % 3 else 2)
        for k, (px, py, rx, ry) in enumerate(PUDDLES):   # gợn sóng trong vũng nước
            for j in range(2):
                ph = (t * 1.1 + k * 0.37 + j * 0.5) % 1.0
                cx = px + (k * 53 + j * 71) % int(rx) - rx * 0.4
                rr = ph * rx * 0.5
                if rr > 3:
                    dr.ellipse([cx - rr, py - rr * ry / rx * 0.9, cx + rr, py + rr * ry / rx * 0.9], outline=(226, 236, 250), width=2)
    elif name == "night":
        rnd = random.Random(3)
        for i in range(34):   # sao nhấp nháy: chấm sáng, vài ngôi lấp lánh hình chữ thập
            x, y = rnd.randint(20, W - 20), rnd.randint(40, 400)
            tw = 0.5 + 0.5 * math.sin(t * 2.2 + i * 1.7)
            c = mix((70, 66, 130), (255, 255, 240), tw)
            r = 2.2 + 1.8 * tw if i % 4 else 3 + 3 * tw
            dr.ellipse([x - r, y - r, x + r, y + r], fill=c)
            if i % 4 == 0 and tw > 0.5:
                L = 7 + 10 * tw
                dr.line([(x - L, y), (x + L, y)], fill=c, width=2)
                dr.line([(x, y - L), (x, y + L)], fill=c, width=2)
        drifting_clouds(dr, t, ((60, 150, 360, 9),), col=(78, 80, 150), shade=(60, 62, 128))
        for i in range(9):   # đom đóm
            fx = (i * 211 + 60 * math.sin(t * 0.6 + i * 2.1) + 90) % (W - 120) + 60
            fy = 1150 + (i * 37) % 170 + 26 * math.sin(t * 0.9 + i * 1.3)
            pulse = 0.5 + 0.5 * math.sin(t * 2.4 + i * 1.9)
            r = 7 + int(6 * pulse)
            paste_sprite(dr, soft_dot(r, (255, 236, 130)), fx - r * 2, fy - r * 2)
    elif name == "beach":
        drifting_clouds(dr, t, ((120, 220, 360, 14), (700, 150, 300, 9), (460, 380, 240, 11)))
        sea0, shore = g - 380, g - 85
        for i in range(7):   # sóng nhỏ trôi ngang trên mặt biển
            y = sea0 + 60 + i * 42
            off = (t * (30 + i * 6) + i * 90) % 220
            for x in range(-220, W + 220, 220):
                dr.arc([x + off, y, x + off + 110, y + 22], 200, 340, fill=(214, 246, 252), width=4)
        # bọt sóng vỗ bờ
        pts = [(x, shore - 6 + 12 * math.sin(x / 150 + t * 1.6) + 8 * math.sin(t * 0.9)) for x in range(-10, W + 30, 30)]
        dr.polygon(pts + [(W + 10, shore - 20), (-10, shore - 20)], fill=(62, 176, 218))
        dr.line(pts, fill=(255, 255, 255), width=8)
        pts2 = [(x, y + 14) for x, y in pts]
        dr.line(pts2, fill=(238, 250, 252), width=4)
        for i in range(3):   # chim hải âu
            bx = (i * 430 + t * (60 + i * 10)) % (W + 200) - 100
            by = 520 + i * 70 + 16 * math.sin(t * 1.4 + i)
            fl = math.sin(t * 6 + i) * 8
            dr.line([(bx - 24, by + fl), (bx - 10, by - 8 - fl * 0.4), (bx, by), (bx + 10, by - 8 - fl * 0.4), (bx + 24, by + fl)], fill=(70, 80, 100), width=4, joint="curve")
    elif name == "park":
        drifting_clouds(dr, t, ((200, 300, 380, 14), (700, 200, 300, 9), (960, 470, 260, 12)))
        for i in range(2):   # bướm bay trên bụi hoa
            bx = 130 + i * 840 + 40 * math.sin(t * 1.1 + i * 3)
            by = 1060 + 30 * math.sin(t * 1.7 + i) - i * 10
            fl = abs(math.sin(t * 11 + i)) * 9 + 2
            c = (255, 150, 90) if i == 0 else (130, 170, 255)
            dr.ellipse([bx - fl - 3, by - 10, bx + 1, by + 4], fill=c)
            dr.ellipse([bx - 1, by - 10, bx + fl + 3, by + 4], fill=c)
            dr.line([(bx, by - 4), (bx, by + 6)], fill=(60, 50, 70), width=3)
    elif name == "street":
        drifting_clouds(dr, t, ((100, 130, 360, 12), (620, 80, 300, 9), (900, 260, 260, 14)))
    elif name == "indoor":
        for i in range(10):   # hạt bụi lấp lánh trong vệt nắng
            x = 330 + (i * 57 + 12 * math.sin(t * 0.7 + i)) % 300
            y = 700 + (i * 83 + t * (10 + i % 3 * 4)) % 480
            tw = 0.5 + 0.5 * math.sin(t * 2 + i)
            r = 2 + tw * 2
            dr.ellipse([x - r, y - r, x + r, y + r], fill=mix((240, 214, 184), (255, 255, 240), tw))
