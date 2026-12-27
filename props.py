"""Đồ vật vẽ bằng code cho truyện hoạt hình: lời kể nhắc tới đồ vật nào thì đồ vật đó hiện ra trên hình đúng lúc.

Trước đây lời kể nói "quên mang ô", "mở hộp quà", "miếng cá" nhưng hình chỉ có hai người que đứng trơ trọi, nên người
xem thấy tiếng và hình lệch nhau. Giờ mỗi đồ vật là một hình vẽ riêng, hiện ra (nảy lên) ở đúng vế câu nhắc tới nó."""
import math
import re

OUT = (35, 28, 45)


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
]
WHERE = {name: where for name, _, where in RULES}
BIG = {"bus", "fridge", "bed", "window", "clock"}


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
# (x, y) = giữa đáy của đồ vật. u = tỉ lệ (1 = cỡ nhân vật chính). t = thời gian để vẽ chuyển động (hơi nước, rung...).
def _ell(dr, x0, y0, x1, y1, fill, w=4):
    dr.ellipse([x0, y0, x1, y1], fill=fill, outline=OUT, width=w)


def _rect(dr, x0, y0, x1, y1, fill, r=0, w=4):
    if r:
        dr.rounded_rectangle([x0, y0, x1, y1], radius=r, fill=fill, outline=OUT, width=w)
    else:
        dr.rectangle([x0, y0, x1, y1], fill=fill, outline=OUT, width=w)


def _steam(dr, x, y, u, t, n=3):
    for k in range(n):
        ph = (t * 0.9 + k * 0.33) % 1.0
        xx = x + (k - 1) * 26 * u + 8 * u * math.sin(ph * 6)
        yy = y - ph * 90 * u
        dr.line([(xx - 5 * u, yy), (xx + 5 * u, yy - 22 * u), (xx - 5 * u, yy - 44 * u)], fill=(255, 255, 255), width=max(3, int(5 * u)), joint="curve")


def umbrella(dr, x, y, u, t):  # (x, y) = chỗ cán ô chạm đầu
    cy = y - 150 * u
    cols = ((235, 70, 70), (255, 205, 60))
    for k in range(6):
        dr.pieslice([x - 190 * u, cy - 190 * u, x + 190 * u, cy + 190 * u], 180 + k * 30, 210 + k * 30, fill=cols[k % 2], outline=OUT, width=4)
    dr.line([(x, cy - 190 * u), (x, cy - 215 * u)], fill=OUT, width=max(3, int(7 * u)))
    dr.line([(x, cy), (x, y)], fill=OUT, width=max(4, int(9 * u)))


def box(dr, x, y, u, t, gift=False, open_=False):
    body, top = ((235, 80, 90), (205, 55, 70)) if gift else ((205, 150, 85), (170, 120, 62))
    _rect(dr, x - 85 * u, y - 100 * u, x + 85 * u, y, body)
    if open_:  # nắp bật lên nghiêng sang bên, thấy lòng hộp tối
        dr.polygon([(x - 85 * u, y - 100 * u), (x - 60 * u, y - 122 * u), (x + 110 * u, y - 122 * u), (x + 85 * u, y - 100 * u)],
                   fill=(60, 40, 45), outline=OUT)
        dr.polygon([(x + 70 * u, y - 125 * u), (x + 150 * u, y - 205 * u), (x + 185 * u, y - 180 * u), (x + 105 * u, y - 100 * u)],
                   fill=top, outline=OUT)
        if gift:
            dr.rectangle([x - 12 * u, y - 100 * u, x + 12 * u, y], fill=(255, 225, 80), outline=OUT, width=3)
        return
    dr.polygon([(x - 85 * u, y - 100 * u), (x - 60 * u, y - 128 * u), (x + 110 * u, y - 128 * u), (x + 85 * u, y - 100 * u)], fill=top, outline=OUT)
    if gift:
        dr.rectangle([x - 12 * u, y - 100 * u, x + 12 * u, y], fill=(255, 225, 80), outline=OUT, width=3)
        dr.rectangle([x - 85 * u, y - 62 * u, x + 85 * u, y - 38 * u], fill=(255, 225, 80), outline=OUT, width=3)
        _ell(dr, x - 44 * u, y - 150 * u, x - 4 * u, y - 112 * u, (255, 225, 80), 3)
        _ell(dr, x + 4 * u, y - 150 * u, x + 44 * u, y - 112 * u, (255, 225, 80), 3)
    else:
        dr.rectangle([x - 14 * u, y - 100 * u, x + 14 * u, y], fill=(235, 215, 160), outline=OUT, width=3)


def fish(dr, x, y, u, t):
    wag = 10 * u * math.sin(t * 9)
    dr.polygon([(x + 48 * u, y - 60 * u), (x + 100 * u, y - 100 * u + wag), (x + 100 * u, y - 20 * u - wag)], fill=(255, 130, 55), outline=OUT)
    _ell(dr, x - 85 * u, y - 100 * u, x + 60 * u, y - 20 * u, (255, 160, 70), 4)
    _ell(dr, x - 60 * u, y - 65 * u, x + 40 * u, y - 30 * u, (255, 225, 190), 2)
    _ell(dr, x - 62 * u, y - 82 * u, x - 44 * u, y - 64 * u, (255, 255, 255), 2)
    dr.ellipse([x - 57 * u, y - 77 * u, x - 49 * u, y - 69 * u], fill=OUT)


def money(dr, x, y, u, t):
    _rect(dr, x - 85 * u, y - 100 * u, x + 85 * u, y, (95, 190, 115), r=int(10 * u))
    _ell(dr, x - 32 * u, y - 82 * u, x + 32 * u, y - 18 * u, (190, 235, 180), 3)
    for sx in (-1, 1):
        dr.ellipse([x + sx * 62 * u - 9 * u, y - 59 * u, x + sx * 62 * u + 9 * u, y - 41 * u], fill=(60, 140, 85))


def phone(dr, x, y, u, t):
    _rect(dr, x - 55 * u, y - 170 * u, x + 55 * u, y, (40, 45, 62), r=int(18 * u))
    _rect(dr, x - 44 * u, y - 148 * u, x + 44 * u, y - 24 * u, (225, 240, 255), r=int(6 * u), w=2)
    _rect(dr, x - 38 * u, y - 136 * u, x + 14 * u, y - 108 * u, (110, 170, 255), r=int(8 * u), w=2)
    _rect(dr, x - 14 * u, y - 98 * u, x + 38 * u, y - 70 * u, (130, 220, 150), r=int(8 * u), w=2)
    blink = 0.5 + 0.5 * math.sin(t * 6)
    _ell(dr, x - 6 * u, y - 60 * u, x + 6 * u, y - 48 * u, (int(110 + 100 * blink), 170, 255), 2)


def noodle(dr, x, y, u, t):
    _steam(dr, x, y - 105 * u, u, t)
    for k in range(5):
        xx = x - 60 * u + k * 30 * u
        dr.line([(xx, y - 62 * u), (xx - 10 * u, y - 82 * u), (xx + 10 * u, y - 100 * u), (xx, y - 112 * u)], fill=(255, 225, 120), width=max(3, int(7 * u)), joint="curve")
    dr.pieslice([x - 95 * u, y - 140 * u, x + 95 * u, y + 50 * u], 0, 180, fill=(235, 90, 70), outline=OUT, width=4)
    dr.ellipse([x - 95 * u, y - 75 * u, x + 95 * u, y - 45 * u], outline=OUT, width=4)
    dr.line([(x + 40 * u, y - 125 * u), (x + 105 * u, y - 175 * u)], fill=(150, 100, 55), width=max(3, int(6 * u)))
    dr.line([(x + 55 * u, y - 125 * u), (x + 120 * u, y - 168 * u)], fill=(150, 100, 55), width=max(3, int(6 * u)))


def carrot(dr, x, y, u, t):
    dr.polygon([(x - 38 * u, y - 140 * u), (x + 38 * u, y - 140 * u), (x, y)], fill=(255, 140, 40), outline=OUT)
    for dx, dy in ((-26, -40), (0, -58), (26, -40)):
        dr.line([(x, y - 140 * u), (x + dx * u, y - 140 * u + dy * u)], fill=(80, 185, 80), width=max(4, int(10 * u)))
    for k in range(3):
        dr.line([(x - 18 * u + k * 6 * u, y - 100 * u + k * 22 * u), (x + 6 * u - k * 4 * u, y - 100 * u + k * 22 * u)], fill=(225, 110, 25), width=3)


def paper(dr, x, y, u, t, label=""):
    _rect(dr, x - 70 * u, y - 175 * u, x + 70 * u, y, (255, 255, 255), r=int(4 * u))
    for k in range(5):
        dr.line([(x - 52 * u, y - 148 * u + k * 22 * u), (x + 52 * u, y - 148 * u + k * 22 * u)], fill=(190, 195, 205), width=3)
    if label:
        from stick import font
        f = font(int(86 * u))
        if f:
            dr.text((x, y - 70 * u), label, font=f, fill=(225, 45, 55), anchor="mm", stroke_width=4, stroke_fill=(255, 255, 255))


def trophy(dr, x, y, u, t):
    gold, dark = (255, 205, 50), (205, 150, 20)
    dr.polygon([(x - 56 * u, y - 170 * u), (x + 56 * u, y - 170 * u), (x + 36 * u, y - 70 * u), (x - 36 * u, y - 70 * u)], fill=gold, outline=OUT)
    for sx in (-1, 1):
        dr.arc([x + sx * 56 * u - 30 * u, y - 160 * u, x + sx * 56 * u + 30 * u, y - 100 * u], 90 if sx < 0 else 270, 270 if sx < 0 else 90, fill=dark, width=max(4, int(10 * u)))
    dr.rectangle([x - 10 * u, y - 70 * u, x + 10 * u, y - 36 * u], fill=dark, outline=OUT, width=3)
    _rect(dr, x - 48 * u, y - 36 * u, x + 48 * u, y, gold)


def clock(dr, x, y, u, t):
    shake = 6 * math.sin(t * 38) * u
    for sx in (-1, 1):
        dr.pieslice([x + sx * 46 * u - 28 * u + shake, y - 215 * u, x + sx * 46 * u + 28 * u + shake, y - 160 * u], 180, 360, fill=(255, 215, 70), outline=OUT, width=4)
    _ell(dr, x - 75 * u + shake, y - 190 * u, x + 75 * u + shake, y - 40 * u, (235, 70, 70), 5)
    _ell(dr, x - 56 * u + shake, y - 171 * u, x + 56 * u + shake, y - 59 * u, (255, 255, 255), 3)
    dr.line([(x + shake, y - 115 * u), (x + shake, y - 155 * u)], fill=OUT, width=max(4, int(8 * u)))
    dr.line([(x + shake, y - 115 * u), (x + 30 * u + shake, y - 100 * u)], fill=OUT, width=max(4, int(7 * u)))
    dr.line([(x - 70 * u, y - 40 * u), (x - 90 * u, y)], fill=OUT, width=max(4, int(8 * u)))
    dr.line([(x + 70 * u, y - 40 * u), (x + 90 * u, y)], fill=OUT, width=max(4, int(8 * u)))


def fridge(dr, x, y, u, t, open_=False):
    _rect(dr, x - 120 * u, y - 440 * u, x + 120 * u, y, (232, 238, 245), r=int(14 * u))
    dr.line([(x - 120 * u, y - 270 * u), (x + 120 * u, y - 270 * u)], fill=OUT, width=4)
    for yy in (y - 330 * u, y - 150 * u):
        dr.rounded_rectangle([x + 84 * u, yy - 40 * u, x + 98 * u, yy + 40 * u], radius=int(6 * u), fill=(140, 150, 165), outline=OUT, width=2)
    if open_:
        dr.rectangle([x - 100 * u, y - 255 * u, x + 70 * u, y - 15 * u], fill=(255, 245, 190), outline=OUT, width=3)
        dr.line([(x - 100 * u, y - 135 * u), (x + 70 * u, y - 135 * u)], fill=(200, 190, 150), width=3)


def bed(dr, x, y, u, t):
    _rect(dr, x - 230 * u, y - 70 * u, x + 230 * u, y, (150, 100, 60))
    _rect(dr, x - 230 * u, y - 150 * u, x - 205 * u, y, (130, 85, 50))
    _rect(dr, x - 215 * u, y - 125 * u, x + 230 * u, y - 70 * u, (245, 245, 250), r=int(14 * u))
    _rect(dr, x - 205 * u, y - 165 * u, x - 90 * u, y - 118 * u, (255, 245, 215), r=int(20 * u))
    _rect(dr, x - 70 * u, y - 135 * u, x + 230 * u, y - 70 * u, (110, 160, 235), r=int(14 * u))


def window(dr, x, y, u, t):
    _rect(dr, x - 150 * u, y - 330 * u, x + 150 * u, y, (150, 205, 245))
    dr.line([(x, y - 330 * u), (x, y)], fill=OUT, width=6)
    dr.line([(x - 150 * u, y - 165 * u), (x + 150 * u, y - 165 * u)], fill=OUT, width=6)
    _rect(dr, x - 165 * u, y - 345 * u, x + 165 * u, y - 322 * u, (235, 235, 240))


def dumbbell(dr, x, y, u, t):
    dr.line([(x - 90 * u, y - 60 * u), (x + 90 * u, y - 60 * u)], fill=(110, 115, 130), width=max(6, int(16 * u)))
    for sx in (-1, 1):
        _rect(dr, x + sx * 90 * u - 22 * u, y - 125 * u, x + sx * 90 * u + 22 * u, y - 0 * u, (70, 75, 90), r=int(8 * u))
        _rect(dr, x + sx * 125 * u - 12 * u, y - 100 * u, x + sx * 125 * u + 12 * u, y - 20 * u, (90, 95, 110), r=int(6 * u))


def apple(dr, x, y, u, t):
    _ell(dr, x - 62 * u, y - 125 * u, x + 62 * u, y, (230, 60, 60), 4)
    dr.line([(x, y - 122 * u), (x + 8 * u, y - 150 * u)], fill=(110, 70, 40), width=max(4, int(8 * u)))
    dr.polygon([(x + 8 * u, y - 140 * u), (x + 52 * u, y - 158 * u), (x + 36 * u, y - 122 * u)], fill=(90, 190, 90), outline=OUT)


def cup(dr, x, y, u, t):
    _steam(dr, x, y - 120 * u, u, t, n=2)
    dr.polygon([(x - 62 * u, y - 120 * u), (x + 62 * u, y - 120 * u), (x + 48 * u, y), (x - 48 * u, y)], fill=(250, 250, 255), outline=OUT)
    dr.polygon([(x - 56 * u, y - 100 * u), (x + 56 * u, y - 100 * u), (x + 46 * u, y - 10 * u), (x - 46 * u, y - 10 * u)], fill=(150, 100, 65))
    dr.arc([x + 40 * u, y - 100 * u, x + 100 * u, y - 30 * u], 270, 90, fill=OUT, width=max(4, int(8 * u)))


def candy(dr, x, y, u, t):
    dr.polygon([(x - 100 * u, y - 100 * u), (x - 50 * u, y - 60 * u), (x - 100 * u, y - 20 * u)], fill=(255, 215, 80), outline=OUT)
    dr.polygon([(x + 100 * u, y - 100 * u), (x + 50 * u, y - 60 * u), (x + 100 * u, y - 20 * u)], fill=(255, 215, 80), outline=OUT)
    _ell(dr, x - 62 * u, y - 112 * u, x + 62 * u, y - 8 * u, (255, 110, 160), 4)
    dr.arc([x - 40 * u, y - 95 * u, x + 40 * u, y - 25 * u], 200, 340, fill=(255, 255, 255), width=max(3, int(7 * u)))


def piggy(dr, x, y, u, t):
    for sx in (-1, 1):
        dr.polygon([(x + sx * 40 * u, y - 135 * u), (x + sx * 68 * u, y - 170 * u), (x + sx * 76 * u, y - 125 * u)], fill=(235, 120, 150), outline=OUT)
        _rect(dr, x + sx * 55 * u - 14 * u, y - 30 * u, x + sx * 55 * u + 14 * u, y, (235, 120, 150))
    _ell(dr, x - 92 * u, y - 140 * u, x + 92 * u, y - 25 * u, (250, 150, 175), 5)
    _ell(dr, x + 62 * u, y - 108 * u, x + 112 * u, y - 62 * u, (235, 120, 150), 4)
    for dx in (78, 96):
        dr.ellipse([x + dx * u - 4 * u, y - 90 * u, x + dx * u + 4 * u, y - 78 * u], fill=OUT)
    dr.ellipse([x + 38 * u - 7 * u, y - 112 * u, x + 38 * u + 7 * u, y - 98 * u], fill=OUT)
    dr.line([(x - 40 * u, y - 138 * u), (x + 10 * u, y - 138 * u)], fill=OUT, width=max(5, int(10 * u)))


def egg(dr, x, y, u, t):
    for dx, dy in ((-48, 0), (28, 6)):
        dr.ellipse([x + dx * u - 36 * u, y - 100 * u + dy * u, x + dx * u + 36 * u, y + dy * u], fill=(252, 246, 232), outline=OUT, width=4)


def lemon(dr, x, y, u, t):
    dr.polygon([(x - 82 * u, y - 55 * u), (x - 55 * u, y - 82 * u), (x + 55 * u, y - 82 * u), (x + 82 * u, y - 55 * u), (x + 55 * u, y - 28 * u), (x - 55 * u, y - 28 * u)], fill=(255, 230, 70), outline=OUT)
    dr.arc([x - 40 * u, y - 70 * u, x + 10 * u, y - 40 * u], 200, 340, fill=(255, 250, 190), width=max(3, int(7 * u)))


def controller(dr, x, y, u, t):
    _rect(dr, x - 100 * u, y - 80 * u, x + 100 * u, y, (95, 100, 120), r=int(34 * u))
    dr.rectangle([x - 68 * u, y - 52 * u, x - 28 * u, y - 36 * u], fill=(40, 40, 52))
    dr.rectangle([x - 56 * u, y - 64 * u, x - 40 * u, y - 24 * u], fill=(40, 40, 52))
    for dx, dy, c in ((44, -56, (235, 80, 80)), (68, -40, (255, 215, 70)), (44, -24, (90, 200, 120)), (20, -40, (90, 150, 245))):
        dr.ellipse([x + dx * u - 9 * u, y + dy * u - 9 * u, x + dx * u + 9 * u, y + dy * u + 9 * u], fill=c, outline=OUT, width=2)


def stone(dr, x, y, u, t):
    dr.polygon([(x - 70 * u, y), (x - 55 * u, y - 55 * u), (x - 10 * u, y - 80 * u), (x + 45 * u, y - 60 * u), (x + 75 * u, y)], fill=(150, 155, 165), outline=OUT)
    dr.line([(x - 20 * u, y - 70 * u), (x - 5 * u, y - 35 * u)], fill=(195, 200, 210), width=max(3, int(6 * u)))


def basket(dr, x, y, u, t):
    for dx, c in ((-36, (90, 185, 90)), (0, (110, 200, 100)), (36, (80, 175, 85))):
        dr.polygon([(x + dx * u, y - 150 * u), (x + dx * u - 22 * u, y - 80 * u), (x + dx * u + 22 * u, y - 80 * u)], fill=c, outline=OUT)
    dr.polygon([(x - 82 * u, y - 95 * u), (x + 82 * u, y - 95 * u), (x + 62 * u, y), (x - 62 * u, y)], fill=(200, 150, 90), outline=OUT)
    for k in range(3):
        dr.line([(x - 70 * u + k * 6 * u, y - 70 * u + k * 22 * u), (x + 70 * u - k * 6 * u, y - 70 * u + k * 22 * u)], fill=(150, 105, 60), width=3)


def ball(dr, x, y, u, t):
    _ell(dr, x - 70 * u, y - 140 * u, x + 70 * u, y, (250, 250, 250), 4)
    for dx, dy in ((0, -70), (-38, -100), (40, -100), (-34, -36), (36, -36)):
        dr.ellipse([x + dx * u - 14 * u, y + dy * u - 14 * u, x + dx * u + 14 * u, y + dy * u + 14 * u], fill=(60, 60, 70))


def bus(dr, x, y, u, t):
    bob = 3 * u * math.sin(t * 14)
    _rect(dr, x - 300 * u, y - 250 * u + bob, x + 300 * u, y - 40 * u + bob, (255, 200, 45), r=int(34 * u))
    for k in range(5):
        _rect(dr, x - 270 * u + k * 105 * u, y - 215 * u + bob, x - 190 * u + k * 105 * u, y - 140 * u + bob, (175, 225, 250), r=int(8 * u), w=3)
    dr.line([(x - 300 * u, y - 100 * u + bob), (x + 300 * u, y - 100 * u + bob)], fill=(235, 150, 30), width=max(4, int(10 * u)))
    for dx in (-190, 170):
        _ell(dr, x + dx * u - 52 * u, y - 100 * u, x + dx * u + 52 * u, y + 4 * u, (45, 45, 55), 4)
        _ell(dr, x + dx * u - 22 * u, y - 70 * u, x + dx * u + 22 * u, y - 26 * u, (190, 195, 205), 3)
    dr.ellipse([x + 276 * u, y - 120 * u + bob, x + 296 * u, y - 100 * u + bob], fill=(255, 250, 190))


DRAW = {"umbrella": umbrella, "box": box, "gift": lambda dr, x, y, u, t, **k: box(dr, x, y, u, t, gift=True, **k), "fish": fish,
        "money": money, "phone": phone, "noodle": noodle, "carrot": carrot, "paper": paper, "trophy": trophy,
        "clock": clock, "fridge": fridge, "bed": bed, "window": window, "dumbbell": dumbbell, "apple": apple,
        "cup": cup, "candy": candy, "piggy": piggy, "egg": egg, "lemon": lemon, "controller": controller,
        "stone": stone, "basket": basket, "ball": ball, "bus": bus}


def draw_prop(dr, name, x, y, u, t, k=1.0, **kw):
    """Vẽ một đồ vật. k = 0..1 là độ 'nảy lên' khi mới xuất hiện (nảy quá một chút rồi về đúng cỡ như phim hoạt hình)."""
    k = max(0.0, min(1.0, k))
    s = 1.0 if k >= 1 else (1.18 * math.sin(k * math.pi / 2 * 1.0) if k < 0.75 else 1.18 - 0.18 * (k - 0.75) / 0.25)
    fn = DRAW.get(name)
    if fn and s > 0.02:
        fn(dr, x, y, u * s, t, **kw) if kw else fn(dr, x, y, u * s, t)
