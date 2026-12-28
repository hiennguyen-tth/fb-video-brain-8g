"""Đồ vật vẽ bằng code cho truyện hoạt hình: lời kể nhắc tới đồ vật nào thì đồ vật đó hiện ra trên hình đúng lúc.

Trước đây lời kể nói "quên mang ô", "mở hộp quà", "miếng cá" nhưng hình chỉ có hai người que đứng trơ trọi, nên người
xem thấy tiếng và hình lệch nhau. Giờ mỗi đồ vật là một hình vẽ riêng, hiện ra (nảy lên) ở đúng vế câu nhắc tới nó."""
import math
import re

from PIL import Image, ImageDraw

OUT = (25, 25, 35)   # màu viền mực, giống viền nhân vật


def _rx(*words):
    return re.compile(r"(?<!\w)(?:" + "|".join(words) + r")(?!\w)")


# (tên, từ khoá trong lời kể, kiểu đặt)
#   over   = trên đầu người được nhắc tới         front = trước ngực người đó (đang cầm)
#   ground = đặt dưới đất cạnh người đó            side  = vật lớn đứng phía sau cảnh
RULES = [
    ("gift", _rx("hộp quà", "món quà"), "front"),
    ("box", _rx("hộp", "hộp giấy", "thùng"), "ground"),
    ("umbrella", _rx("ô", "chiếc ô", "cái ô"), "over"),
    ("fish", _rx("cá", "miếng cá"), "front"),
    ("bus", _rx("xe buýt", "xe bus"), "side"),
    ("clock", _rx("báo thức", "đồng hồ"), "side"),
    ("fridge", _rx("tủ lạnh", "tủ"), "side"),
    ("bed", _rx("giường", "chăn", "nằm xuống"), "side"),
    ("window", _rx("cửa sổ"), "side"),
    ("piggy", _rx("heo đất"), "front"),
    ("phone", _rx("điện thoại", "tin nhắn", "nhắn tin", "nút gửi", "nhắn"), "front"),
    ("noodle", _rx("tô mì", "mì", "bún", "phở"), "front"),
    ("carrot", _rx("cà rốt", "củ cà rốt"), "front"),
    ("paper", _rx("bài kiểm tra", "bài thi", "tờ giấy", "đáp án", "điểm mười"), "front"),
    ("trophy", _rx("cúp"), "ground"),
    ("dumbbell", _rx("tạ", "quả tạ"), "front"),
    ("apple", _rx("táo", "quả táo", "giỏ táo"), "front"),
    ("cup", _rx("cà phê", "trà sữa", "uống nước", "ly nước"), "front"),
    ("candy", _rx("kẹo", "túi kẹo"), "front"),
    ("money", _rx("tờ tiền", "tiền", "đồng xu", "ví"), "front"),
    ("egg", _rx("trứng"), "front"),
    ("lemon", _rx("chanh", "trái chanh"), "front"),
    ("controller", _rx("chơi game", "game"), "front"),
    ("stone", _rx("hòn đá"), "ground"),
    ("basket", _rx("mớ rau", "rau", "hành", "mắm"), "front"),
    ("ball", _rx("quả bóng"), "ground"),
    ("map", _rx("bản đồ"), "front"),
    ("letter", _rx("lá thư", "bức thư", "phong thư", "chai thư"), "front"),
    ("key", _rx("chìa khóa"), "front"),
    ("lantern", _rx("đèn lồng"), "front"),
    ("kite", _rx("diều"), "over"),
    ("tent", re.compile(r"(?<!\w)lều(?!\w)(?!\s+(?:sập|sụp|xẹp|bay|đáp))"), "side"),
    ("boat", re.compile(r"(?<!\w)(?:chiếc|con)?\s*thuyền(?!\w)(?!\s+giấy)"), "side"),
    ("campfire", _rx("lửa trại", "đống lửa", "bếp lửa"), "side"),
]
WHERE = {name: where for name, _, where in RULES}
BIG = {"bus", "fridge", "bed", "window", "clock", "tent", "boat"}


# "quên mang ô", "không có ô", "chưa có tiền"... : đồ vật KHÔNG có mặt, không được vẽ
_NEG = re.compile(r"(?:quên(?: mang| đem| cầm)?|không (?:có|mang|đem|cầm|còn)|chưa (?:có|mang)|thiếu|hết sạch)\s+(?:\w+\s+){0,2}$"
                  r"|(?:như|giống|tựa|mùi)\s+(?:\w+\s+){0,1}$")   # "lăn như quả bóng", "mùi cá": không có đồ vật thật
_GONE = re.compile(r"^\W*(?:\w+\s+){0,2}(?:đã\s+)?(?:biến mất|mất tiêu|không còn)")   # "củ cà rốt đã biến mất"


def find_props(text):
    """Các đồ vật được nhắc tới trong một vế câu, theo thứ tự xuất hiện (bỏ qua đồ vật bị phủ định)."""
    t = text.lower().replace("hộp trứng", "trứng").replace("giấy gói kẹo", "kẹo").replace("tiếng đồng hồ", "tiếng").replace("hồi hộp", "hồi-hồp")
    found = []
    for name, rx, _ in RULES:
        m = rx.search(t)
        while m and (_NEG.search(t[:m.start()]) or _GONE.search(t[m.end():])):
            m = rx.search(t, m.end())
        if m:
            found.append((m.start(), name))
    return [n for _, n in sorted(found)]


# ------------------------------------------------------------------ vẽ từng đồ vật
# Mỗi đồ vật vẽ ở độ phân giải gấp đôi vào một ảnh nhỏ trong suốt (có viền mực dày 4-6px, mảng tối/sáng cho có khối, bóng đổ
# nhẹ dưới chân) rồi thu nhỏ và dán lên khung hình: nét mịn không răng cưa. Ảnh được cache theo (đồ vật, cỡ, thời điểm),
# nên dựng video không chậm đi đáng kể.
# (x, y) = giữa đáy của đồ vật. u = tỉ lệ (1 = cỡ nhân vật chính). t = thời gian để vẽ chuyển động (hơi nước, rung...).
from PIL import Image, ImageDraw

SS = 2   # độ phân giải vẽ gấp đôi


class _SS:
    """Bút vẽ nhận toạ độ thường và vẽ lên ảnh gấp SS lần (cùng các hàm với ImageDraw)."""
    ss = SS

    def __init__(self, img):
        self.d = ImageDraw.Draw(img)

    @staticmethod
    def _c(xy):
        out = []
        for v in xy:
            if isinstance(v, (tuple, list)):
                out.extend((v[0] * SS, v[1] * SS))
            else:
                out.append(v * SS)
        return out

    def ellipse(self, xy, fill=None, outline=None, width=1):
        x0, y0, x1, y1 = xy
        self.d.ellipse(self._c([min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)]), fill=fill, outline=outline, width=int(width * SS))

    def rectangle(self, xy, fill=None, outline=None, width=1):
        x0, y0, x1, y1 = xy
        self.d.rectangle(self._c([min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)]), fill=fill, outline=outline, width=int(width * SS))

    def rounded_rectangle(self, xy, radius=0, fill=None, outline=None, width=1):
        x0, y0, x1, y1 = xy
        self.d.rounded_rectangle(self._c([min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)]), radius=max(0, radius) * SS, fill=fill, outline=outline, width=int(width * SS))

    def polygon(self, xy, fill=None, outline=None):
        self.d.polygon(self._c(xy), fill=fill, outline=outline)

    def line(self, xy, fill=None, width=1, joint=None):
        w = max(1, int(width * SS))
        self.d.line(self._c(xy), fill=fill, width=w, joint="curve")
        if w >= 5:   # đầu nét tròn
            r = w / 2
            for px, py in (xy[0], xy[-1]):
                self.d.ellipse([px * SS - r, py * SS - r, px * SS + r, py * SS + r], fill=fill)

    def arc(self, xy, start, end, fill=None, width=1):
        self.d.arc(self._c(xy), start, end, fill=fill, width=max(1, int(width * SS)))

    def pieslice(self, xy, start, end, fill=None, outline=None, width=1):
        self.d.pieslice(self._c(xy), start, end, fill=fill, outline=outline, width=int(width * SS))

    def text(self, xy, text, font=None, fill=None, anchor=None, stroke_width=0, stroke_fill=None):
        self.d.text(self._c([xy[0], xy[1]]), text, font=font, fill=fill, anchor=anchor, stroke_width=int(stroke_width * SS), stroke_fill=stroke_fill)


def _ow(u):
    """Độ dày viền mực: 4-6px theo cỡ."""
    return max(4, min(6, int(round(5 * u))))


def _dk(c, k=0.22):
    return tuple(int(c[i] * (1 - k) + (40 - 10 * (i == 2)) * k) for i in range(3))


def _lt(c, k=0.4):
    return tuple(int(c[i] * (1 - k) + 255 * k) for i in range(3))


def _ell(dr, x0, y0, x1, y1, fill, u=1.0, w=None):
    dr.ellipse([x0, y0, x1, y1], fill=fill, outline=OUT, width=w or _ow(u))


def _rect(dr, x0, y0, x1, y1, fill, u=1.0, r=0, w=None):
    if r:
        dr.rounded_rectangle([x0, y0, x1, y1], radius=r, fill=fill, outline=OUT, width=w or _ow(u))
    else:
        dr.rectangle([x0, y0, x1, y1], fill=fill, outline=OUT, width=w or _ow(u))


def _poly(dr, pts, fill, u=1.0, w=None):
    dr.polygon(pts, fill=fill)
    dr.line(list(pts) + [pts[0], pts[1]], fill=OUT, width=w or _ow(u), joint="curve")


def _round(dr, x0, y0, x1, y1, base, u, w=None, k=0.14):
    """Hình tròn/bầu dục có khối: nền tối, mảng sáng lệch lên trái để lại vành tối bên phải-dưới, viền mực."""
    w = w or _ow(u)
    dr.ellipse([x0, y0, x1, y1], fill=_dk(base, 0.2), outline=OUT, width=w)
    dr.ellipse([x0 + w, y0 + w, x1 - w - (x1 - x0) * k, y1 - w - (y1 - y0) * k], fill=base)


def _shine(dr, pts, u, col=(255, 255, 255), w=7):
    """Vệt sáng bóng loáng."""
    dr.line(pts, fill=col, width=max(3, w * u))


def _steam(dr, x, y, u, t, n=3):
    for k in range(n):
        ph = (t * 0.9 + k * 0.33) % 1.0
        xx = x + (k - 1) * 26 * u + 8 * u * math.sin(ph * 6)
        yy = y - ph * 90 * u
        a = 1 - ph
        c = (int(255 - 40 * (1 - a)), int(255 - 40 * (1 - a)), 255)
        dr.line([(xx - 5 * u, yy), (xx + 5 * u, yy - 22 * u), (xx - 5 * u, yy - 44 * u)], fill=c, width=max(4, 7 * u), joint="curve")


def umbrella(dr, x, y, u, t):  # (x, y) = chỗ cán ô chạm đầu
    cy = y - 128 * u
    R = 190 * u
    RY = 118 * u     # ô dẹt hơn nửa hình tròn: giống mái ô thật
    cols = ((236, 72, 72), (255, 208, 64))
    w = _ow(u)
    box_ = [x - R, cy - RY, x + R, cy + RY]
    for k in range(6):
        dr.pieslice(box_, 180 + k * 30, 210 + k * 30, fill=cols[k % 2], outline=OUT, width=w)
    for k in (4, 5):   # bóng bên phải
        dr.pieslice([x - R * 0.97, cy - RY * 0.97, x + R * 0.97, cy + RY * 0.97], 180 + k * 30 + 3, 208 + k * 30, fill=_dk(cols[k % 2], 0.18))
    # nan ô và vạt cong dưới mép
    for k in range(7):
        a = math.radians(180 + k * 30)
        dr.line([(x, cy), (x + R * math.cos(a) * 0.98, cy + RY * math.sin(a) * 0.98)], fill=OUT, width=max(3, w - 1))
    for k in range(6):
        a0, a1 = math.radians(180 + k * 30), math.radians(210 + k * 30)
        mx0, my0 = x + R * math.cos(a0), cy + RY * math.sin(a0)
        mx1, my1 = x + R * math.cos(a1), cy + RY * math.sin(a1)
        mx, my = (mx0 + mx1) / 2, (my0 + my1) / 2
        dr.ellipse([mx - 16 * u, my - 9 * u, mx + 16 * u, my + 9 * u], fill=cols[k % 2], outline=OUT, width=w)
    dr.arc([x - R * 0.74, cy - RY * 0.78, x + R * 0.74, cy + RY * 0.78], 196, 246, fill=(255, 255, 255), width=max(4, 7 * u))
    dr.line([(x, cy - RY), (x, cy - RY - 24 * u)], fill=OUT, width=max(5, 9 * u))
    dr.line([(x, cy), (x, y)], fill=OUT, width=max(5, 11 * u))
    dr.line([(x, cy), (x, y)], fill=(150, 108, 70), width=max(2, 4 * u))


def box(dr, x, y, u, t, gift=False, open_=False):
    body, top = ((238, 84, 96), (206, 56, 72)) if gift else ((214, 158, 92), (178, 124, 66))
    w = _ow(u)
    shade = _dk(body, 0.2)
    _rect(dr, x - 85 * u, y - 100 * u, x + 85 * u, y, body, u)
    dr.rectangle([x + 44 * u, y - 96 * u, x + 82 * u, y - 4 * u], fill=shade)    # bóng bên phải
    dr.line([(x - 70 * u, y - 82 * u), (x - 70 * u, y - 30 * u)], fill=_lt(body, 0.5), width=max(3, 7 * u))
    if open_:  # nắp bật lên nghiêng sang bên, thấy lòng hộp tối
        dr.polygon([(x - 85 * u, y - 100 * u), (x - 60 * u, y - 122 * u), (x + 110 * u, y - 122 * u), (x + 85 * u, y - 100 * u)], fill=(58, 40, 48))
        dr.line([(x - 85 * u, y - 100 * u), (x - 60 * u, y - 122 * u), (x + 110 * u, y - 122 * u), (x + 85 * u, y - 100 * u), (x - 85 * u, y - 100 * u)], fill=OUT, width=w, joint="curve")
        if gift:
            dr.rectangle([x - 12 * u, y - 100 * u, x + 12 * u, y - 2 * u], fill=(255, 226, 84), outline=OUT, width=max(3, w - 1))
        _poly(dr, [(x + 70 * u, y - 125 * u), (x + 150 * u, y - 205 * u), (x + 185 * u, y - 180 * u), (x + 105 * u, y - 100 * u)], top, u)
        return
    _poly(dr, [(x - 85 * u, y - 100 * u), (x - 60 * u, y - 128 * u), (x + 110 * u, y - 128 * u), (x + 85 * u, y - 100 * u)], top, u)
    dr.line([(x - 40 * u, y - 116 * u), (x + 60 * u, y - 116 * u)], fill=_lt(top, 0.45), width=max(3, 6 * u))
    if gift:
        dr.rectangle([x - 12 * u, y - 100 * u, x + 12 * u, y - 2 * u], fill=(255, 226, 84), outline=OUT, width=max(3, w - 1))
        dr.rectangle([x - 83 * u, y - 62 * u, x + 83 * u, y - 38 * u], fill=(255, 226, 84), outline=OUT, width=max(3, w - 1))
        dr.rectangle([x - 12 * u, y - 62 * u, x + 12 * u, y - 38 * u], fill=(255, 190, 50))
        dr.polygon([(x - 3 * u, y - 126 * u), (x - 40 * u, y - 134 * u), (x - 12 * u, y - 112 * u)], fill=(255, 226, 84))
        _ell(dr, x - 48 * u, y - 158 * u, x - 2 * u, y - 118 * u, (255, 226, 84), u)
        _ell(dr, x + 2 * u, y - 158 * u, x + 48 * u, y - 118 * u, (255, 226, 84), u)
        _ell(dr, x - 14 * u, y - 140 * u, x + 14 * u, y - 114 * u, (255, 190, 50), u)
    else:
        dr.rectangle([x - 16 * u, y - 100 * u, x + 16 * u, y - 2 * u], fill=(240, 220, 168), outline=OUT, width=max(3, w - 1))
        dr.line([(x - 60 * u, y - 70 * u), (x - 34 * u, y - 70 * u)], fill=(150, 100, 50), width=max(3, 6 * u))
        dr.line([(x + 34 * u, y - 70 * u), (x + 60 * u, y - 70 * u)], fill=(150, 100, 50), width=max(3, 6 * u))


def fish(dr, x, y, u, t):
    wag = 12 * u * math.sin(t * 9)
    orange, belly = (255, 150, 62), (255, 226, 188)
    _poly(dr, [(x + 42 * u, y - 60 * u), (x + 106 * u, y - 106 * u + wag), (x + 94 * u, y - 60 * u), (x + 106 * u, y - 16 * u - wag)], (255, 120, 50), u)
    _poly(dr, [(x - 20 * u, y - 100 * u), (x + 10 * u, y - 128 * u), (x + 36 * u, y - 98 * u)], (255, 120, 50), u)   # vây lưng
    _ell(dr, x - 90 * u, y - 108 * u, x + 64 * u, y - 14 * u, orange, u)
    dr.pieslice([x - 86 * u, y - 70 * u, x + 60 * u, y - 18 * u], 5, 175, fill=belly)
    dr.arc([x - 90 * u, y - 108 * u, x + 64 * u, y - 14 * u], 20, 160, fill=OUT, width=_ow(u))
    for k in range(3):   # sọc thân
        dr.arc([x - 40 * u + k * 26 * u, y - 100 * u, x + 4 * u + k * 26 * u, y - 24 * u], 280, 80, fill=(224, 100, 40), width=max(3, 6 * u))
    _ell(dr, x - 76 * u, y - 88 * u, x - 46 * u, y - 58 * u, (255, 255, 255), u, w=max(3, _ow(u) - 1))
    dr.ellipse([x - 66 * u, y - 80 * u, x - 52 * u, y - 64 * u], fill=OUT)
    dr.ellipse([x - 62 * u, y - 77 * u, x - 58 * u, y - 72 * u], fill=(255, 255, 255))
    dr.line([(x - 90 * u, y - 52 * u), (x - 76 * u, y - 46 * u)], fill=OUT, width=max(3, 5 * u))
    _shine(dr, [(x - 30 * u, y - 96 * u), (x + 20 * u, y - 100 * u)], u, w=6)


def money(dr, x, y, u, t):
    green = (98, 192, 118)
    _rect(dr, x - 90 * u, y - 104 * u, x + 90 * u, y, green, u, r=int(10 * u))
    dr.rounded_rectangle([x - 76 * u, y - 90 * u, x + 76 * u, y - 14 * u], radius=int(6 * u), outline=(214, 246, 206), width=max(2, 4 * u))
    _ell(dr, x - 32 * u, y - 84 * u, x + 32 * u, y - 20 * u, (206, 240, 190), u, w=max(3, _ow(u) - 1))
    dr.line([(x, y - 72 * u), (x, y - 32 * u)], fill=(60, 140, 85), width=max(3, 7 * u))
    dr.arc([x - 14 * u, y - 70 * u, x + 14 * u, y - 52 * u], 120, 400, fill=(60, 140, 85), width=max(3, 7 * u))
    dr.arc([x - 14 * u, y - 52 * u, x + 14 * u, y - 34 * u], 300, 220 + 360, fill=(60, 140, 85), width=max(3, 7 * u))
    for sx in (-1, 1):
        dr.ellipse([x + sx * 60 * u - 9 * u, y - 62 * u, x + sx * 60 * u + 9 * u, y - 42 * u], fill=(60, 140, 85))
    # đồng xu vàng nằm cạnh
    _ell(dr, x + 62 * u, y - 44 * u, x + 124 * u, y + 2 * u, (255, 214, 70), u)
    dr.ellipse([x + 76 * u, y - 36 * u, x + 110 * u, y - 8 * u], outline=(214, 160, 30), width=max(2, 4 * u))


def phone(dr, x, y, u, t):
    _rect(dr, x - 56 * u, y - 176 * u, x + 56 * u, y, (44, 50, 70), u, r=int(20 * u))
    _rect(dr, x - 44 * u, y - 150 * u, x + 44 * u, y - 22 * u, (232, 244, 255), u, r=int(6 * u), w=3)
    dr.rounded_rectangle([x - 14 * u, y - 168 * u, x + 14 * u, y - 160 * u], radius=int(4 * u), fill=(20, 22, 32))
    _rect(dr, x - 38 * u, y - 138 * u, x + 12 * u, y - 108 * u, (110, 170, 255), u, r=int(10 * u), w=3)
    _rect(dr, x - 12 * u, y - 100 * u, x + 38 * u, y - 70 * u, (126, 220, 150), u, r=int(10 * u), w=3)
    blink = 0.5 + 0.5 * math.sin(t * 6)
    _ell(dr, x - 8 * u, y - 62 * u, x + 8 * u, y - 46 * u, (int(110 + 100 * blink), 170, 255), u, w=3)
    dr.polygon([(x - 44 * u, y - 28 * u), (x - 22 * u, y - 94 * u), (x - 8 * u, y - 94 * u), (x - 30 * u, y - 28 * u)], fill=(250, 253, 255))   # vệt phản chiếu


def noodle(dr, x, y, u, t):
    _steam(dr, x, y - 120 * u, u, t)
    w = _ow(u)
    # que đũa
    dr.line([(x + 20 * u, y - 112 * u), (x + 112 * u, y - 184 * u)], fill=OUT, width=max(7, 12 * u))
    dr.line([(x + 40 * u, y - 112 * u), (x + 130 * u, y - 170 * u)], fill=OUT, width=max(7, 12 * u))
    dr.line([(x + 20 * u, y - 112 * u), (x + 112 * u, y - 184 * u)], fill=(214, 160, 96), width=max(3, 5 * u))
    dr.line([(x + 40 * u, y - 112 * u), (x + 130 * u, y - 170 * u)], fill=(214, 160, 96), width=max(3, 5 * u))
    # sợi mì nhô lên khỏi bát
    for k in range(5):
        xx = x - 62 * u + k * 31 * u
        dr.line([(xx, y - 70 * u), (xx - 12 * u, y - 92 * u), (xx + 12 * u, y - 112 * u), (xx, y - 128 * u)], fill=OUT, width=max(7, 12 * u), joint="curve")
        dr.line([(xx, y - 70 * u), (xx - 12 * u, y - 92 * u), (xx + 12 * u, y - 112 * u), (xx, y - 128 * u)], fill=(255, 226, 124), width=max(3, 6 * u), joint="curve")
    # bát
    dr.pieslice([x - 100 * u, y - 150 * u, x + 100 * u, y + 56 * u], 0, 180, fill=(236, 84, 70), outline=OUT, width=w)
    dr.pieslice([x - 96 * u, y - 146 * u, x + 96 * u, y + 52 * u], 100, 178, fill=_dk((236, 84, 70), 0.16))
    dr.arc([x - 78 * u, y - 112 * u, x + 78 * u, y + 30 * u], 190, 240, fill=_lt((236, 84, 70), 0.5), width=max(3, 7 * u))
    dr.rectangle([x - 100 * u, y - 82 * u, x + 100 * u, y - 70 * u], fill=(255, 244, 214))
    dr.ellipse([x - 100 * u, y - 90 * u, x + 100 * u, y - 52 * u], fill=(255, 244, 214), outline=OUT, width=w)
    dr.ellipse([x - 86 * u, y - 84 * u, x + 86 * u, y - 60 * u], fill=(250, 190, 110))
    dr.ellipse([x - 40 * u, y - 80 * u, x - 2 * u, y - 64 * u], fill=(255, 250, 236), outline=OUT, width=max(2, w - 2))   # lòng trắng trứng
    dr.ellipse([x - 28 * u, y - 77 * u, x - 14 * u, y - 67 * u], fill=(255, 190, 40))
    for gx in (20, 46, 64):
        dr.ellipse([x + gx * u - 5 * u, y - 80 * u, x + gx * u + 5 * u, y - 70 * u], fill=(90, 190, 90))


def carrot(dr, x, y, u, t):
    w = _ow(u)
    for dx, dy in ((-30, -50), (0, -66), (30, -50)):   # lá
        dr.line([(x, y - 134 * u), (x + dx * u, y - 134 * u + dy * u)], fill=OUT, width=max(10, 17 * u))
        dr.line([(x, y - 134 * u), (x + dx * u, y - 134 * u + dy * u)], fill=(88, 196, 88), width=max(5, 9 * u))
    _poly(dr, [(x - 40 * u, y - 142 * u), (x + 40 * u, y - 142 * u), (x + 12 * u, y - 14 * u), (x, y), (x - 12 * u, y - 14 * u)], (255, 142, 42), u)
    dr.polygon([(x + 14 * u, y - 138 * u), (x + 36 * u, y - 138 * u), (x + 10 * u, y - 16 * u), (x + 2 * u, y - 6 * u)], fill=(232, 112, 26))
    for k in range(4):
        yy = y - 112 * u + k * 26 * u
        dr.line([(x - 22 * u + k * 5 * u, yy), (x - 4 * u + k * 3 * u, yy)], fill=(214, 100, 20), width=max(3, 5 * u))
    _shine(dr, [(x - 28 * u, y - 128 * u), (x - 18 * u, y - 84 * u)], u, w=6)


def paper(dr, x, y, u, t, label=""):
    w = _ow(u)
    _poly(dr, [(x - 72 * u, y - 180 * u), (x + 46 * u, y - 180 * u), (x + 72 * u, y - 154 * u), (x + 72 * u, y), (x - 72 * u, y)], (255, 255, 255), u)
    dr.polygon([(x + 46 * u, y - 180 * u), (x + 46 * u, y - 154 * u), (x + 72 * u, y - 154 * u)], fill=(214, 222, 236), outline=OUT)
    dr.line([(x + 46 * u, y - 180 * u), (x + 46 * u, y - 154 * u), (x + 72 * u, y - 154 * u)], fill=OUT, width=max(3, w - 1))
    for k in range(5):
        dr.line([(x - 52 * u, y - 148 * u + k * 22 * u), (x + (18 if k else 20) * u, y - 148 * u + k * 22 * u)], fill=(176, 186, 206), width=max(3, 5 * u))
    if label:
        from stick import font
        f = font(int(86 * u * getattr(dr, "ss", 1)))
        if f:
            dr.text((x, y - 66 * u), label, font=f, fill=(228, 44, 56), anchor="mm", stroke_width=5 * u, stroke_fill=(255, 255, 255))
    else:
        dr.ellipse([x + 6 * u, y - 80 * u, x + 54 * u, y - 32 * u], outline=(228, 44, 56), width=max(3, 6 * u))


def trophy(dr, x, y, u, t):
    gold, dk = (255, 208, 52), (214, 152, 22)
    w = _ow(u)
    for sx in (-1, 1):   # quai cúp
        dr.arc([x + sx * 56 * u - 40 * u, y - 170 * u, x + sx * 56 * u + 40 * u, y - 96 * u], 90 if sx < 0 else 270, 270 if sx < 0 else 90, fill=OUT, width=max(12, 19 * u))
        dr.arc([x + sx * 56 * u - 40 * u, y - 170 * u, x + sx * 56 * u + 40 * u, y - 96 * u], 90 if sx < 0 else 270, 270 if sx < 0 else 90, fill=dk, width=max(5, 9 * u))
    _poly(dr, [(x - 60 * u, y - 184 * u), (x + 60 * u, y - 184 * u), (x + 46 * u, y - 100 * u), (x + 20 * u, y - 72 * u), (x - 20 * u, y - 72 * u), (x - 46 * u, y - 100 * u)], gold, u)
    dr.polygon([(x + 26 * u, y - 180 * u), (x + 56 * u, y - 180 * u), (x + 42 * u, y - 100 * u), (x + 18 * u, y - 76 * u), (x + 14 * u, y - 76 * u)], fill=dk)
    _shine(dr, [(x - 40 * u, y - 168 * u), (x - 32 * u, y - 114 * u)], u, w=8)
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = 20 * u if i % 2 == 0 else 9 * u
        pts.append((x + math.cos(a) * rr, y - 134 * u + math.sin(a) * rr))
    dr.polygon(pts, fill=(255, 250, 200))
    _rect(dr, x - 12 * u, y - 74 * u, x + 12 * u, y - 38 * u, dk, u)
    _rect(dr, x - 56 * u, y - 40 * u, x + 56 * u, y, (120, 90, 70), u, r=int(6 * u))
    dr.rectangle([x - 30 * u, y - 28 * u, x + 30 * u, y - 12 * u], fill=gold)


def clock(dr, x, y, u, t):
    shake = 6 * math.sin(t * 38) * u
    w = _ow(u)
    for sx in (-1, 1):   # chuông trên đầu
        dr.pieslice([x + sx * 48 * u - 32 * u + shake, y - 224 * u, x + sx * 48 * u + 32 * u + shake, y - 160 * u], 180, 360, fill=(255, 216, 70), outline=OUT, width=w)
    dr.line([(x + shake, y - 214 * u), (x + shake, y - 196 * u)], fill=OUT, width=max(5, 8 * u))
    for sx in (-1, 1):   # chân
        dr.line([(x + sx * 62 * u, y - 52 * u), (x + sx * 88 * u, y)], fill=OUT, width=max(6, 11 * u))
    _ell(dr, x - 80 * u + shake, y - 196 * u, x + 80 * u + shake, y - 36 * u, (236, 72, 72), u)
    dr.pieslice([x - 76 * u + shake, y - 192 * u, x + 76 * u + shake, y - 40 * u], 300, 120, fill=_dk((236, 72, 72), 0.14))
    _ell(dr, x - 58 * u + shake, y - 174 * u, x + 58 * u + shake, y - 58 * u, (255, 252, 244), u, w=max(3, w - 1))
    for k in range(12):
        a = k / 12 * math.tau
        r0, r1 = (44 if k % 3 == 0 else 48) * u, 54 * u
        dr.line([(x + shake + math.sin(a) * r0, y - 116 * u - math.cos(a) * r0), (x + shake + math.sin(a) * r1, y - 116 * u - math.cos(a) * r1)], fill=OUT, width=max(3, (5 if k % 3 == 0 else 3) * u))
    dr.line([(x + shake, y - 116 * u), (x + shake, y - 154 * u)], fill=OUT, width=max(5, 8 * u))
    dr.line([(x + shake, y - 116 * u), (x + 30 * u + shake, y - 100 * u)], fill=OUT, width=max(5, 8 * u))
    dr.ellipse([x - 7 * u + shake, y - 123 * u, x + 7 * u + shake, y - 109 * u], fill=(236, 72, 72), outline=OUT, width=max(2, 3 * u))
    _shine(dr, [(x - 66 * u + shake, y - 150 * u), (x - 52 * u + shake, y - 176 * u)], u, w=8)


def fridge(dr, x, y, u, t, open_=False):
    w = _ow(u)
    body = (234, 240, 248)
    _rect(dr, x - 122 * u, y - 444 * u, x + 122 * u, y, body, u, r=int(16 * u))
    dr.rounded_rectangle([x + 70 * u, y - 438 * u, x + 118 * u, y - 6 * u], radius=int(12 * u), fill=_dk(body, 0.1))
    dr.line([(x - 122 * u, y - 274 * u), (x + 122 * u, y - 274 * u)], fill=OUT, width=w)
    for yy0, yy1 in ((y - 400 * u, y - 312 * u), (y - 236 * u, y - 130 * u)):
        _rect(dr, x + 84 * u, yy0, x + 100 * u, yy1, (150, 160, 176), u, r=int(7 * u), w=max(3, w - 1))
    _shine(dr, [(x - 100 * u, y - 410 * u), (x - 100 * u, y - 330 * u)], u, w=9)
    for fx, fy, c in ((-60, -380, (240, 90, 100)), (-20, -350, (255, 210, 70)), (-70, -318, (90, 170, 235))):   # nam châm + giấy nhớ
        dr.rectangle([x + fx * u - 16 * u, y + fy * u - 14 * u, x + fx * u + 16 * u, y + fy * u + 14 * u], fill=c, outline=OUT, width=max(3, w - 2))
    dr.rectangle([x - 130 * u, y - 4 * u, x + 130 * u, y + 2 * u], fill=OUT)
    if open_:
        dr.rectangle([x - 100 * u, y - 256 * u, x + 66 * u, y - 18 * u], fill=(255, 246, 196), outline=OUT, width=w)
        for yy in (y - 176 * u, y - 100 * u):
            dr.line([(x - 100 * u, yy), (x + 66 * u, yy)], fill=(190, 180, 140), width=max(3, 6 * u))
        _ell(dr, x - 84 * u, y - 226 * u, x - 36 * u, y - 180 * u, (236, 70, 70), u, w=max(3, w - 1))
        _rect(dr, x - 14 * u, y - 236 * u, x + 40 * u, y - 180 * u, (250, 250, 255), u, r=int(5 * u), w=max(3, w - 1))
        _ell(dr, x - 84 * u, y - 150 * u, x - 40 * u, y - 104 * u, (255, 190, 60), u, w=max(3, w - 1))
        _rect(dr, x - 20 * u, y - 160 * u, x + 36 * u, y - 104 * u, (110, 190, 130), u, r=int(6 * u), w=max(3, w - 1))


def bed(dr, x, y, u, t):
    w = _ow(u)
    _rect(dr, x - 238 * u, y - 168 * u, x - 206 * u, y, (140, 90, 54), u)                   # đầu giường
    _rect(dr, x + 206 * u, y - 100 * u, x + 238 * u, y, (140, 90, 54), u)                   # đuôi giường
    _rect(dr, x - 232 * u, y - 80 * u, x + 232 * u, y - 14 * u, (168, 112, 66), u)            # khung giường
    for sx in (-206, 196):
        _rect(dr, x + sx * u, y - 16 * u, x + (sx + 26) * u, y, (112, 72, 44), u, w=max(3, w - 1))
    _rect(dr, x - 214 * u, y - 134 * u, x + 214 * u, y - 70 * u, (250, 248, 252), u, r=int(16 * u))   # nệm
    _rect(dr, x - 206 * u, y - 176 * u, x - 90 * u, y - 122 * u, (255, 246, 218), u, r=int(24 * u))   # gối
    dr.arc([x - 190 * u, y - 168 * u, x - 112 * u, y - 134 * u], 200, 340, fill=(232, 214, 176), width=max(3, 5 * u))
    _rect(dr, x - 76 * u, y - 148 * u, x + 214 * u, y - 70 * u, (104, 156, 236), u, r=int(18 * u))    # chăn
    dr.rectangle([x - 70 * u, y - 116 * u, x + 208 * u, y - 100 * u], fill=(252, 220, 100))
    for k in range(4):
        dr.line([(x - 40 * u + k * 70 * u, y - 140 * u), (x - 40 * u + k * 70 * u, y - 78 * u)], fill=_dk((104, 156, 236), 0.15), width=max(3, 5 * u))
    _shine(dr, [(x - 56 * u, y - 134 * u), (x + 10 * u, y - 134 * u)], u, w=7, col=(190, 214, 250))


def window(dr, x, y, u, t):
    w = _ow(u)
    _rect(dr, x - 156 * u, y - 336 * u, x + 156 * u, y, (252, 250, 244), u, r=int(6 * u))
    dr.rectangle([x - 136 * u, y - 316 * u, x + 136 * u, y - 20 * u], fill=(146, 208, 248), outline=OUT, width=w)
    dr.rectangle([x - 134 * u, y - 170 * u, x + 134 * u, y - 22 * u], fill=(176, 224, 150))
    dr.pieslice([x - 130 * u, y - 210 * u, x + 10 * u, y - 100 * u], 180, 360, fill=(130, 200, 140))
    dr.ellipse([x + 60 * u, y - 296 * u, x + 112 * u, y - 244 * u], fill=(255, 230, 100))
    dr.ellipse([x - 100 * u, y - 280 * u, x - 20 * u, y - 240 * u], fill=(255, 255, 255))
    dr.ellipse([x - 70 * u, y - 296 * u, x + 4 * u, y - 246 * u], fill=(255, 255, 255))
    dr.polygon([(x - 124 * u, y - 24 * u), (x - 60 * u, y - 312 * u), (x - 36 * u, y - 312 * u), (x - 100 * u, y - 24 * u)], fill=(214, 240, 252))
    dr.line([(x, y - 316 * u), (x, y - 20 * u)], fill=OUT, width=max(6, 9 * u))
    dr.line([(x - 136 * u, y - 168 * u), (x + 136 * u, y - 168 * u)], fill=OUT, width=max(6, 9 * u))
    _rect(dr, x - 176 * u, y - 14 * u, x + 176 * u, y + 12 * u, (246, 240, 230), u, r=int(5 * u))
    _rect(dr, x - 170 * u, y - 352 * u, x + 170 * u, y - 330 * u, (150, 104, 70), u, r=int(8 * u))
    for sx in (-1, 1):
        _poly(dr, [(x + sx * 136 * u, y - 334 * u), (x + sx * 182 * u, y - 334 * u), (x + sx * 196 * u, y - 10 * u), (x + sx * 136 * u, y - 10 * u)], (236, 96, 104), u)
        dr.line([(x + sx * 156 * u, y - 326 * u), (x + sx * 164 * u, y - 18 * u)], fill=_dk((236, 96, 104), 0.25), width=max(3, 6 * u))


def dumbbell(dr, x, y, u, t):
    dr.line([(x - 96 * u, y - 62 * u), (x + 96 * u, y - 62 * u)], fill=OUT, width=max(14, 24 * u))
    dr.line([(x - 96 * u, y - 62 * u), (x + 96 * u, y - 62 * u)], fill=(150, 156, 172), width=max(6, 12 * u))
    for sx in (-1, 1):
        _rect(dr, x + sx * 90 * u - 26 * u, y - 130 * u, x + sx * 90 * u + 26 * u, y, (72, 78, 98), u, r=int(10 * u))
        _rect(dr, x + sx * 130 * u - 14 * u, y - 104 * u, x + sx * 130 * u + 14 * u, y - 22 * u, (96, 102, 124), u, r=int(8 * u))
        _shine(dr, [(x + sx * 90 * u - 12 * u, y - 112 * u), (x + sx * 90 * u - 12 * u, y - 70 * u)], u, w=6, col=(170, 176, 196))
    for sx in (-1, 1):
        dr.rectangle([x + sx * 90 * u - 6 * u, y - 32 * u, x + sx * 90 * u + 6 * u, y - 14 * u], fill=(250, 214, 80))


def apple(dr, x, y, u, t):
    red = (236, 62, 62)
    dr.line([(x, y - 116 * u), (x + 10 * u, y - 156 * u)], fill=OUT, width=max(9, 14 * u))
    dr.line([(x, y - 116 * u), (x + 10 * u, y - 156 * u)], fill=(122, 80, 46), width=max(4, 6 * u))
    _poly(dr, [(x + 10 * u, y - 142 * u), (x + 64 * u, y - 170 * u), (x + 48 * u, y - 122 * u)], (96, 200, 96), u)
    dr.line([(x + 14 * u, y - 140 * u), (x + 46 * u, y - 150 * u)], fill=(60, 150, 70), width=max(3, 4 * u))
    w = _ow(u)
    for sx in (-1, 1):    # hai thùy táo, có khe lõm ở đỉnh
        _round(dr, x + sx * 30 * u - 40 * u, y - 132 * u, x + sx * 30 * u + 40 * u, y - 2 * u, red, u)
    dr.ellipse([x - 66 * u, y - 126 * u, x + 66 * u, y - 8 * u], fill=_dk(red, 0.2))
    dr.ellipse([x - 66 * u + w, y - 126 * u + w, x + 56 * u, y - 18 * u], fill=red)
    _shine(dr, [(x - 46 * u, y - 98 * u), (x - 46 * u, y - 62 * u)], u, w=9)


def cup(dr, x, y, u, t):
    _steam(dr, x, y - 168 * u, u, t, n=2)
    w = _ow(u)
    dr.line([(x + 8 * u, y - 150 * u), (x + 34 * u, y - 206 * u)], fill=OUT, width=max(9, 15 * u))     # ống hút
    dr.line([(x + 8 * u, y - 150 * u), (x + 34 * u, y - 206 * u)], fill=(255, 120, 150), width=max(4, 7 * u))
    _poly(dr, [(x - 62 * u, y - 134 * u), (x + 62 * u, y - 134 * u), (x + 46 * u, y), (x - 46 * u, y)], (252, 252, 255), u)
    dr.polygon([(x - 54 * u, y - 108 * u), (x + 54 * u, y - 108 * u), (x + 43 * u, y - 8 * u), (x - 43 * u, y - 8 * u)], fill=(196, 140, 96))
    dr.polygon([(x - 54 * u, y - 108 * u), (x + 54 * u, y - 108 * u), (x + 50 * u, y - 74 * u), (x - 50 * u, y - 74 * u)], fill=(226, 186, 142))
    for bx, by in ((-26, -22), (-6, -16), (16, -24), (32, -14), (-12, -34)):   # trân châu
        dr.ellipse([x + bx * u - 8 * u, y + by * u - 8 * u, x + bx * u + 8 * u, y + by * u + 8 * u], fill=(70, 46, 40))
    _rect(dr, x - 66 * u, y - 150 * u, x + 66 * u, y - 130 * u, (240, 240, 250), u, r=int(8 * u))
    dr.polygon([(x - 46 * u, y - 84 * u), (x + 46 * u, y - 84 * u), (x + 40 * u, y - 52 * u), (x - 40 * u, y - 52 * u)], fill=(255, 150, 90))
    _shine(dr, [(x - 48 * u, y - 122 * u), (x - 40 * u, y - 90 * u)], u, w=7)


def candy(dr, x, y, u, t):
    for sx in (-1, 1):
        _poly(dr, [(x + sx * 46 * u, y - 60 * u), (x + sx * 106 * u, y - 104 * u), (x + sx * 96 * u, y - 60 * u), (x + sx * 106 * u, y - 16 * u)], (255, 220, 84), u)
    _ell(dr, x - 66 * u, y - 116 * u, x + 66 * u, y - 4 * u, (255, 108, 160), u)
    for k in range(3):   # xoắn kẹo
        dr.arc([x - 52 * u + k * 6 * u, y - 100 * u, x + 8 * u + k * 22 * u, y - 18 * u], 250, 110 + 360, fill=(255, 240, 246), width=max(3, 7 * u))
    _shine(dr, [(x - 44 * u, y - 84 * u), (x - 28 * u, y - 100 * u)], u, w=8)


def piggy(dr, x, y, u, t):
    pink, pk2 = (252, 152, 180), (236, 118, 152)
    for sx in (-1, 1):
        _rect(dr, x + sx * 52 * u - 17 * u, y - 36 * u, x + sx * 52 * u + 17 * u, y, pk2, u, r=int(6 * u))
    _poly(dr, [(x - 4 * u, y - 138 * u), (x + 26 * u, y - 180 * u), (x + 46 * u, y - 134 * u)], pk2, u)
    _poly(dr, [(x - 88 * u, y - 110 * u), (x - 118 * u, y - 96 * u), (x - 108 * u, y - 66 * u), (x - 86 * u, y - 78 * u)], pk2, u)   # đuôi
    _ell(dr, x - 96 * u, y - 146 * u, x + 92 * u, y - 24 * u, pink, u)
    dr.pieslice([x - 92 * u, y - 142 * u, x + 88 * u, y - 28 * u], 20, 160, fill=_dk(pink, 0.1))
    _ell(dr, x + 58 * u, y - 112 * u, x + 116 * u, y - 62 * u, pk2, u)
    for dx in (78, 98):
        dr.ellipse([x + dx * u - 4 * u, y - 94 * u, x + dx * u + 4 * u, y - 80 * u], fill=OUT)
    dr.ellipse([x + 32 * u - 8 * u, y - 116 * u, x + 32 * u + 8 * u, y - 100 * u], fill=OUT)
    dr.ellipse([x + 34 * u - 3 * u, y - 113 * u, x + 34 * u, y - 108 * u], fill=(255, 255, 255))
    dr.line([(x - 34 * u, y - 128 * u), (x + 6 * u, y - 130 * u)], fill=OUT, width=max(6, 10 * u))   # khe bỏ tiền
    _shine(dr, [(x - 70 * u, y - 112 * u), (x - 54 * u, y - 126 * u)], u, w=8)


def egg(dr, x, y, u, t):
    for dx, dy in ((-50, 0), (30, 8)):
        cx, cy = x + dx * u, y + dy * u
        _round(dr, cx - 40 * u, cy - 108 * u, cx + 40 * u, cy, (252, 244, 226), u, k=0.16)
        _shine(dr, [(cx - 22 * u, cy - 78 * u), (cx - 22 * u, cy - 50 * u)], u, w=7)


def lemon(dr, x, y, u, t):
    yel = (255, 232, 66)
    _poly(dr, [(x - 6 * u, y - 104 * u), (x + 40 * u, y - 140 * u), (x + 34 * u, y - 100 * u)], (96, 200, 96), u)   # lá
    _poly(dr, [(x - 100 * u, y - 60 * u), (x - 60 * u, y - 78 * u), (x - 60 * u, y - 38 * u)], yel, u)
    _poly(dr, [(x + 100 * u, y - 60 * u), (x + 60 * u, y - 78 * u), (x + 60 * u, y - 38 * u)], yel, u)
    _round(dr, x - 74 * u, y - 114 * u, x + 74 * u, y - 4 * u, yel, u)
    for k in range(5):
        dr.ellipse([x - 30 * u + k * 14 * u, y - 70 * u + (k % 2) * 20 * u, x - 25 * u + k * 14 * u, y - 65 * u + (k % 2) * 20 * u], fill=(226, 196, 40))
    _shine(dr, [(x - 48 * u, y - 82 * u), (x - 26 * u, y - 98 * u)], u, w=9)


def controller(dr, x, y, u, t):
    body = (96, 104, 128)
    _rect(dr, x - 108 * u, y - 94 * u, x + 108 * u, y, body, u, r=int(40 * u))
    dr.pieslice([x - 104 * u, y - 90 * u, x + 104 * u, y - 4 * u], 20, 160, fill=_dk(body, 0.2))
    dr.rounded_rectangle([x - 76 * u, y - 60 * u, x - 28 * u, y - 44 * u], radius=int(4 * u), fill=(36, 38, 50))
    dr.rounded_rectangle([x - 60 * u, y - 76 * u, x - 44 * u, y - 28 * u], radius=int(4 * u), fill=(36, 38, 50))
    for dx, dy, c in ((46, -66, (240, 84, 84)), (72, -48, (255, 218, 70)), (46, -30, (92, 204, 124)), (20, -48, (96, 154, 248))):
        _ell(dr, x + dx * u - 11 * u, y + dy * u - 11 * u, x + dx * u + 11 * u, y + dy * u + 11 * u, c, u, w=max(3, _ow(u) - 2))
    _shine(dr, [(x - 86 * u, y - 80 * u), (x - 50 * u, y - 86 * u)], u, w=7, col=(190, 196, 216))


def stone(dr, x, y, u, t):
    g = (152, 158, 170)
    _poly(dr, [(x - 78 * u, y), (x - 62 * u, y - 56 * u), (x - 20 * u, y - 88 * u), (x + 36 * u, y - 78 * u), (x + 72 * u, y - 40 * u), (x + 84 * u, y)], g, u)
    dr.polygon([(x + 36 * u, y - 74 * u), (x + 68 * u, y - 40 * u), (x + 80 * u, y - 4 * u), (x + 20 * u, y - 4 * u)], fill=_dk(g, 0.2))
    dr.line([(x - 26 * u, y - 80 * u), (x - 12 * u, y - 44 * u), (x - 30 * u, y - 24 * u)], fill=(100, 106, 120), width=max(3, 5 * u))
    _shine(dr, [(x - 54 * u, y - 52 * u), (x - 36 * u, y - 72 * u)], u, w=8, col=(206, 212, 224))
    for mx in (-60, -44, -28):
        dr.ellipse([x + mx * u - 7 * u, y - 14 * u, x + mx * u + 7 * u, y - 2 * u], fill=(104, 176, 96))


def basket(dr, x, y, u, t):
    for dx, c in ((-40, (92, 190, 92)), (0, (116, 206, 100)), (40, (80, 176, 86))):   # rau
        _poly(dr, [(x + dx * u, y - 160 * u), (x + dx * u - 28 * u, y - 82 * u), (x + dx * u + 28 * u, y - 82 * u)], c, u)
        dr.line([(x + dx * u, y - 150 * u), (x + dx * u, y - 90 * u)], fill=_dk(c, 0.3), width=max(3, 5 * u))
    _ell(dr, x - 20 * u, y - 112 * u, x + 36 * u, y - 70 * u, (236, 70, 70), u, w=max(3, _ow(u) - 1))
    _poly(dr, [(x - 88 * u, y - 98 * u), (x + 88 * u, y - 98 * u), (x + 66 * u, y), (x - 66 * u, y)], (206, 152, 90), u)
    dr.polygon([(x + 30 * u, y - 94 * u), (x + 84 * u, y - 94 * u), (x + 62 * u, y - 4 * u), (x + 24 * u, y - 4 * u)], fill=_dk((206, 152, 90), 0.2))
    for k in range(3):
        dr.line([(x - 74 * u + k * 6 * u, y - 72 * u + k * 22 * u), (x + 74 * u - k * 6 * u, y - 72 * u + k * 22 * u)], fill=(150, 102, 58), width=max(3, 5 * u))
    for k in range(-2, 3):
        dr.line([(x + k * 26 * u, y - 96 * u), (x + k * 20 * u, y - 4 * u)], fill=(150, 102, 58), width=max(3, 4 * u))
    _rect(dr, x - 94 * u, y - 110 * u, x + 94 * u, y - 92 * u, (222, 170, 104), u, r=int(8 * u))


def ball(dr, x, y, u, t):
    r = 72 * u
    cy = y - r
    _round(dr, x - r, cy - r, x + r, cy + r, (252, 252, 252), u, k=0.1)
    ink = (46, 48, 62)

    def pent(cx, cy2, rr, rot):
        return [(cx + math.cos(rot + i * 2 * math.pi / 5) * rr, cy2 + math.sin(rot + i * 2 * math.pi / 5) * rr) for i in range(5)]
    dr.polygon(pent(x, cy, r * 0.3, -math.pi / 2), fill=ink)
    for i in range(5):
        a = -math.pi / 2 + i * 2 * math.pi / 5
        dr.line([(x + math.cos(a) * r * 0.3, cy + math.sin(a) * r * 0.3), (x + math.cos(a) * r * 0.56, cy + math.sin(a) * r * 0.56)], fill=ink, width=max(3, 5 * u))
        dr.polygon(pent(x + math.cos(a + 0.0) * r * 0.74, cy + math.sin(a) * r * 0.74, r * 0.17, a + math.pi), fill=ink)
    _shine(dr, [(x - r * 0.64, cy - r * 0.26), (x - r * 0.42, cy - r * 0.6)], u, w=9)


def bus(dr, x, y, u, t):
    bob = 3 * u * math.sin(t * 14)
    w = _ow(u)
    yel = (255, 204, 48)
    _rect(dr, x - 306 * u, y - 254 * u + bob, x + 306 * u, y - 36 * u + bob, yel, u, r=int(38 * u))
    dr.rounded_rectangle([x - 300 * u, y - 104 * u + bob, x + 300 * u, y - 42 * u + bob], radius=int(24 * u), fill=_dk(yel, 0.1))
    dr.rectangle([x - 300 * u, y - 108 * u + bob, x + 300 * u, y - 92 * u + bob], fill=(240, 140, 30))
    for k in range(5):
        _rect(dr, x - 272 * u + k * 104 * u, y - 218 * u + bob, x - 190 * u + k * 104 * u, y - 140 * u + bob, (178, 228, 252), u, r=int(10 * u), w=max(3, w - 1))
        dr.polygon([(x - 266 * u + k * 104 * u, y - 146 * u + bob), (x - 238 * u + k * 104 * u, y - 212 * u + bob), (x - 222 * u + k * 104 * u, y - 212 * u + bob), (x - 250 * u + k * 104 * u, y - 146 * u + bob)], fill=(228, 246, 255))
    _rect(dr, x + 190 * u, y - 218 * u + bob, x + 288 * u, y - 112 * u + bob, (178, 228, 252), u, r=int(10 * u), w=max(3, w - 1))   # kính đầu xe
    _rect(dr, x - 306 * u, y - 52 * u + bob, x + 312 * u, y - 36 * u + bob, (92, 98, 116), u, r=int(6 * u), w=max(3, w - 1))   # cản
    for dx in (-190, 170):
        _ell(dr, x + dx * u - 56 * u, y - 108 * u, x + dx * u + 56 * u, y + 4 * u, (46, 48, 60), u)
        _ell(dr, x + dx * u - 24 * u, y - 76 * u, x + dx * u + 24 * u, y - 28 * u, (196, 200, 212), u, w=max(3, w - 1))
        dr.ellipse([x + dx * u - 7 * u, y - 59 * u, x + dx * u + 7 * u, y - 45 * u], fill=(120, 126, 142))
    dr.ellipse([x + 282 * u, y - 132 * u + bob, x + 304 * u, y - 108 * u + bob], fill=(255, 250, 190), outline=OUT, width=max(3, w - 1))
    _shine(dr, [(x - 280 * u, y - 238 * u + bob), (x - 120 * u, y - 238 * u + bob)], u, w=8, col=(255, 236, 160))


def map_(dr, x, y, u, t):
    _poly(dr, [(x - 105 * u, y - 150 * u), (x - 35 * u, y - 168 * u), (x + 35 * u, y - 150 * u), (x + 105 * u, y - 168 * u),
               (x + 105 * u, y - 18 * u), (x + 35 * u, y), (x - 35 * u, y - 18 * u), (x - 105 * u, y)], (244, 214, 150), u)
    for dx, y0, y1 in ((-35, -168, -18), (35, -150, 0)):   # nếp gấp
        dr.line([(x + dx * u, y + y0 * u), (x + dx * u, y + y1 * u)], fill=(206, 168, 100), width=max(3, 5 * u))
    for a, b in ((-82, -46), (-58, -66), (-32, -72), (-8, -92), (18, -98)):   # đường đi chấm chấm
        dr.ellipse([x + a * u - 6 * u, y + b * u - 6 * u, x + a * u + 6 * u, y + b * u + 6 * u], fill=(130, 84, 48))
    for sg in (1, -1):   # dấu X đỏ
        dr.line([(x + 48 * u, y - (110 - 18 * sg) * u), (x + 84 * u, y - (110 + 18 * sg) * u)], fill=(222, 44, 56), width=max(4, 12 * u))


def letter(dr, x, y, u, t):
    _rect(dr, x - 88 * u, y - 116 * u, x + 88 * u, y, (255, 250, 236), u, r=int(8 * u))
    dr.line([(x - 84 * u, y - 112 * u), (x, y - 46 * u), (x + 84 * u, y - 112 * u)], fill=OUT, width=_ow(u), joint="curve")
    _ell(dr, x - 18 * u, y - 64 * u, x + 18 * u, y - 28 * u, (226, 60, 72), u)


def key(dr, x, y, u, t):
    gold = (246, 194, 56)
    _rect(dr, x - 20 * u, y - 62 * u, x + 90 * u, y - 40 * u, gold, u)
    for dx in (48, 72):
        _rect(dr, x + dx * u, y - 44 * u, x + (dx + 15) * u, y - 14 * u, gold, u)
    _ell(dr, x - 92 * u, y - 90 * u, x - 14 * u, y - 12 * u, gold, u)
    _ell(dr, x - 68 * u, y - 66 * u, x - 38 * u, y - 36 * u, (120, 86, 40), u)


def lantern(dr, x, y, u, t):
    dr.line([(x, y - 210 * u), (x, y - 160 * u)], fill=(110, 70, 40), width=max(4, 8 * u))
    _ell(dr, x - 74 * u, y - 156 * u, x + 74 * u, y - 36 * u, (232, 52, 52), u)
    for k in (44, 14):
        dr.arc([x - k * u, y - 154 * u, x + k * u, y - 38 * u], 0, 360, fill=(255, 196, 70), width=max(3, 5 * u))
    for a, b in ((-168, -150), (-42, -24)):
        _rect(dr, x - 36 * u, y + a * u, x + 36 * u, y + b * u, (255, 204, 60), u)
    for dx in (-14, 0, 14):
        dr.line([(x + dx * u, y - 22 * u), (x + dx * u, y + 20 * u)], fill=(255, 170, 40), width=max(3, 6 * u))


def kite(dr, x, y, u, t):   # (x, y) = đỉnh đầu người thả, diều bay chếch phía trên
    sw = 10 * u * math.sin(t * 2.4)
    cx, cy = x + 60 * u + sw, y - 170 * u
    dr.line([(cx, cy + 90 * u), (x + 45 * u, y - 40 * u), (x + 20 * u, y + 30 * u)], fill=(250, 250, 250), width=max(3, 5 * u), joint="curve")
    top, rt, bt, lf, c = (cx, cy - 110 * u), (cx + 82 * u, cy - 15 * u), (cx, cy + 95 * u), (cx - 82 * u, cy - 15 * u), (cx, cy - 15 * u)
    for pts, col in (((top, rt, c), (255, 120, 90)), ((rt, bt, c), (255, 206, 70)), ((bt, lf, c), (90, 190, 240)), ((lf, top, c), (120, 210, 120))):
        dr.polygon(list(pts), fill=col)
    dr.line([top, rt, bt, lf, top], fill=OUT, width=_ow(u), joint="curve")


def tent(dr, x, y, u, t):
    c = (64, 168, 226)
    _poly(dr, [(x, y - 330 * u), (x + 230 * u, y), (x - 230 * u, y)], c, u)
    dr.polygon([(x, y - 318 * u), (x + 218 * u, y - 5 * u), (x + 110 * u, y - 5 * u)], fill=_dk(c, 0.18))
    _poly(dr, [(x, y - 215 * u), (x + 88 * u, y), (x - 88 * u, y)], (44, 60, 92), u)
    _poly(dr, [(x, y - 215 * u), (x - 88 * u, y), (x - 128 * u, y)], (255, 214, 92), u)
    _poly(dr, [(x, y - 400 * u), (x + 66 * u, y - 376 * u), (x, y - 352 * u)], (238, 76, 84), u)
    dr.line([(x, y - 402 * u), (x, y - 325 * u)], fill=OUT, width=_ow(u))


def boat(dr, x, y, u, t):
    b = 5 * u * math.sin(t * 2.2)
    dr.line([(x, y - 370 * u + b), (x, y - 90 * u + b)], fill=(120, 78, 46), width=max(5, 13 * u))
    _poly(dr, [(x + 14 * u, y - 360 * u + b), (x + 165 * u, y - 130 * u + b), (x + 14 * u, y - 130 * u + b)], (255, 252, 244), u)
    _poly(dr, [(x - 14 * u, y - 310 * u + b), (x - 14 * u, y - 130 * u + b), (x - 120 * u, y - 130 * u + b)], (240, 88, 88), u)
    _poly(dr, [(x - 220 * u, y - 100 * u + b), (x + 220 * u, y - 100 * u + b), (x + 150 * u, y + b), (x - 150 * u, y + b)], (196, 126, 70), u)
    dr.line([(x - 190 * u, y - 62 * u + b), (x + 190 * u, y - 62 * u + b)], fill=(255, 236, 200), width=max(4, 10 * u))


def campfire(dr, x, y, u, t):
    f = 12 * u * math.sin(t * 11)
    _poly(dr, [(x - 58 * u, y - 24 * u), (x - 50 * u, y - 90 * u), (x - 22 * u, y - 72 * u), (x + f, y - 190 * u), (x + 26 * u, y - 84 * u), (x + 52 * u, y - 104 * u), (x + 58 * u, y - 24 * u)], (250, 112, 40), u)
    dr.polygon([(x - 32 * u, y - 24 * u), (x - 20 * u, y - 66 * u), (x + f * 0.6, y - 120 * u), (x + 22 * u, y - 62 * u), (x + 32 * u, y - 24 * u)], fill=(255, 214, 80))
    for a, b in (((-92, -34), (84, 0)), ((92, -34), (-84, 0))):
        dr.line([(x + a[0] * u, y + a[1] * u), (x + b[0] * u, y + b[1] * u)], fill=OUT, width=int(34 * u))
        dr.line([(x + a[0] * u, y + a[1] * u), (x + b[0] * u, y + b[1] * u)], fill=(150, 96, 56), width=int(22 * u))


DRAW = {"map": map_, "letter": letter, "key": key, "lantern": lantern, "kite": kite, "tent": tent, "boat": boat, "campfire": campfire,
        "umbrella": umbrella, "box": box, "gift": lambda dr, x, y, u, t, **k: box(dr, x, y, u, t, gift=True, **k), "fish": fish,
        "money": money, "phone": phone, "noodle": noodle, "carrot": carrot, "paper": paper, "trophy": trophy,
        "clock": clock, "fridge": fridge, "bed": bed, "window": window, "dumbbell": dumbbell, "apple": apple,
        "cup": cup, "candy": candy, "piggy": piggy, "egg": egg, "lemon": lemon, "controller": controller,
        "stone": stone, "basket": basket, "ball": ball, "bus": bus}

# phần ảnh nhỏ cần chừa quanh điểm neo (trái, phải, lên, xuống; đơn vị u) và đồ vật có chuyển động theo thời gian t
_EXT = {"kite": (110, 190, 320, 50), "tent": (250, 250, 420, 30), "boat": (240, 240, 400, 30), "umbrella": (230, 230, 300, 30), "bus": (330, 340, 280, 40), "fridge": (150, 150, 460, 30), "bed": (260, 260, 190, 30),
        "window": (210, 210, 370, 30), "box": (200, 200, 230, 30), "gift": (200, 200, 230, 30), "noodle": (150, 150, 210, 80),
        "money": (130, 150, 120, 30), "cup": (120, 120, 220, 30), "clock": (130, 130, 240, 30), "fish": (130, 130, 140, 30),
        "piggy": (140, 140, 190, 30), "dumbbell": (170, 170, 140, 30), "controller": (130, 130, 110, 30), "candy": (130, 130, 120, 30),
        "egg": (100, 100, 120, 30), "ball": (100, 100, 160, 30)}
_DEFAULT_EXT = (130, 130, 220, 40)
_ANIM = {"kite", "boat", "campfire", "noodle", "cup", "fish", "phone", "clock", "bus"}
_cache = {}


def _sprite(name, fn, u, t, kw):
    """Vẽ đồ vật (kèm bóng đổ dưới chân) thành ảnh RGBA nhỏ, cache để khung sau dán lại ngay."""
    tq = round(t * 15) / 15 if name in _ANIM else 0.0
    key = (name, round(u, 2), tq, tuple(sorted(kw.items())))
    hit = _cache.get(key)
    if hit is not None:
        return hit
    L, R, U, D = _EXT.get(name, _DEFAULT_EXT)
    pad = 14
    ox, oy = int(L * u) + pad, int(U * u) + pad
    w, h = ox + int(R * u) + pad, oy + int(D * u) + pad
    img = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    dr = _SS(img)
    where = WHERE.get(name)
    if where in ("ground", "side"):   # bóng đổ nhẹ trên mặt đất
        sw = min(max(60, (L + R) * 0.42 * u), 330 * u)
        dr.ellipse([ox - sw, oy - 12 * u, ox + sw, oy + 24 * u], fill=(20, 20, 50, 70))
    fn(dr, ox, oy, u, tq, **kw)
    out = img.resize((w, h), Image.BOX)   # thu đúng 1/2: lọc hộp là đủ mịn và nhanh hơn
    bb = out.getchannel("A").getbbox()    # cắt phần trong suốt thừa để dán nhanh
    if bb:
        out = out.crop(bb)
        ox, oy = ox - bb[0], oy - bb[1]
    if len(_cache) > 240:
        _cache.pop(next(iter(_cache)))
    _cache[key] = (out, ox, oy)
    return _cache[key]


def draw_prop(dr, name, x, y, u, t, k=1.0, **kw):
    """Vẽ một đồ vật. k = 0..1 là độ 'nảy lên' khi mới xuất hiện (nảy quá một chút rồi về đúng cỡ như phim hoạt hình)."""
    k = max(0.0, min(1.0, k))
    s = 1.0 if k >= 1 else (1.18 * math.sin(k * math.pi / 2 * 1.0) if k < 0.75 else 1.18 - 0.18 * (k - 0.75) / 0.25)
    fn = DRAW.get(name)
    if not fn or s <= 0.02:
        return
    img = getattr(dr, "_image", None)
    if img is None:   # không có ảnh gốc để dán (hiếm): vẽ thẳng lên dr, vẫn đúng hình
        fn(dr, x, y, u * s, t, **kw)
        return
    sp, ox, oy = _sprite(name, fn, u * s, t, kw)
    img.paste(sp, (int(round(x - ox)), int(round(y - oy))), sp)
