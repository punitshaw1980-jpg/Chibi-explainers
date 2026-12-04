import cv2, numpy as np, json, math, re
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 720, 1280, 30
INK = (21, 21, 25); ORANGE = (255, 154, 61); PINK = (255, 79, 123)
PURPLE = (123, 92, 255); TEAL = (24, 197, 176); YEL = (255, 216, 77)
WHITE = (255, 255, 255); GREY = (150, 152, 165); GREEN = (46, 190, 110)
BGC = (238, 240, 250); DOT = (214, 218, 236)
import os, glob
def _find(cands):
    for c in cands:
        if os.path.exists(c): return c
    for pat in cands:
        g = glob.glob('/usr/share/fonts/**/' + os.path.basename(pat), recursive=True)
        if g: return g[0]
    raise FileNotFoundError('font not found: ' + cands[0])
FB = _find(['/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'])
FD = _find(['/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'])
FM = _find(['/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf'])

_fc = {}
def font(size, path=FB):
    k = (int(size), path)
    if k not in _fc: _fc[k] = ImageFont.truetype(path, int(size))
    return _fc[k]

_poppins_cmap = None
def has_glyph(ch):
    global _poppins_cmap
    if _poppins_cmap is None:
        from fontTools.ttLib import TTFont
        _poppins_cmap = TTFont(FB).getBestCmap()
    return ord(ch) in _poppins_cmap

def tlen(text, size):
    return sum(font(size, FB if has_glyph(c) else FD).getlength(c) for c in text)

# ---------- easing ----------
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def smooth(x):
    x = clamp(x); return x * x * x * (x * (x * 6 - 15) + 10)
def out_back(x, s=1.9):
    x = clamp(x) - 1; return 1 + (s + 1) * x ** 3 + s * x ** 2
def pop(t, t0, dur=0.26):
    if t < t0: return 0.0, 0.0
    x = (t - t0) / dur
    return max(0.0, out_back(x)), clamp(x * 3)

# ---------- supersampled drawing ----------
class SD:
    def __init__(self, w, h, k=3):
        self.k = k; self.im = Image.new('RGBA', (w * k, h * k), (0, 0, 0, 0)); self.d = ImageDraw.Draw(self.im); self.w, self.h = w, h
    def rrect(self, x0, y0, x1, y1, r, fill=None, outline=None, width=0):
        k = self.k
        self.d.rounded_rectangle([x0 * k, y0 * k, x1 * k, y1 * k], r * k, fill=fill, outline=outline, width=int(width * k))
    def ellipse(self, x0, y0, x1, y1, fill=None, outline=None, width=0):
        k = self.k; self.d.ellipse([x0 * k, y0 * k, x1 * k, y1 * k], fill=fill, outline=outline, width=int(width * k))
    def poly(self, pts, fill=None, outline=None):
        k = self.k; self.d.polygon([(x * k, y * k) for x, y in pts], fill=fill, outline=outline)
    def line(self, pts, fill, width, joint='curve'):
        k = self.k; self.d.line([(x * k, y * k) for x, y in pts], fill=fill, width=int(width * k), joint=joint)
    def text(self, x, y, txt, size, fill, anchor='l', path=None):
        # anchor: l / m / r horizontal, vertical centre at y
        k = self.k; total = tlen(txt, size) if path is None else font(size, path).getlength(txt)
        cx = x - (total if anchor == 'r' else total / 2 if anchor == 'm' else 0)
        for c in txt:
            f = font(size * k, path or (FB if has_glyph(c) else FD))
            self.d.text((cx * k, y * k), c, font=f, fill=fill, anchor='lm')
            cx += (f.getlength(c) / k)
    def out(self):
        return self.im.resize((self.w, self.h), Image.LANCZOS)

def blit(canvas, spr, cx, cy, s=1.0, a=1.0, rot=0):
    if s <= 0.02 or a <= 0.01: return
    w, h = spr.size; nw, nh = max(1, int(w * s)), max(1, int(h * s))
    im = spr if (nw == w and nh == h) else spr.resize((nw, nh), Image.BICUBIC)
    if rot: im = im.rotate(rot, expand=True, resample=Image.BICUBIC)
    if a < 1:
        al = im.getchannel('A').point(lambda v: int(v * a)); im = im.copy(); im.putalpha(al)
    canvas.paste(im, (int(cx - im.width / 2), int(cy - im.height / 2)), im)

def card_sprite(w, h, fill=WHITE, r=24, bw=4, sh=7, content=None, border=INK):
    pad = 3
    sd = SD(w + sh + pad * 2, h + sh + pad * 2)
    sd.rrect(pad + sh, pad + sh, pad + sh + w, pad + sh + h, r, fill=border)
    sd.rrect(pad, pad, pad + w, pad + h, r, fill=fill, outline=border, width=bw)
    if content: content(sd, pad, pad)
    return sd.out()

def pill_sprite(text, bg=ORANGE, fg=INK, size=24, px=18, py=9, border=INK, bw=3, path=None):
    tw = int(tlen(text, size)) if path is None else int(font(size, path).getlength(text))
    w, h = tw + px * 2, int(size * 1.0 + py * 2 + 4)
    sd = SD(w + 8, h + 8)
    sd.rrect(5, 5, 5 + w, 5 + h, h / 2, fill=border)
    sd.rrect(1, 1, 1 + w, 1 + h, h / 2, fill=bg, outline=border, width=bw)
    sd.text(1 + w / 2, 1 + h / 2 + 1, text, size, fg, 'm', path)
    return sd.out()

def check_sprite(size=64, col=GREEN):
    sd = SD(size + 8, size + 8)
    sd.ellipse(5, 5, 5 + size, 5 + size, fill=INK)
    sd.ellipse(1, 1, 1 + size, 1 + size, fill=col, outline=INK, width=3)
    s = size
    sd.line([(1 + s * .27, 1 + s * .52), (1 + s * .44, 1 + s * .69), (1 + s * .74, 1 + s * .33)], WHITE, s * .12)
    return sd.out()

def heart_sprite(size=300, col=PINK):
    sd = SD(size + 20, size + 20, k=2)
    pts = []
    for i in range(361):
        a = math.radians(i)
        x = 16 * math.sin(a) ** 3
        y = 13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)
        pts.append((size / 2 + 10 + x * size / 36, size / 2 + 6 - y * size / 36))
    sd.poly([(x + 6, y + 7) for x, y in pts], fill=INK)
    sd.poly(pts, fill=col)
    sd.line(pts + [pts[0]], INK, 5)
    return sd.out()

def star_sprite(size=40, col=YEL):
    sd = SD(size, size)
    c = size / 2; pts = []
    for i in range(8):
        r = c if i % 2 == 0 else c * 0.28
        a = math.radians(i * 45 - 90); pts.append((c + r * math.cos(a), c + r * math.sin(a)))
    sd.poly(pts, fill=col)
    return sd.out()

# ---------- headline ----------
def wrap_segments(segs, size, maxw):
    toks = []
    for text, col in segs:
        for wd in re.findall(r'\s*\S+\s*', text):
            toks.append((wd, col))
    lines = [[]]; cur = 0
    for wd, col in toks:
        l = tlen(wd.rstrip(), size)
        if cur + l > maxw and lines[-1]:
            lines.append([]); cur = 0
        lines[-1].append((wd, col)); cur += tlen(wd, size)
    return lines

def headline_sprite(segs, kicker, maxw):
    return headline_sprite2(segs, kicker, maxw)[0]

def headline_sprite2(segs, kicker, maxw):
    for size in (46, 42, 38, 35):
        lines = wrap_segments(segs, size, maxw)
        if len(lines) == 1: break
    if len(lines) > 1: size = 38; lines = wrap_segments(segs, size, maxw)
    lh = int(size * 1.22)
    sd = SD(W, 40 + lh * len(lines) + 14, k=2)
    if kicker: sd.text(40, 14, kicker, 21, PURPLE, 'l', FM)
    rects = []
    for li, ln in enumerate(lines):
        x = 40
        for wd, col in ln:
            sd.text(x, 40 + li * lh + lh / 2, wd, size, col, 'l')
            if col != TEXT_BASE:
                x1 = x + tlen(wd.rstrip(), size); x0 = x + (tlen(wd, size) - tlen(wd.lstrip(), size))
                rects.append((x0, x1, 40 + li * lh + lh / 2 + size * 0.62, col))
            x += tlen(wd, size)
    return sd.out(), rects

def step_badge(n, total=7):
    sd = SD(110, 120)
    sd.rrect(14, 14, 90, 90, 18, fill=INK)
    sd.rrect(8, 8, 84, 84, 18, fill=ORANGE, outline=INK, width=4)
    sd.text(46, 47, str(n), 46, INK, 'm')
    for i in range(total):
        cx = 46 - (total - 1) * 8 + i * 16
        sd.ellipse(cx - 5, 100, cx + 5, 110, fill=(TEAL if i < n else WHITE), outline=INK, width=2)
    return sd.out()

# ---------- character ----------
TEXT_BASE = INK
FULL = set()
POSES_DIR = 'poses'
POSE_CX = 205
def prep_pose(name):
    im = Image.open(f'{POSES_DIR}/{name}.png').convert('RGBA')
    th = 660 if name in FULL else 440
    s = th / im.height
    im = im.resize((int(im.width * s), th), Image.LANCZOS)
    pad = 16
    big = Image.new('RGBA', (im.width + pad * 2, im.height + pad * 2), (0, 0, 0, 0))
    big.paste(im, (pad, pad), im)
    a = big.getchannel('A')
    outl = a.filter(ImageFilter.MaxFilter(13))
    outl = outl.filter(ImageFilter.GaussianBlur(0.8))
    sh = outl.filter(ImageFilter.GaussianBlur(7)).point(lambda v: int(v * 0.35))
    out = Image.new('RGBA', big.size, (0, 0, 0, 0))
    shl = Image.new('RGBA', big.size, (0, 0, 0, 0)); shl.putalpha(sh)
    out.alpha_composite(shl, (0, 8))
    white = Image.new('RGBA', big.size, (255, 255, 255, 255)); white.putalpha(outl)
    out.alpha_composite(white); out.alpha_composite(big)
    return out

POSES = {}
def get_pose(name):
    if name not in POSES: POSES[name] = prep_pose(name)
    return POSES[name]

def draw_host(canvas, t, timeline):
    cur = None
    for (t0, nm) in timeline:
        if t >= t0 - 0.02: cur = (t0, nm)
    if cur is None: cur = timeline[0]
    t0, nm = cur
    spr = get_pose(nm)
    age = t - t0
    ps = 1.0
    if 0 <= age < 0.2:
        x = age / 0.2; ps = 0.9 + 0.14 * math.sin(clamp(x) * math.pi * 0.5) if x < 0.6 else 1.04 - 0.04 * ((x - 0.6) / 0.4)
    breathe = 1 + 0.012 * math.sin(2 * math.pi * t / 2.6)
    s = ps * breathe
    anchor = H + 12
    top = anchor - spr.height + 20 if nm not in FULL else 868
    top = (H + 24 - spr.height) if nm not in FULL else 868
    nh = spr.height * s; nw = spr.width * s
    y_top = anchor - (anchor - top) * s
    im = spr.resize((int(nw), int(nh)), Image.BICUBIC)
    im = im.rotate(1.3 * math.sin(2 * math.pi * t / 3.1), resample=Image.BICUBIC, center=(im.width / 2, im.height * 0.95))
    canvas.paste(im, (int(POSE_CX - nw / 2), int(y_top)), im)

# ---------- captions ----------
def nsyl(w):
    w = re.sub(r'[^A-Za-z0-9]', '', w)
    if w.isdigit(): return 4
    return max(1, len(re.findall(r'[aeiouy]+', w.lower())))

_bub = {}
def bubble_sprite(words, nspoken):
    key = (tuple(words), nspoken)
    if key in _bub: return _bub[key]
    size = 30; maxw = 262; padx, pady = 20, 14
    lines = [[]]; cur = 0
    for i, (wd, kw) in enumerate(words):
        l = tlen(wd, size) + (14 if kw else 0) + 9
        if cur + l > maxw and lines[-1]:
            lines.append([]); cur = 0
        lines[-1].append((i, wd, kw, l)); cur += l
    lw = max(sum(x[3] for x in ln) for ln in lines)
    lh = 42
    w = int(lw + padx * 2 - 6); h = lh * len(lines) + pady * 2
    tail = 22
    sd = SD(w + tail + 12, h + 12)
    ox = tail
    sd.rrect(ox + 5, 5 + 5, ox + 5 + w, 5 + 5 + h, 20, fill=INK)
    sd.rrect(ox, 5, ox + w, 5 + h, 20, fill=WHITE, outline=INK, width=3)
    ty = 5 + h * 0.62
    sd.poly([(ox + 2, ty - 12), (ox - tail, ty + 8), (ox + 2, ty + 12)], fill=INK)
    sd.poly([(ox + 3, ty - 9), (ox - tail + 5, ty + 8), (ox + 3, ty + 9)], fill=WHITE)
    for li, ln in enumerate(lines):
        x = ox + padx; yy = 5 + pady + li * lh + lh / 2
        for (i, wd, kw, l) in ln:
            spoken = i < nspoken
            if kw:
                tw = tlen(wd, size)
                sd.rrect(x - 2, yy - 20, x + tw + 12, yy + 20, 10, fill=(PURPLE if spoken else (190, 178, 255)))
                sd.text(x + 5, yy + 1, wd, size, WHITE, 'l')
            else:
                sd.text(x, yy + 1, wd, size, INK if spoken else (160, 160, 170), 'l')
            x += l
    out = sd.out(); res = (out, tail + 3, 5 + h * 0.62)
    _bub[key] = res
    return res

def parse_chunk(txt):
    ws = []; kw = False
    for tok in txt.split():
        st = tok.startswith('*'); en = tok.endswith('*')
        if st: kw = True
        ws.append((tok.strip('*'), kw))
        if en: kw = False
    return ws

def build_chunks(phrases, spec):
    chunks = []
    for pi, items in spec.items():
        p = phrases[pi]; t0, t1 = p['t0'], p['t1']
        parsed = [parse_chunk(c) for c in items]
        allw = [w for ch in parsed for w, _ in ch]
        syl = [nsyl(w) for w in allw]; tot = sum(syl)
        lead = 0.02; span = (t1 - t0) - 0.12
        cum = 0; k = 0
        for ci, ch in enumerate(parsed):
            starts = []
            for _ in ch:
                starts.append(t0 + lead + span * cum / tot); cum += syl[k]; k += 1
            chunks.append(dict(words=ch, wstart=starts, t0=starts[0] - 0.04, t1=None))
        for i in range(len(chunks)):
            pass
    for i, c in enumerate(chunks):
        c['t1'] = chunks[i + 1]['t0'] if i + 1 < len(chunks) else 99
    return chunks

def draw_caption(canvas, t, chunks):
    cur = None
    for c in chunks:
        if c['t0'] <= t < c['t1']: cur = c
    if cur is None: return
    nspoken = sum(1 for s in cur['wstart'] if t >= s)
    spr, tx, ty = bubble_sprite([(w, k) for w, k in cur['words']], nspoken)
    age = t - cur['t0']
    s = 1.0
    if age < 0.14:
        x = age / 0.14; s = 0.85 + 0.2 * math.sin(x * math.pi * 0.5)
    elif age < 0.24:
        s = 1.05 - 0.05 * (age - 0.14) / 0.10
    ax, ay = 395, 985
    w, h = spr.size
    nw, nh = int(w * s), int(h * s)
    im = spr if s == 1 else spr.resize((nw, nh), Image.BICUBIC)
    canvas.paste(im, (int(ax - tx * s), int(ay - ty * s)), im)
