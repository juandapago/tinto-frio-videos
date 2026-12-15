"""Video vertical GTA VI: la noche Vice City del Miami Heat (SBJ, 14 dic 2026). Animación procedural original con Pillow."""
import json, math, random, sys, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

import os
BASE = os.path.dirname(os.path.abspath(__file__))
MODELS = os.environ.get("KOKORO_DIR", "/home/claude/kokoro-models")
W, H, FPS = 1080, 1920, 30
SEG = json.load(open(f"{BASE}/segs.json"))
TOTAL = SEG["total"]
S = SEG["segs"]

FD = "/usr/share/fonts/opentype/inter/"
_fc = {}
def F(size, w="ExtraBold"):
    k = (size, w)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(f"{FD}Inter-{w}.otf", size)
    return _fc[k]

# ---------- paleta ----------
PINK = (255, 61, 140); CYAN = (60, 225, 255); YEL = (255, 216, 77)
RED = (255, 62, 72); GRN = (60, 230, 120); WHITE = (255, 255, 255)
PURP = (44, 14, 72); DARK = (12, 6, 26)

# ---------- easing ----------
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def prog(t, t0, d): return clamp((t - t0) / d)
def ease_out(p): return 1 - (1 - p) ** 3
def ease_back(p):
    c1, c3 = 1.70158 * 1.4, 1.70158 * 1.4 + 1
    return 1 + c3 * (p - 1) ** 3 + c1 * (p - 1) ** 2
def pop(t, t0, d=0.22):
    p = prog(t, t0, d)
    return 0.0 if p <= 0 else ease_back(p)

def shake(t, events, amp=18, dur=0.3):
    dx = dy = 0
    for e in events:
        if 0 <= t - e < dur:
            k = 1 - (t - e) / dur
            r = random.Random(int(t * 1000))
            dx += r.uniform(-amp, amp) * k; dy += r.uniform(-amp, amp) * k
    return int(dx), int(dy)

# ---------- fondo synthwave (original, genérico) ----------
HOR = 1150
def build_sky():
    img = Image.new("RGB", (W, H), DARK)
    a = np.zeros((H, W, 3), np.float32)
    top, mid, hor = np.array([9, 4, 24]), np.array([40, 11, 70]), np.array([150, 35, 110])
    for y in range(HOR):
        if y < 750:
            c = top + (mid - top) * (y / 750)
        else:
            c = mid + (hor - mid) * ((y - 750) / (HOR - 750))
        a[y, :] = c
    a[HOR:, :] = np.array([16, 6, 34])
    img = Image.fromarray(a.astype(np.uint8))
    d = ImageDraw.Draw(img)
    # estrellas
    r = random.Random(3)
    for _ in range(120):
        x, y = r.randrange(W), r.randrange(0, 900)
        b = r.randrange(90, 220)
        d.point((x, y), fill=(b, b, b + 20 if b < 235 else 255))
    # sol con franjas
    sun = Image.new("RGBA", (640, 640), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sun)
    for yy in range(640):
        p = yy / 640
        col = (255, int(215 - 150 * p), int(80 + 60 * p), 255)
        sd.line([(0, yy), (640, yy)], fill=col)
    mask = Image.new("L", (640, 640), 0)
    md = ImageDraw.Draw(mask)
    md.ellipse((0, 0, 639, 639), fill=255)
    for i in range(7):
        yy = 340 + i * 38
        md.rectangle((0, yy, 640, yy + 6 + i * 3), fill=0)
    sun.putalpha(mask)
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((540 - 420, HOR - 400 - 320, 540 + 420, HOR - 400 + 520), fill=(255, 70, 140, 70))
    glow = glow.filter(ImageFilter.GaussianBlur(80))
    img = img.convert("RGBA")
    img.alpha_composite(glow)
    img.paste(sun, (540 - 320, HOR - 520), sun)
    # palmeras genéricas (siluetas)
    d = ImageDraw.Draw(img)
    def palm(x0, y0, h, lean):
        pts = []
        for i in range(21):
            p = i / 20
            pts.append((x0 + lean * p * p, y0 - h * p))
        d.line(pts, fill=(18, 5, 30), width=22)
        tx, ty = pts[-1]
        for ang in (-160, -130, -100, -70, -40, -15, 15):
            rad = math.radians(ang)
            fr = []
            for i in range(16):
                p = i / 15
                L = 190 * p
                fr.append((tx + L * math.cos(rad), ty + L * math.sin(rad) + 60 * p * p))
            d.line(fr, fill=(18, 5, 30), width=16)
    palm(70, HOR + 10, 560, 60)
    palm(1010, HOR + 10, 480, -70)
    d.rectangle((0, HOR, W, H), fill=(16, 6, 34))
    return img

SKY = build_sky()

def background(t):
    img = SKY.copy()
    d = ImageDraw.Draw(img)
    vx, vy = 540, HOR
    # líneas verticales que convergen
    for i in range(-14, 15):
        xb = 540 + i * 150
        d.line([(vx + (xb - vx) * 0.02, vy), (xb, H)], fill=(190, 40, 160), width=3)
    # líneas horizontales en perspectiva que avanzan
    off = (t * 0.9) % 1.0
    for i in range(14):
        z = (i + off)
        y = vy + (H - vy) * ((z / 14) ** 2.2)
        wdt = 2 + int(3 * z / 14)
        d.line([(0, y), (W, y)], fill=(210, 50, 170), width=wdt)
    d.line([(0, vy), (W, vy)], fill=(255, 120, 200), width=3)
    return img

def dim(img, a):
    if a <= 0: return img
    ov = Image.new("RGBA", (W, H), (8, 3, 18, int(255 * a)))
    img.alpha_composite(ov)
    return img

# ---------- texto ----------
def tsize(txt, f):
    b = f.getbbox(txt)
    return b[2] - b[0], b[3] - b[1], b

def text_sprite(txt, size, fill=WHITE, w="Black", stroke=0, stroke_fill=(0, 0, 0), glow=None, glow_r=18, pad=60):
    f = F(size, w)
    tw, th, b = tsize(txt, f)
    im = Image.new("RGBA", (tw + pad * 2, th + pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pos = (pad - b[0], pad - b[1])
    if glow:
        g = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(g).text(pos, txt, font=f, fill=glow + (255,), stroke_width=stroke + 6, stroke_fill=glow + (255,))
        g = g.filter(ImageFilter.GaussianBlur(glow_r))
        im.alpha_composite(g); im.alpha_composite(g)
    d.text(pos, txt, font=f, fill=fill + (255,) if len(fill) == 3 else fill, stroke_width=stroke, stroke_fill=stroke_fill)
    return im

def paste_c(img, spr, cx, cy, scale=1.0, rot=0.0, alpha=1.0):
    if scale <= 0.01 or alpha <= 0.01: return
    s = spr
    if rot: s = s.rotate(rot, resample=Image.BICUBIC, expand=True)
    if abs(scale - 1) > 0.01:
        s = s.resize((max(1, int(s.width * scale)), max(1, int(s.height * scale))), Image.BICUBIC)
    if alpha < 1:
        a = s.getchannel("A").point(lambda v: int(v * alpha))
        s = s.copy(); s.putalpha(a)
    img.alpha_composite(s, (0, 0)) if False else img.paste(s, (int(cx - s.width / 2), int(cy - s.height / 2)), s)

def rrect(d, box, r, fill=None, outline=None, width=1):
    d.rounded_rectangle(box, r, fill=fill, outline=outline, width=width)

def stamp_sprite(txt, color, size=96):
    f = F(size, "Black")
    tw, th, b = tsize(txt, f)
    pw, ph = tw + 80, th + 56
    im = Image.new("RGBA", (pw + 40, ph + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    rrect(d, (20, 20, 20 + pw, 20 + ph), 22, fill=color + (255,), outline=WHITE + (255,), width=8)
    d.text((20 + 40 - b[0], 20 + 28 - b[1]), txt, font=f, fill=WHITE)
    return im

# ---------- subtítulos ----------
def wrap(txt, f, maxw):
    words, lines, cur = txt.split(), [], ""
    for w_ in words:
        test = (cur + " " + w_).strip()
        if f.getlength(test) <= maxw: cur = test
        else: lines.append(cur); cur = w_
    if cur: lines.append(cur)
    return lines

def word_color(w_):
    core = w_.strip("….,:?¿!¡")
    if core in ("18",): return RED
    if "GRATIS" in core: return GRN
    if any(c.isdigit() for c in core) or "$" in core or "£" in core: return YEL
    if core in ("GTA", "VI", "PC", "Xbox"): return YEL
    return WHITE

PAGE_BREAKS = [" con cancha y", " 10 veces", " y le escribió"]
_cap_cache = {}
def caption(img, txt, t=0.0):
    seg = next((s for s in S if s["sub"] == txt), S[0])
    ws = txt.split(); wl = [len(w_) + 2 + (4 if w_[-1] in ".,:?" else 0) for w_ in ws]
    p = clamp((t - seg["start"]) / (seg["end"] - seg["start"])) * sum(wl)
    cur = 0; acc = 0
    for i, l_ in enumerate(wl):
        if p >= acc: cur = i
        acc += l_
    if (txt, cur) not in _cap_cache:
        f = F(56, "ExtraBold")
        # paginar en cortes naturales: máximo 3 líneas a la vez
        pages = [txt]
        for br in PAGE_BREAKS:
            if br in txt: i = txt.index(br); pages = [txt[:i].strip(), txt[i:].strip()]
        n = 0
        for pg in pages:
            k = len(pg.split()); lines = wrap(pg, f, 830)
            if cur < n + k: break
            n += k
        lh = 70
        bw = max(f.getlength(l) for l in lines) + 64
        bh = lh * len(lines) + 40
        im = Image.new("RGBA", (int(bw), int(bh)), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        rrect(d, (0, 0, bw - 1, bh - 1), 26, fill=(0, 0, 0, 200))
        y = 20
        for l in lines:
            x = (bw - f.getlength(l)) / 2
            for w_ in l.split():
                if n == cur:
                    rrect(d, (x - 9, y - 1, x + f.getlength(w_) + 9, y + 69), 14, fill=(215, 25, 105, 255))
                d.text((x, y), w_, font=f, fill=word_color(w_), stroke_width=2, stroke_fill=(0, 0, 0))
                x += f.getlength(w_ + " "); n += 1
            y += lh
        _cap_cache[(txt, cur)] = im
    im = _cap_cache[(txt, cur)]
    img.paste(im, (int(540 - im.width / 2), int(1440 - im.height / 2)), im)

def current_sub(t):
    for i, s in enumerate(S):
        nxt = S[i + 1]["start"] if i + 1 < len(S) else TOTAL + 1
        if s["start"] - 0.1 <= t < nxt - 0.05:
            return s["sub"]
    return S[0]["sub"] if t < S[0]["start"] else None

# ---------- sprites cacheados ----------
SP = {
    "gta": text_sprite("GTA VI", 150, WHITE, "Black", glow=PINK, glow_r=22),
    "n34": text_sprite("34", 300, YEL, "Black", glow=(150, 100, 0), glow_r=24),
    "n6": text_sprite("6", 240, YEL, "Black", glow=(150, 100, 0), glow_r=22),
    "q": text_sprite("?", 360, PINK, "Black", glow=(150, 20, 80), glow_r=26),
    "daft": stamp_sprite("DAFT PUNK", (200, 30, 90), 96),
    "keith": text_sprite("KEITH RICHARDS", 104, WHITE, "Black", glow=CYAN, glow_r=16),
}

def title(img, txt, t, t0, y=360, size=92, color=WHITE, glow=CYAN):
    key = ("title", txt, size, color)
    if key not in SP:
        SP[key] = text_sprite(txt, size, color, "Black", glow=glow, glow_r=14)
    paste_c(img, SP[key], 540, y, pop(t, t0))

def chip(img, txt, cx, cy, scale, bg=(30, 12, 52), fg=WHITE, size=50, border=CYAN):
    key = ("chip", txt, size, bg, fg, border)
    if key not in SP:
        f = F(size, "ExtraBold")
        tw, th, b = tsize(txt, f)
        im = Image.new("RGBA", (tw + 72, th + 44), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        rrect(d, (0, 0, im.width - 1, im.height - 1), im.height // 2, fill=bg + (240,), outline=border + (255,), width=5)
        d.text((36 - b[0], 22 - b[1]), txt, font=f, fill=fg)
        SP[key] = im
    paste_c(img, SP[key], cx, cy, scale)

def label(d, txt, cx, cy, size, col):
    f = F(size, "Black"); tw, th, b = tsize(txt, f)
    d.text((cx - tw / 2 - b[0], cy - th / 2 - b[1]), txt, font=f, fill=col, stroke_width=3, stroke_fill=(0, 0, 0))


KEYS = ["hook", "promesa", "uno", "dos", "tres", "rev", "cta"]
T = {k: S[i]["start"] - 0.05 for i, k in enumerate(KEYS)}
T["cta"] -= 0.05
STAMP1 = T["hook"] + 1.2
STAMP_N = T["hook"] + 0.78 * (S[0]["end"] - S[0]["start"])
X10_T = T["dos"] + 0.68 * (S[3]["end"] - S[3]["start"])
SEND_T = T["rev"] + 0.60 * (S[5]["end"] - S[5]["start"])
ORANGE = (240, 130, 40)

SP["casi"] = text_sprite("CASI", 92, WHITE, "Black", glow=CYAN, glow_r=16)
SP["m5"] = text_sprite("US$5 M", 220, GRN, "Black", stroke=6, glow=(0, 90, 40), glow_r=24)
SP["noche"] = stamp_sprite("EN 1 NOCHE", (200, 30, 90), 84)
SP["x10"] = stamp_sprite("x10", (200, 30, 90), 130)

def build_ball():
    s = 480
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse((8, 8, s - 8, s - 8), fill=ORANGE, outline=(40, 15, 10), width=12)
    k = (40, 15, 10)
    d.line((s / 2, 10, s / 2, s - 10), fill=k, width=11); d.line((10, s / 2, s - 10, s / 2), fill=k, width=11)
    m_ = Image.new("L", (s, s), 0); ImageDraw.Draw(m_).ellipse((8, 8, s - 8, s - 8), fill=255)
    o = Image.new("RGBA", (s, s), (0, 0, 0, 0)); od = ImageDraw.Draw(o)
    od.ellipse((-310, 20, 130, s - 20), outline=k, width=11); od.ellipse((s - 130, 20, s + 310, s - 20), outline=k, width=11)
    im.paste(o, (0, 0), Image.composite(o.getchannel("A"), Image.new("L", (s, s), 0), m_))
    return im
SP["ball"] = build_ball()

def ball(img, t, cx, floor, scale, hgt=110, sp=3.4):
    b = abs(math.sin(t * sp)) * hgt
    d = ImageDraw.Draw(img)
    r = 240 * scale
    w_ = r * (1 - 0.35 * b / max(1, hgt))
    d.ellipse((cx - w_, floor - 14, cx + w_, floor + 14), fill=(0, 0, 0, 150))
    paste_c(img, SP["ball"], cx, floor - r - b, scale, rot=-(t * 110) % 360)

def bill(d, cx, cy, s=1.0):
    rrect(d, (cx - 62 * s, cy - 34 * s, cx + 62 * s, cy + 34 * s), int(8 * s), fill=(40, 150, 80), outline=(190, 255, 210), width=4)
    d.ellipse((cx - 19 * s, cy - 19 * s, cx + 19 * s, cy + 19 * s), fill=(190, 255, 210))
    label(d, "$", cx, cy, int(30 * s), (20, 90, 45))

def scene_hook(img, t, base_t=0.0, loop=False):
    lt = t - base_t
    d = ImageDraw.Draw(img)
    for k in range(6):
        x = (130, 250, 860, 950, 190, 900)[k]
        y = 760 + (t * 170 + k * 97) % 420
        if x > 900 and y > 960: continue
        bill(d, x + 14 * math.sin(t * 4 + k), y, 0.95)
    paste_c(img, SP["gta"], 540, 360, 0.85)
    paste_c(img, SP["casi"], 540, 480, 1.0)
    paste_c(img, SP["m5"], 540, 640, 1 + 0.03 * math.sin(t * 6))
    ball(img, t, 540, 1150, 0.56, 50)
    c = pop(lt, 0.4 if loop else 1.2, 0.22)
    if c > 0: chip(img, "PARA UN EQUIPO DE LA NBA", 540, 790, c, size=46)
    s_ = pop(lt, 0.9 if loop else STAMP_N, 0.25)
    paste_c(img, SP["noche"], 540, 1200, s_, rot=-4)

def phone(d, cx, cy, w_=430, h_=640):
    rrect(d, (cx - w_ / 2, cy - h_ / 2, cx + w_ / 2, cy + h_ / 2), 56, fill=(22, 14, 40), outline=WHITE, width=8)
    rrect(d, (cx - 60, cy - h_ / 2 + 22, cx + 60, cy - h_ / 2 + 42), 10, fill=(90, 80, 120))

def scene_promesa(img, t):
    t0 = T["promesa"]
    title(img, "UN MENSAJE", t, t0, size=104, color=YEL, glow=(150, 100, 0))
    s_ = pop(t, t0 + 0.05) * (1 + 0.03 * math.sin(t * 7))
    key = "bubble"
    if key not in SP:
        im = Image.new("RGBA", (720, 460), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        rrect(d, (10, 10, 710, 350), 70, fill=(40, 110, 230), outline=WHITE, width=8)
        d.polygon([(130, 340), (130, 445), (260, 340)], fill=(40, 110, 230))
        SP[key] = im
    paste_c(img, SP[key], 540, 760, s_)
    if s_ > 0.5:
        d = ImageDraw.Draw(img)
        for k in range(3):
            b = 34 * max(0, math.sin(t * 8 - k * 0.9))
            d.ellipse((540 - 190 + k * 150, 668 - b, 540 - 110 + k * 150, 748 - b), fill=WHITE)
    c = pop(t, t0 + 1.5, 0.22)
    if c > 0: chip(img, "QUÉDATE: VA AL FINAL", 540, 1110, c, bg=(60, 10, 40), border=PINK, size=50)

def num_badge(img, n, t, t0):
    key = ("badge", n)
    if key not in SP: SP[key] = stamp_sprite(n, (30, 140, 70), 90)
    paste_c(img, SP[key], 115, 360, pop(t, t0) * 0.6, rot=-6)

def jersey(txt_col=WHITE):
    im = Image.new("RGBA", (460, 560), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    body = [(90, 20), (155, 20), (190, 95), (230, 115), (270, 95), (305, 20), (370, 20), (372, 130), (430, 210), (430, 540), (30, 540), (30, 210), (88, 130)]
    d.polygon(body, fill=(225, 40, 130)); d.line(body + [body[0]], fill=CYAN, width=12, joint="curve")
    d.rectangle((36, 470, 424, 492), fill=CYAN)
    f = F(60, "Black"); w_ = f.getlength("VICE CITY"); d.text((230 - w_ / 2, 205), "VICE CITY", font=f, fill=WHITE)
    f = F(170, "Black"); w_ = f.getlength("19"); d.text((230 - w_ / 2, 265), "19", font=f, fill=WHITE, stroke_width=5, stroke_fill=(40, 10, 60))
    return im
SP["jersey"] = jersey()

def scene_uno(img, t):
    t0 = T["uno"]; L = S[2]["end"] - S[2]["start"]
    num_badge(img, "1", t, t0)
    d = ImageDraw.Draw(img)
    tc = t0 + 0.30 * L
    if t < tc:
        title(img, "18 DE NOVIEMBRE", t, t0, size=78, color=CYAN, glow=(0, 90, 140))
        ball(img, t, 540, 1010, 0.95, 120)
        c = pop(t, t0 + 0.5)
        if c > 0: chip(img, "1 DÍA ANTES DE GTA VI", 540, 1130, c, size=50)
        return
    title(img, "MIAMI → VICE CITY", t, tc, size=66, color=PINK, glow=(150, 20, 80))
    # cancha en perspectiva
    g = ease_out(prog(t, tc, 0.5))
    y0, y1 = 900, 1180
    d.polygon([(540 - 300 * g, y0), (540 + 300 * g, y0), (540 + 375 * g, y1), (540 - 375 * g, y1)], fill=(38, 170, 190), outline=WHITE)
    d.line([(540 - 300 * g, y0), (540 + 300 * g, y0), (540 + 375 * g, y1), (540 - 375 * g, y1), (540 - 300 * g, y0)], fill=WHITE, width=8)
    d.line([(540, y0), (540, y1)], fill=WHITE, width=6)
    d.ellipse((540 - 130 * g, 985, 540 + 130 * g, 1095), fill=(225, 40, 130), outline=WHITE, width=6)
    paste_c(img, SP["jersey"], 540 + 8 * math.sin(t * 3), 680, pop(t, tc + 0.1) * 0.9, rot=5 * math.sin(t * 3.2))
    bx = 540 + 330 * math.sin((t - tc) * 1.5)
    ball(img, t, bx, 1120, 0.26, 120, 5)
    c = pop(t, t0 + 0.68 * L)
    if c > 0: chip(img, "CANCHA Y UNIFORME PROPIOS", 540, 1245, c, bg=(60, 10, 40), border=PINK, size=44)

def bag(d, cx, cy, s, col):
    d.arc((cx - 34 * s, cy - 100 * s, cx + 34 * s, cy - 20 * s), 180, 360, fill=WHITE, width=max(2, int(8 * s)))
    d.polygon([(cx - 62 * s, cy - 60 * s), (cx + 62 * s, cy - 60 * s), (cx + 74 * s, cy + 70 * s), (cx - 74 * s, cy + 70 * s)], fill=col)
    d.ellipse((cx - 22 * s, cy - 15 * s, cx + 22 * s, cy + 29 * s), fill=WHITE)

BAG_T = [X10_T + 0.1 + k * 0.1 for k in range(10)]
def scene_dos(img, t):
    t0 = T["dos"]
    num_badge(img, "2", t, t0)
    title(img, "MERCANCÍA", t, t0, size=96, color=YEL, glow=(150, 100, 0))
    v = round(15 * ease_out(prog(t, t0 + 0.2, 1.8)))
    key = ("m15", v)
    if key not in SP: SP[key] = text_sprite(f"US${v // 10},{v % 10} M", 180, GRN, "Black", stroke=6, glow=(0, 90, 40), glow_r=22)
    paste_c(img, SP[key], 540, 560, pop(t, t0 + 0.1) * (1 + 0.02 * math.sin(t * 6)))
    d = ImageDraw.Draw(img)
    if t < X10_T:
        s_ = pop(t, t0 + 0.3) * 2.0
        if s_ > 0.1:
            bag(d, 540, 880 + 18 * math.sin(t * 6), s_, PINK)
            for k in range(6):
                q = ((t - t0) * 0.8 + k / 6) % 1
                bill(d, 190 if k % 2 else 880, 700 + 300 * (1 - q), 0.85)
        c = pop(t, t0 + 1.9)
        if c > 0: chip(img, "SOLO DENTRO DEL COLISEO", 540, 1130, c, size=48)
    else:
        for k in range(10):
            s_ = pop(t, BAG_T[k])
            if s_ > 0.05: bag(d, 230 + (k % 5) * 155, 830 + (k // 5) * 190 + 8 * math.sin(t * 6 + k), s_, PINK if k else CYAN)
        paste_c(img, SP["x10"], 540, 1190, pop(t, BAG_T[-1], 0.25) * 0.8, rot=-5)

def scene_tres(img, t):
    t0 = T["tres"]
    num_badge(img, "3", t, t0)
    title(img, "PRIMERA VEZ", t, t0, size=96, color=CYAN, glow=(0, 90, 140))
    p = ease_out(prog(t, t0 + 0.1, 1.6)); v = round(86 * p)
    key = ("p86", v)
    if key not in SP: SP[key] = text_sprite(f"{v} %", 230, YEL, "Black", stroke=6, glow=(150, 100, 0), glow_r=22)
    paste_c(img, SP[key], 540, 580, pop(t, t0) * (1 + 0.03 * math.sin(t * 6)))
    d = ImageDraw.Draw(img)
    for k in range(50):   # 43 de 50 = 86 %
        x = 180 + (k % 10) * 78; y = 800 + (k // 10) * 84
        on = k < round(43 * p)
        col = YEL if on else (95, 75, 125)
        b = 9 * math.sin(t * 7 + k * 0.6) if on else 0
        d.ellipse((x - 15, y - 34 - b, x + 15, y - 4 - b), fill=col)
        rrect(d, (x - 24, y - b, x + 24, y + 34 - b), 14, fill=col)
    c = pop(t, t0 + 1.9)
    if c > 0: chip(img, "NUNCA HABÍAN COMPRADO", 540, 1235, c, size=46)

def scene_rev(img, t):
    t0 = T["rev"]; L = S[5]["end"] - S[5]["start"]
    d = ImageDraw.Draw(img)
    if t < SEND_T:
        title(img, "EL MENSAJE", t, t0, size=100, color=YEL, glow=(150, 100, 0))
        # pantalla generica con un coliseo dibujado
        s_ = ease_out(prog(t, t0 + 0.1, 0.35))
        if s_ > 0.05:
            rrect(d, (540 - 380 * s_, 800 - 260 * s_, 540 + 380 * s_, 800 + 260 * s_), 28, fill=(20, 12, 44), outline=WHITE, width=10)
        if s_ >= 1:
            z = 1 + 0.10 * (t - t0)
            for k in range(7):
                hb = (120, 190, 150, 230, 170, 140, 200)[k]
                d.rectangle((190 + k * 102, 960 - hb, 262 + k * 102, 960), fill=(60, 30, 100))
            d.ellipse((540 - 220 * z, 830 - 90 * z, 540 + 220 * z, 830 + 60 * z), fill=ORANGE, outline=WHITE, width=6)
            d.rectangle((540 - 220 * z, 825, 540 + 220 * z, 960), fill=(200, 80, 50))
            for k in range(7):
                x = 540 + (k - 3) * 58 * z
                d.rectangle((x - 10, 850, x + 10, 950), fill=YEL if int(t * 5 + k) % 2 else WHITE)
            d.rectangle((166, 962, 914, 1046), fill=(34, 20, 60))
            q = prog(t, t0, SEND_T - t0)
            rrect(d, (200, 998, 880, 1012), 7, fill=(90, 80, 120)); rrect(d, (200, 998, 214 + 666 * q, 1012), 7, fill=RED)
        r = pop(t, t0 + 0.38 * L)
        if r > 0:
            rr = (290 + 14 * math.sin(t * 8)) * r
            d.ellipse((540 - rr, 860 - rr * .62, 540 + rr, 860 + rr * .62), outline=YEL, width=14)
        c = pop(t, t0 + 0.42 * L)
        if c > 0: chip(img, "¡ESE ES NUESTRO COLISEO!", 540, 1150, c, size=50, border=YEL)
    else:
        title(img, "POR LINKEDIN", t, SEND_T, size=104, color=GRN, glow=(0, 90, 40))
        lt = t - SEND_T
        phone(d, 540, 820, 520, 700)
        g = ease_out(prog(lt, 0.05, 0.3))
        if g > 0.05:
            yb = 640 + 60 * (1 - g)
            rrect(d, (330, yb, 770, yb + 190), 36, fill=(40, 110, 230))
            label(d, "¡Hola!", 550, yb + 60, 64, WHITE); rrect(d, (390, yb + 115, 710, yb + 133), 9, fill=(170, 205, 255)); rrect(d, (390, yb + 148, 610, yb + 166), 9, fill=(170, 205, 255))
        for k in range(3):
            if lt > 0.7:
                b = 18 * max(0, math.sin(t * 9 - k * 0.9))
                d.ellipse((330 + k * 56, 930 - b, 368 + k * 56, 968 - b), fill=(190, 180, 220))
        c = pop(lt, 1.0)
        if c > 0: chip(img, "PRIMERA REUNIÓN: FEBRERO DE 2024", 540, 1225, c, bg=(0, 60, 30), border=GRN, size=38)

def flash_alpha(t, events, dur=0.22):
    a = 0
    for e in events:
        if 0 <= t - e < dur: a = max(a, 1 - (t - e) / dur)
    return a

SCENE_CHANGES = [T[k] for k in KEYS[1:]]
SCENES = [scene_hook, scene_promesa, scene_uno, scene_dos, scene_tres, scene_rev]

def render(t):
    img = background(t)
    if t < T["promesa"]: dv = 0.4
    elif t < T["cta"]: dv = 0.4 + 0.25 * ease_out(prog(t, T["promesa"], 0.3))
    else: dv = 0.65 - 0.25 * ease_out(prog(t, T["cta"], 0.4))
    dim(img, dv)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if t >= T["cta"]: scene_hook(layer, t, base_t=T["cta"], loop=True)
    else:
        idx = max(i for i, k in enumerate(KEYS[:-1]) if i == 0 or t >= T[k])
        SCENES[idx](layer, t)
    dx, dy = shake(t, [STAMP_N, BAG_T[-1], SEND_T])
    img.paste(layer, (dx, dy), layer)
    sub = current_sub(t)
    if sub: caption(img, sub, t)
    fa = flash_alpha(t, [SEND_T])
    if fa > 0:
        img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(100 * fa))))
    return img.convert("RGB")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "render"
    if mode == "preview":
        times = [float(x) for x in sys.argv[2].split(",")]
        thumbs = []
        for tt in times:
            im = render(tt)
            th_ = im.resize((360, 640))
            ImageDraw.Draw(th_).text((10, 10), f"{tt:.1f}s", font=F(30), fill=YEL, stroke_width=3, stroke_fill=(0, 0, 0))
            thumbs.append(th_)
        cols = 3
        rows = math.ceil(len(thumbs) / cols)
        sheet = Image.new("RGB", (360 * cols, 640 * rows), (0, 0, 0))
        for i, th_ in enumerate(thumbs):
            sheet.paste(th_, ((i % cols) * 360, (i // cols) * 640))
        sheet.save(f"{BASE}/{sys.argv[3] if len(sys.argv) > 3 else 'sheet.png'}")
        print("ok")
    else:
        n = int(math.ceil(TOTAL * FPS))
        p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                              "-i", f"{BASE}/mix.wav", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                              "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", f"{BASE}/video.mp4"], stdin=subprocess.PIPE)
        for i in range(n):
            p.stdin.write(render(i / FPS).tobytes())
        p.stdin.close(); p.wait()
        print("render ok", n, "frames")
