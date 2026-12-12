"""AT Trading reel engine.
Usage: python3 engine/engine.py specs/<spec>.json out.mp4
Spec format: see README.md. Renders 1080x1920 30fps video + Hindi AI voice (with voice effect)
+ background music + SFX, all timed per scene.
"""
import json, math, os, random, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
BG = (10, 14, 24); GOLD = (245, 190, 60); GREEN = (40, 200, 120); RED = (235, 70, 80)
WHITE = (240, 242, 248); GREY = (130, 140, 160); PANEL = (25, 32, 50); BLUE = (80, 150, 255)
_fc = {}
def F(size, w="Bold"):
    k = (size, w)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(os.path.join(HERE, "fonts", f"Poppins-{w}.ttf"), size,
                                    layout_engine=ImageFont.Layout.RAQM)
    return _fc[k]
def ease(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
def A(c, a): return c + (max(0, min(255, int(255 * a))),)

def ctext(d, y, txt, font, fill, a=1.0, maxw=980):
    if a <= 0 or not txt: return y
    # auto-shrink to fit
    f = font
    while d.textlength(txt, font=f) > maxw and f.size > 26:
        f = F(f.size - 4, "Bold" if "Bold" in f.path else ("Medium" if "Medium" in f.path else "Regular"))
    w = d.textlength(txt, font=f)
    d.text(((W - w) / 2, y), txt, font=f, fill=A(fill, a))
    return y + f.size * 1.35

def T(d, x, y, txt, font, fill):
    w = d.textlength(txt, font=font); x = max(60, min(x, W - 70 - w)); d.text((x, y), txt, font=font, fill=fill)

def overlay(img, col, a):
    return Image.alpha_composite(img, Image.new("RGBA", (W, H), A(col, a)))

# ------------------------------------------------------------------ voice
VOICE = os.environ.get("REEL_VOICE", "hi_IN-pratham-medium")
VDIR = os.path.join(HERE, "..", ".voices")
def ensure_voice():
    os.makedirs(VDIR, exist_ok=True)
    spk = VOICE.split("-")[1]
    for ext in (".onnx", ".onnx.json"):
        p = os.path.join(VDIR, VOICE + ext)
        if not os.path.exists(p):
            url = f"https://huggingface.co/rhasspy/piper-voices/resolve/main/hi/hi_IN/{spk}/medium/{VOICE}{ext}"
            subprocess.run(["curl", "-sSL", "-o", p, url], check=True)
    return os.path.join(VDIR, VOICE + ".onnx")

def tts(text, out):
    model = ensure_voice()
    subprocess.run([sys.executable, "-m", "piper", "-m", model, "-f", out], input=text.encode(),
                   check=True, capture_output=True)
    d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out],
                             capture_output=True, text=True).stdout)
    return d / 1.04  # audio.py speeds the stock AI voice by 1.04

def dur(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                                capture_output=True, text=True).stdout)

def clone_all(scenes, tmp):
    """Owner's cloned voice (REEL_CLONE_PY + REEL_VOICE_REF set). Returns {scene_index: (wav, seconds)}; {} = fall back to stock voice."""
    py, ref = os.environ.get("REEL_CLONE_PY"), os.environ.get("REEL_VOICE_REF")
    if not (py and ref and os.path.exists(ref)):
        os.environ["REEL_VOICE_FX"] = "ai"; return {}
    idx = [k for k, sc in enumerate(scenes) if sc.get("voice")]
    lj = os.path.join(tmp, "lines.json"); json.dump([scenes[k]["voice"] for k in idx], open(lj, "w"), ensure_ascii=False)
    r = subprocess.run([py, os.path.join(HERE, "clone.py"), ref, lj, os.path.join(tmp, "c")], capture_output=True, text=True)
    out = {}
    for j, k in enumerate(idx):
        p = os.path.join(tmp, f"c_{j}.wav")
        if not os.path.exists(p):
            print("CLONE FAILED, using stock voice:", r.stderr[-800:]); os.environ["REEL_VOICE_FX"] = "ai"; return {}
        out[k] = (p, dur(p))
    os.environ["REEL_VOICE_FX"] = "own"; print("voice: owner clone"); return out

# ------------------------------------------------------------------ chart patterns
def make_pattern(kind, seed):
    """returns candles [o,h,l,c], annotations dict. Built for 'up' then mirrored for '_down'."""
    rnd = random.Random(seed)
    down = kind.endswith("_down"); base = kind.replace("_down", "").replace("_up", "")
    C = []; p = 100.0; ann = {}
    def add(d, wick=1.0):
        nonlocal p
        o = p; c = p + d + rnd.uniform(-0.25, 0.25)
        C.append([o, max(o, c) + rnd.uniform(0.2, wick), min(o, c) - rnd.uniform(0.2, wick), c]); p = c
    if base == "sweep":
        for d in [-1.5, -1, .5, -2, -1, 1, -1.5, -.5, .5, -1, 1, -.5, 0, -.5, .5, -1]: add(d * 1.2)
        lvl = min(c[3] for c in C) - 1.0
        for c in C: c[2] = max(c[2], lvl + 0.3)
        for i in (5, 10, 14): C[i][2] = lvl + rnd.uniform(0, .2)
        o = C[-1][3]; C.append([o, o + .6, lvl - 4.5, o - .6]); ann["sweep_i"] = len(C) - 1; p = C[-1][3]
        for d in [2.5, 3, 2, 3.5, 2.5, 3]: add(d)
        ann["level"] = lvl; ann["choch_i"] = ann["sweep_i"] + 3
    elif base == "fvg":
        for d in [.8, -.5, .7, -.3, .6, -.4]: add(d)
        a = len(C); add(1.0, .4); add(6.5, .3); add(1.2, .4)
        ann["fvg"] = (a + 1, C[a][1], C[a + 2][2])  # gap between candle a high and a+2 low
        for d in [-1.2, -1.5, -.8]: add(d, .5)
        ann["tap_i"] = len(C) - 1
        for d in [2, 2.5, 3, 2.2, 2.8]: add(d)
    elif base == "ob":
        for d in [.6, -.4, .5, -.3, -.8]: add(d)
        ann["ob_i"] = len(C) - 1
        for d in [3, 3.5, 2.5, 1.5]: add(d)
        for d in [-1.5, -2, -2.5, -1.4]: add(d, .5)
        ann["tap_i"] = len(C) - 1
        for d in [2.5, 3, 2.4, 3.2]: add(d)
    elif base == "bos":
        seq = [2, 2.5, 1.5, -1.5, -1.2, 2.5, 3, 2, -1.8, -1.2, 2.8, 3, 2.2, -1.5, -1, 3, 2.5]
        for d in seq: add(d)
        highs = []
        for i in range(1, len(C) - 1):
            if C[i][1] > C[i - 1][1] and C[i][1] > C[i + 1][1]: highs.append(i)
        ann["bos"] = highs[:3]
    elif base == "breakout":
        mid = 100
        for k in range(12):
            target = mid + (3 if k % 4 < 2 else -3)
            add((target - p) * .6)
        ann["range"] = (0, 11, max(c[1] for c in C), min(c[2] for c in C))
        for d in [3, 4, 2.5]: add(d)
        for d in [-2, -2.2]: add(d, .5)
        ann["retest_i"] = len(C) - 1
        for d in [3, 2.5, 3.5, 2.8]: add(d)
    if down:
        for c in C:
            o, h, l, cl = c; c[:] = [200 - o, 200 - l, 200 - h, 200 - cl]
        if "level" in ann: ann["level"] = 200 - ann["level"]
        if "fvg" in ann: i, a_, b_ = ann["fvg"]; ann["fvg"] = (i, 200 - a_, 200 - b_)
        if "range" in ann: i0, i1, hi, lo = ann["range"]; ann["range"] = (i0, i1, 200 - lo, 200 - hi)
    ann["down"] = down
    return C, ann

class Chart:
    X0, X1, Y0, Y1 = 70, 1010, 620, 1360
    def __init__(self, kind, seed):
        self.C, self.ann = make_pattern(kind, seed); self.N = len(self.C)
        self.lo = min(c[2] for c in self.C) - 2; self.hi = max(c[1] for c in self.C) + 2
    def y(self, v): return self.Y1 - (v - self.lo) / (self.hi - self.lo) * (self.Y1 - self.Y0)
    def x(self, i): return self.X0 + 25 + i * (self.X1 - self.X0 - 50) / max(1, self.N - 1)

def draw_chart(img, d, ch, prog, labels, t_local, a_all):
    """prog: 0..1 reveal. returns img (may be replaced by flash)."""
    zones = []
    for yy in range(Chart.Y0, Chart.Y1 + 1, 74):
        d.line((Chart.X0, yy, Chart.X1, yy), fill=(255, 255, 255, int(14 * a_all)))
    shown = prog * ch.N
    for i, (o, h, l, c) in enumerate(ch.C):
        k = shown - i
        if k <= 0: break
        a = ease(k) * a_all; col = GREEN if c >= o else RED; x = ch.x(i)
        d.line((x, ch.y(h), x, ch.y(l)), fill=A(col, a), width=5)
        top, bot = ch.y(max(o, c)), ch.y(min(o, c))
        if bot - top < 4: bot = top + 4
        d.rectangle((x - 15, top, x + 15, bot), fill=A(col, a))
    an = ch.ann; vis = lambda i: shown > i + 1
    lab = labels or {}
    up = not an["down"]; acc = GREEN if up else RED
    if "level" in an and shown > 6:
        a = ease((shown - 6) / 3) * a_all; yv = ch.y(an["level"])
        xe = Chart.X0 + (ch.x(an["sweep_i"]) + 40 - Chart.X0) * a
        for xx in range(Chart.X0, int(xe), 28): d.line((xx, yv, min(xx + 16, xe), yv), fill=A(GOLD, a), width=4)
        d.text((Chart.X0 + 10, yv + (12 if up else -56)), lab.get("level", "Liquidity"), font=F(34), fill=A(GOLD, a))
    if "sweep_i" in an and vis(an["sweep_i"]):
        i = an["sweep_i"]; x = ch.x(i); yv = ch.y(ch.C[i][2] if up else ch.C[i][1])
        r = 36 + 6 * math.sin(t_local * 6); d.ellipse((x - r, yv - r, x + r, yv + r), outline=A(RED, a_all), width=6)
        T(d, x - 250, yv - 30, lab.get("sweep", "SWEEP!"), font=F(46), fill=A(RED, a_all))
    if "choch_i" in an and vis(an["choch_i"]):
        i = an["choch_i"]; yv = ch.y(ch.C[i][3])
        d.line((ch.x(i - 1), yv, Chart.X1 - 10, yv), fill=A(acc, a_all), width=4)
        d.text((Chart.X0 + 330, yv + (-70 if up else 20)), lab.get("choch", "CHoCH"), font=F(40), fill=A(acc, a_all))
    if "fvg" in an and vis(an["fvg"][0] + 1):
        i, a_, b_ = an["fvg"]; y1, y2 = sorted((ch.y(a_), ch.y(b_)))
        zones.append(((ch.x(i - 1), y1, Chart.X1, y2), (80, 150, 255, int(70 * a_all)), A(BLUE, a_all)))
        T(d, ch.x(i - 1) + 10, y1 - 52, lab.get("fvg", "FVG"), font=F(38), fill=A(BLUE, a_all))
    if "ob_i" in an and vis(an["ob_i"] + 2):
        i = an["ob_i"]; o, h, l, c = ch.C[i]; y1, y2 = sorted((ch.y(h), ch.y(l)))
        zones.append(((ch.x(i) - 20, y1, Chart.X1, y2), (245, 190, 60, int(60 * a_all)), A(GOLD, a_all)))
        T(d, ch.x(i) + 30, y2 + 8 if up else y1 - 52, lab.get("ob", "Order Block"), font=F(38), fill=A(GOLD, a_all))
    if "tap_i" in an and vis(an["tap_i"]):
        i = an["tap_i"]; x = ch.x(i); yv = ch.y(ch.C[i][2] if up else ch.C[i][1])
        r = 30 + 5 * math.sin(t_local * 6); d.ellipse((x - r, yv - r, x + r, yv + r), outline=A(acc, a_all), width=5)
        d.text((x + 40, yv + (10 if up else -60)), lab.get("tap", "Entry"), font=F(40), fill=A(acc, a_all))
    if "bos" in an:
        for j, i in enumerate(an["bos"]):
            if vis(i + 3):
                yv = ch.y(ch.C[i][1]); d.line((ch.x(i), yv, ch.x(min(ch.N - 1, i + 4)), yv), fill=A(GOLD, a_all), width=3)
                T(d, ch.x(i) - 10, yv - 50, lab.get("bos", "BOS"), font=F(32), fill=A(GOLD, a_all))
    if "range" in an and shown > 10:
        i0, i1, hi, lo = an["range"]; a = ease((shown - 10) / 2) * a_all
        d.rectangle((ch.x(i0) - 20, ch.y(hi), ch.x(i1) + 20, ch.y(lo)), outline=A(GOLD, a), width=3)
        d.text((ch.x(i0), ch.y(hi) - 52), lab.get("range", "Range"), font=F(36), fill=A(GOLD, a))
    if "retest_i" in an and vis(an["retest_i"]):
        i = an["retest_i"]; x = ch.x(i); yv = ch.y(ch.C[i][2] if up else ch.C[i][1])
        d.text((x + 30, yv + (10 if up else -60)), lab.get("retest", "Retest = Entry"), font=F(38), fill=A(acc, a_all))
    if zones:
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(layer)
        for box, fill, outl in zones: ld.rectangle(box, fill=fill, outline=outl, width=3)
        img.alpha_composite(layer)
    return img

# ------------------------------------------------------------------ scenes
def scene_frame(img, d, sc, tl, dur, ctx):
    fin = ease(tl / 0.45); fout = 1 - ease((tl - (dur - 0.35)) / 0.35) if not sc.get("hold") else 1
    a = fin * fout; slide = 50 * (1 - fin)
    typ = sc["type"]
    if typ == "hook":
        y = 330 + slide
        for i, ln in enumerate(sc.get("lines", [])):
            ai = ease((tl - 0.15 * i) / 0.45) * fout
            y = ctext(d, y + 40 * (1 - ai), ln, F(78), GOLD if i % 2 else WHITE, ai) - 40 * (1 - ai)
        if sc.get("sub"): ctext(d, y + 30, sc["sub"], F(42, "Medium"), GREY, a)
        if sc.get("big"):  # big number / emoji-free badge
            s = 1 + 0.06 * math.sin(tl * 5)
            f = F(int(150 * s)); ctext(d, 1000, sc["big"], f, GOLD, a)
    elif typ == "chart":
        ctext(d, 280 + slide, sc.get("title", ""), F(66), GOLD, a)
        ctext(d, 380 + slide, sc.get("sub", ""), F(40, "Medium"), WHITE, a)
        ch = ctx.setdefault(id(sc), Chart(sc["pattern"], sc.get("seed", 7)))
        prog = min(1, tl / max(1.0, dur * 0.8))
        img = draw_chart(img, d, ch, prog, sc.get("labels"), tl, fout); d = ImageDraw.Draw(img, "RGBA")
        if sc.get("note"):
            na = ease((tl - dur * 0.45) / 0.5) * fout
            if na > 0:
                f = F(36); w = d.textlength(sc["note"], font=f)
                x = (W - w - 40) / 2
                d.rounded_rectangle((x, 1420 + 30 * (1 - na), x + w + 40, 1480 + 30 * (1 - na)), 22, fill=A(GOLD, na))
                d.text((x + 20, 1428 + 30 * (1 - na)), sc["note"], font=f, fill=A(BG, na))
    elif typ == "points":
        ctext(d, 300 + slide, sc.get("title", ""), F(68), GOLD, a)
        y = 520
        pts = sc.get("points", []); step = max(0.6, (dur - 1.2) / max(1, len(pts)))
        for i, ptxt in enumerate(pts):
            ai = ease((tl - 0.5 - i * step) / 0.4) * fout
            if ai > 0:
                xo = 60 * (1 - ai)
                d.rounded_rectangle((70 + xo, y, 1010 + xo, y + 150), 30, fill=A(PANEL, ai * 0.95))
                d.ellipse((100 + xo, y + 45, 160 + xo, y + 105), fill=A(GREEN, ai))
                d.line((115 + xo, y + 77, 128 + xo, y + 90, 147 + xo, y + 62), fill=A(BG, ai), width=7)
                f = F(42)
                while d.textlength(ptxt, font=f) > 780 and f.size > 28: f = F(f.size - 3)
                d.text((190 + xo, y + 75 - f.size * 0.7), ptxt, font=f, fill=A(WHITE, ai))
            y += 185
    elif typ == "signal":   # sample signal card (format demo, not a real result)
        ctext(d, 300 + slide, sc.get("title", "AI Agent Signal"), F(66), GOLD, a)
        cy = 520 + slide; s = sc.get("card", {})
        d.rounded_rectangle((110, cy, 970, cy + 760), 44, fill=A(PANEL, a), outline=A(GOLD, a * .8), width=3)
        d.text((160, cy + 50), s.get("symbol", "XAUUSD"), font=F(64), fill=A(WHITE, a))
        side = s.get("side", "BUY"); col = GREEN if side == "BUY" else RED
        d.rounded_rectangle((690, cy + 55, 920, cy + 135), 30, fill=A(col, a))
        d.text((735 if side == "BUY" else 720, cy + 62), side, font=F(52), fill=A(BG, a))
        rows = s.get("rows", [["Entry", "Zone"], ["SL", "Risk defined"], ["TP", "Target"]])
        for i, (k, v) in enumerate(rows):
            ai = ease((tl - 0.6 - 0.45 * i) / 0.4) * fout
            yy = cy + 200 + i * 130
            d.line((160, yy - 15, 920, yy - 15), fill=(255, 255, 255, int(30 * ai)))
            d.text((160, yy + 10), k, font=F(44, "Medium"), fill=A(GREY, ai))
            d.text((480, yy + 10), v, font=F(44), fill=A(WHITE, ai))
        pulse = 0.5 + 0.5 * math.sin(tl * 4)
        d.ellipse((160, cy + 680, 186, cy + 706), fill=A(GREEN, a * (0.4 + 0.6 * pulse)))
        d.text((205, cy + 668), s.get("footer", "Live AI Agent • Gold / BTC / ETH / Oil"), font=F(32, "Medium"), fill=A(GREY, a))
        ctext(d, cy + 800, "Sample format - not a trade call", F(30, "Regular"), GREY, a)
    elif typ == "product":  # product card: cover image + price + bullets (KaamKit)
        ctext(d, 250 + slide, sc.get("title", ""), F(62), GOLD, a)
        p = sc.get("image")
        if p:
            key = ("img", p)
            if key not in ctx:
                path = p if os.path.isabs(p) else os.path.join(HERE, "..", p)
                im = Image.open(path).convert("RGBA"); r = 860 / im.width
                ctx[key] = im.resize((860, int(im.height * r)))
            im = ctx[key]; s = 0.85 + 0.15 * ease(tl / 0.6)
            iw, ih = int(im.width * s), int(im.height * s)
            im2 = im.resize((iw, ih)); im2.putalpha(im2.getchannel("A").point(lambda v: int(v * a)))
            img.alpha_composite(im2, ((W - iw) // 2, 380 + int(slide)))
            d = ImageDraw.Draw(img, "RGBA"); y = 380 + 645 + 40
        else:
            y = 420
        pa = ease((tl - 0.5) / 0.4) * fout
        price = sc.get("price", ""); mrp = sc.get("mrp", "")
        f = F(int(96 * (1 + 0.05 * math.sin(tl * 5)))); pw = d.textlength(price, font=f)
        fm = F(54, "Medium"); mw = d.textlength(mrp, font=fm) if mrp else 0
        x0 = (W - pw - (mw + 40 if mrp else 0)) / 2
        d.text((x0, y), price, font=f, fill=A(GREEN, pa))
        if mrp:
            mx = x0 + pw + 40; d.text((mx, y + 30), mrp, font=fm, fill=A(GREY, pa))
            d.line((mx - 4, y + 62, mx + mw + 4, y + 62), fill=A(RED, pa), width=5)
        y += 150
        for i, b in enumerate(sc.get("bullets", [])[:3]):
            bi = ease((tl - 0.9 - 0.35 * i) / 0.35) * fout
            y = ctext(d, y, b, F(44, "Medium"), WHITE, bi)
        if sc.get("url"):
            ua = ease((tl - 1.6) / 0.4) * fout; f = F(50); t = sc["url"]; tw = d.textlength(t, font=f)
            by = 1640 + 8 * math.sin(tl * 5)
            d.rounded_rectangle(((W - tw) / 2 - 50, by, (W + tw) / 2 + 50, by + 100), 50, fill=A(GOLD, ua))
            d.text(((W - tw) / 2, by + 18), t, font=f, fill=A(BG, ua))
    elif typ == "cta":
        s = 1 + 0.04 * math.sin(tl * 4)
        ctext(d, 520 + slide, sc.get("line1", "Follow @tradar_akshay"), F(int(70 * s)), GOLD, a)
        ctext(d, 640 + slide, sc.get("line2", "रोज Gold setups • मराठी / हिंदी"), F(46, "Medium"), WHITE, a)
        ctext(d, 730 + slide, sc.get("line3", "AI Agent signals: algoattrading.com"), F(46, "Medium"), WHITE, a)
        # animated arrow / button
        ba = ease((tl - 0.6) / 0.4) * fout
        bw = 640; bx = (W - bw) / 2; by = 900 + 10 * math.sin(tl * 5)
        d.rounded_rectangle((bx, by, bx + bw, by + 120), 60, fill=A(GOLD, ba))
        f = F(48); t = sc.get("button", "FOLLOW करा"); tw = d.textlength(t, font=f)
        d.text(((W - tw) / 2, by + 28), t, font=f, fill=A(BG, ba))
    return img


# ------------------------------------------------------------------ visual styles
# "gold" (default, floating gold dust), "neon" (synthwave grid), "market" (scrolling candle wall + ticker tape),
# "glass" (soft moving colour blobs). Each style also sets default colours unless the spec has its own "theme".
STYLE_COLORS = {
    "gold":   {"bg": (10, 14, 24), "accent": (245, 190, 60), "panel": (25, 32, 50)},
    "neon":   {"bg": (12, 6, 30), "accent": (0, 230, 255), "panel": (30, 16, 60)},
    "market": {"bg": (6, 16, 12), "accent": (60, 230, 140), "panel": (16, 36, 28)},
    "glass":  {"bg": (14, 18, 40), "accent": (255, 120, 90), "panel": (34, 40, 80)},
}
_bgc = {}
def _grad(top, bot):
    import numpy as np
    k = ("g", top, bot)
    if k not in _bgc:
        a = np.linspace(0, 1, H)[:, None, None]
        arr = (np.array(top)[None, None, :] * (1 - a) + np.array(bot)[None, None, :] * a).astype("uint8")
        arr = np.repeat(arr, W, axis=1)
        _bgc[k] = Image.fromarray(np.dstack([arr, np.full((H, W, 1), 255, "uint8")]), "RGBA")
    return _bgc[k]

def _blob(col, r):
    from PIL import ImageFilter
    k = ("b", col, r)
    if k not in _bgc:
        s = Image.new("RGBA", (r // 2, r // 2), (0, 0, 0, 0)); dd = ImageDraw.Draw(s)
        dd.ellipse((r // 8, r // 8, r * 3 // 8, r * 3 // 8), fill=col + (150,))
        _bgc[k] = s.filter(ImageFilter.GaussianBlur(r // 14)).resize((r, r), Image.BILINEAR)
    return _bgc[k]

def _candle_wall():
    k = ("wall",)
    if k not in _bgc:
        rnd = random.Random(3); w = W * 2
        im = Image.new("RGBA", (w, 900), (0, 0, 0, 0)); dd = ImageDraw.Draw(im); p = 450.0
        for i in range(w // 36):
            o = p; c = p + rnd.uniform(-40, 40) + (450 - p) * 0.08
            hi = min(o, c) - rnd.uniform(5, 40); lo = max(o, c) + rnd.uniform(5, 40)
            col = (60, 230, 140, 55) if c < o else (235, 70, 80, 45)
            x = i * 36 + 18; dd.line((x, hi, x, lo), fill=col, width=3)
            dd.rectangle((x - 11, min(o, c), x + 11, max(o, c) + 2), fill=col); p = c
        _bgc[k] = im
    return _bgc[k]

def draw_bg(t, style):
    if style == "neon":
        img = _grad((12, 6, 30), (60, 10, 80)).copy()
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        hz = 1480
        for r, a in ((230, 35), (170, 45), (120, 60)):
            d.ellipse((W / 2 - r, hz - r - 40, W / 2 + r, hz + r - 40), fill=(255, 60, 160, a))
        for i in range(1, 14):   # perspective floor lines scrolling toward viewer
            z = (i - (t * 1.4) % 1) / 13; y = hz + (H - hz) * z * z
            d.line((0, y, W, y), fill=(0, 230, 255, int(25 + 110 * z)), width=2)
        for i in range(-10, 11):
            d.line((W / 2 + i * 40, hz, W / 2 + i * 260, H), fill=(0, 230, 255, 60), width=2)
        d.line((0, hz, W, hz), fill=(0, 230, 255, 140), width=3)
        for k in range(30):
            px = (k * 337) % W; py = (k * 211) % (hz - 200); a = int(60 + 60 * math.sin(t * 3 + k))
            d.ellipse((px - 2, py - 2, px + 2, py + 2), fill=(255, 255, 255, a))
        img.alpha_composite(lay)
        return img
    if style == "market":
        img = _grad((6, 16, 12), (4, 30, 22)).copy(); wall = _candle_wall()
        off = int(t * 60) % W
        img.alpha_composite(wall.crop((off, 0, off + W, 900)), (0, 560))
        d = ImageDraw.Draw(img, "RGBA")
        d.rectangle((0, 1760, W, 1820), fill=(0, 0, 0, 160))
        tape = "   XAUUSD  •  BTCUSD  •  ETHUSD  •  USOIL  •  XAGUSD  •  SMC  •  ICT  •  RISK FIRST   "
        f = F(30, "Medium"); tw = d.textlength(tape, font=f); x0 = -(t * 140) % tw
        for rep in range(3):
            d.text((x0 - tw + rep * tw, 1772), tape, font=f, fill=(60, 230, 140, 200))
        return img
    if style == "glass":
        img = _grad((14, 18, 40), (40, 20, 60)).copy()
        for k, (col, r, sx, sy, ph) in enumerate([((255, 120, 90), 900, 300, 500, 0), ((80, 140, 255), 1000, 800, 1200, 2),
                                                   ((180, 90, 255), 800, 200, 1500, 4)]):
            b = _blob(col, r)
            x = int(sx + 180 * math.sin(t * 0.5 + ph) - r / 2); y = int(sy + 150 * math.cos(t * 0.4 + ph) - r / 2)
            img.paste(b, (x, y), b)
        return img
    img = Image.new("RGBA", (W, H), A(BG, 1)); d = ImageDraw.Draw(img, "RGBA")
    for k in range(40):
        px = (k * 263 + 37) % W; py = (k * 491 + 1920 - t * (20 + k % 5 * 12)) % H; rr = 2 + k % 3
        d.ellipse((px - rr, py - rr, px + rr, py + rr), fill=GOLD + (25 + k % 4 * 10,))
    return img

def draw_wipe(d, tl, style):
    """accent band sweeping across at each scene start"""
    if style == "gold" or tl > 0.4: return
    k = tl / 0.4; x = -400 + k * (W + 800)
    d.polygon([(x - 300, 0), (x, 0), (x - 700, H), (x - 1000, H)], fill=A(GOLD, 0.35 * (1 - k)))

def apply_theme(spec):
    """Optional per-spec branding: {"theme": {"bg": [r,g,b], "accent": [r,g,b], "panel": [r,g,b]}}. Defaults = AT Trading."""
    global BG, GOLD, PANEL
    th = dict(STYLE_COLORS.get(spec.get("style", "gold"), {}))
    th.update(spec.get("theme") or {})
    if th.get("bg"): BG = tuple(th["bg"])
    if th.get("accent"): GOLD = tuple(th["accent"])
    if th.get("panel"): PANEL = tuple(th["panel"])

def build(spec, out):
    apply_theme(spec)
    tmp = tempfile.mkdtemp()
    scenes = spec["scenes"]; plan_v = []; plan_s = []; t0 = 0.0
    cloned = clone_all(scenes, tmp)
    for k, sc in enumerate(scenes):
        vd = 0
        if sc.get("voice"):
            if k in cloned: vp, vd = cloned[k]
            else: vp = os.path.join(tmp, f"v{k}.wav"); vd = tts(sc["voice"], vp)
            plan_v.append([t0 + 0.35, vp])
        dur = max(sc.get("min", 3.0), vd + 1.0)
        if sc["type"] == "cta": dur = max(dur, 4.5)
        sc["_t0"] = t0; sc["_dur"] = dur
        plan_s.append([max(0, t0 - 0.1), "whoosh"])
        if sc["type"] == "chart":
            ch = Chart(sc["pattern"], sc.get("seed", 7)); sc["_n"] = ch.N
            prog_dur = max(1.0, dur * 0.8)
            for i in range(ch.N): plan_s.append([t0 + prog_dur * (i + 0.5) / ch.N, "tick"])
            an = ch.ann
            for key, snd in (("sweep_i", "impact"), ("choch_i", "rise"), ("tap_i", "ding"), ("retest_i", "ding")):
                if key in an:
                    ts = t0 + prog_dur * (an[key] + 1) / ch.N; plan_s.append([ts, snd])
                    sc.setdefault("_flash", []).append((ts - t0, RED if snd == "impact" else GREEN))
            if sc.get("note"): plan_s.append([t0 + dur * 0.45, "pop"])
        elif sc["type"] == "points":
            step = max(0.6, (dur - 1.2) / max(1, len(sc.get("points", []))))
            for i in range(len(sc.get("points", []))): plan_s.append([t0 + 0.5 + i * step, "pop"])
        elif sc["type"] == "signal":
            for i in range(3): plan_s.append([t0 + 0.6 + 0.45 * i, "pop"])
        elif sc["type"] == "product":
            plan_s.append([t0 + 0.5, "impact"]); plan_s.append([t0 + 0.9, "ding"])
            for i in range(len(sc.get("bullets", [])[:3])): plan_s.append([t0 + 0.9 + 0.35 * i, "pop"])
        elif sc["type"] == "cta":
            plan_s.append([t0 + 0.6, "ding"])
        t0 += dur
    total = t0
    scenes[-1]["hold"] = True
    wav = os.path.join(tmp, "mix.wav")
    subprocess.run([sys.executable, os.path.join(HERE, "audio.py"), str(total), json.dumps(plan_v),
                    json.dumps(plan_s), wav], check=True)
    vid = os.path.join(tmp, "v.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast",
                           "-crf", "20", "-pix_fmt", "yuv420p", vid], stdin=subprocess.PIPE)
    ctx = {}; tag = spec.get("tag", "XAUUSD  •  SMC")
    for fi in range(int(total * FPS)):
        t = fi / FPS
        img = draw_bg(t, spec.get("style", "gold")); d = ImageDraw.Draw(img, "RGBA")
        sc_now = next(s for s in reversed(scenes) if s["_t0"] <= t)
        draw_wipe(d, t - sc_now["_t0"], spec.get("style", "gold"))
        d.rectangle((0, 0, W * t / total, 10), fill=A(GOLD, 1))
        d.text((60, 70), spec.get("brand", "AT TRADING"), font=F(34), fill=A(GOLD, 1))
        d.text((60, 112), tag, font=F(28, "Medium"), fill=A(GREY, 1))
        sc = next(s for s in reversed(scenes) if s["_t0"] <= t)
        tl = t - sc["_t0"]
        img = scene_frame(img, d, sc, tl, sc["_dur"], ctx)
        for (ft, col) in sc.get("_flash", []):
            if ft < tl < ft + 0.35:
                k = 1 - (tl - ft) / 0.35; img = overlay(img, col, 0.28 * k)
                if col == RED:
                    img = img.transform(img.size, Image.AFFINE, (1, 0, 12 * k * math.sin(t * 90), 0, 1, 8 * k * math.cos(t * 70)))
        d = ImageDraw.Draw(img, "RGBA")
        ctext(d, 1840, spec.get("footer", "Educational only • Not financial advice"), F(28, "Regular"), GREY, 1)
        ff.stdin.write(img.convert("RGB").tobytes())
    ff.stdin.close()
    if ff.wait() != 0: raise SystemExit("ffmpeg video failed")
    tmpout = out[:-4] + ".tmp.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", vid, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", tmpout], check=True)
    os.replace(tmpout, out)
    print(f"OK {out} {total:.1f}s")

def stills(spec, prefix):
    """render one frame from the middle of each scene for a visual check"""
    apply_theme(spec); ctx = {}; t0 = 0
    for k, sc in enumerate(spec["scenes"]):
        img = draw_bg(5.5, spec.get("style", "gold")); d = ImageDraw.Draw(img, "RGBA")
        d.text((60, 70), spec.get("brand", "AT TRADING"), font=F(34), fill=A(GOLD, 1))
        img = scene_frame(img, d, sc, 5.5, 6.0, ctx); img.convert("RGB").resize((360, 640)).save(f"{prefix}_{k}.png")

if __name__ == "__main__":
    spec = json.load(open(sys.argv[1]))
    if len(sys.argv) > 3 and sys.argv[3] == "stills": stills(spec, sys.argv[2])
    else: build(spec, sys.argv[2])
