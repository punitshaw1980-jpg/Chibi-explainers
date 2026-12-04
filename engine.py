"""Chibi explainer reel engine. Renders 720x1280 frames from a plan.json (see references/plan-schema.md)."""
import lib
from lib import *

CX0, CY0, CW, CH = 50, 205, 620, 630      # recording / big card area
STAGE_CY = 525
RED = (235, 50, 60); BLUE = (42, 171, 238)
COLORS = dict(ink=INK, orange=ORANGE, pink=PINK, purple=PURPLE, teal=TEAL, yellow=YEL, green=GREEN,
              red=RED, blue=BLUE, white=WHITE, grey=GREY)
def col(c):
    if isinstance(c, (list, tuple)): return tuple(c)
    return COLORS.get(c, INK)

_cache = {}
def memo(name, fn):
    if name not in _cache: _cache[name] = fn()
    return _cache[name]

# =====================================================================
# themes / backgrounds  (modern clean tech look - NO festive / desi motifs)
# =====================================================================
THEME = {'name': 'dots', 'text': INK}
_bgbase = {}
THEME_ALIASES = {'cream': 'paper', 'light': 'dots'}

def _grid(im, step, colr, r=2):
    for y in range(step // 2, H, step):
        for x in range(step // 2, W, step): cv2.circle(im, (x, y), r, colr, -1)

def _bg_dots():          # reference-2 look: pale lavender, dot grid, soft colour blooms
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    base = np.zeros((H, W, 3), np.float32); base[:] = (241, 242, 252)
    k = (yy / H)[..., None]; base = base * (1 - 0.05 * k) + np.array([232, 238, 252], np.float32) * 0.05 * k
    g = np.exp(-(((xx - 360) / 460) ** 2 + ((yy - 430) / 560) ** 2))[..., None]; base += g * np.array([8, 7, 3], np.float32)
    im = np.clip(base, 0, 255).astype(np.uint8); _grid(im, 34, (211, 215, 236))
    return Image.fromarray(im)

def _bg_paper():         # warm minimal paper, no ornaments
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    base = np.zeros((H, W, 3), np.float32); base[:] = (250, 247, 241)
    g = np.exp(-(((xx - 360) / 460) ** 2 + ((yy - 430) / 560) ** 2))[..., None]; base += g * np.array([3, 1, -6], np.float32)
    im = np.clip(base, 0, 255).astype(np.uint8); _grid(im, 36, (232, 226, 214))
    return Image.fromarray(im)

def _bg_navy():          # dark tech: deep navy, faint grid, glow
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    top = np.array([9, 14, 34], np.float32); bot = np.array([20, 18, 44], np.float32)
    k = (yy / H)[..., None]; base = top * (1 - k) + bot * k
    g = np.exp(-(((xx - 360) / 400) ** 2 + ((yy - 500) / 450) ** 2))[..., None]; base += g * np.array([10, 16, 36], np.float32)
    im = np.clip(base, 0, 255).astype(np.uint8)
    for x in range(0, W, 60): cv2.line(im, (x, 0), (x, H), (22, 30, 58), 1)
    for y in range(0, H, 60): cv2.line(im, (0, y), (W, y), (22, 30, 58), 1)
    return Image.fromarray(im)

def set_theme(name):
    name = THEME_ALIASES.get(name, name)
    if name not in ('dots', 'paper', 'navy'): name = 'dots'
    THEME['name'] = name; THEME['text'] = WHITE if name == 'navy' else INK; lib.TEXT_BASE = THEME['text']
    if name not in _bgbase: _bgbase[name] = {'dots': _bg_dots, 'paper': _bg_paper, 'navy': _bg_navy}[name]()

_orb = {}
def orb(r, color):
    k = (r, color)
    if k not in _orb:
        sd = SD(r * 2, r * 2, k=1); im = Image.new('RGBA', (r * 2, r * 2), color[:3] + (0,))
        yy, xx = np.mgrid[0:r * 2, 0:r * 2].astype(np.float32); d = np.sqrt((xx - r) ** 2 + (yy - r) ** 2) / r
        a = (np.clip(1 - d, 0, 1) ** 1.6 * color[3]).astype(np.uint8)
        arr = np.zeros((r * 2, r * 2, 4), np.uint8); arr[..., 0], arr[..., 1], arr[..., 2], arr[..., 3] = color[0], color[1], color[2], a
        _orb[k] = Image.fromarray(arr)
    return _orb[k]

_shape = {}
def shape_sprite(kind, size, color):
    k = (kind, size, color)
    if k not in _shape:
        sd = SD(size + 8, size + 8); c = (size + 8) / 2; w = max(2.5, size * 0.11)
        if kind == 'plus':
            sd.line([(c - size / 2, c), (c + size / 2, c)], color, w); sd.line([(c, c - size / 2), (c, c + size / 2)], color, w)
        elif kind == 'ring': sd.ellipse(c - size / 2, c - size / 2, c + size / 2, c + size / 2, outline=color, width=w)
        elif kind == 'square': sd.rrect(c - size / 2, c - size / 2, c + size / 2, c + size / 2, size * 0.22, outline=color, width=w)
        elif kind == 'tri': sd.poly([(c, c - size / 2), (c + size / 2, c + size / 2.4), (c - size / 2, c + size / 2.4)], outline=color)
        elif kind == 'dot': sd.ellipse(c - size / 2, c - size / 2, c + size / 2, c + size / 2, fill=color)
        _shape[k] = sd.out()
    return _shape[k]

_R = np.random.RandomState(11)
SHAPES = [(_R.randint(20, 700), _R.randint(0, 1250), _R.randint(8, 22), ['plus', 'ring', 'square', 'dot', 'plus', 'tri'][i % 6],
           [20, 26, 22, 12, 18, 22][i % 6], _R.uniform(-30, 30)) for i in range(14)]
ORBS = {'dots': [((190, 170, 255, 105), 230, 140, 240, 0.21), ((255, 196, 170, 95), 200, 600, 520, 0.17), ((160, 232, 220, 90), 210, 140, 900, 0.19)],
        'paper': [((255, 205, 160, 90), 230, 160, 260, 0.2), ((200, 215, 255, 80), 210, 600, 640, 0.17)],
        'navy': [((110, 80, 255, 120), 250, 120, 250, 0.2), ((24, 197, 176, 85), 230, 620, 640, 0.17), ((255, 79, 123, 70), 200, 160, 960, 0.15)]}

def bgf(t):
    name = THEME['name']; c = _bgbase[name].copy()
    for (colr, r, x0, y0, sp) in ORBS[name]:
        blit(c, orb(r, colr), x0 + 70 * math.sin(t * sp * 2 + x0), y0 + 60 * math.cos(t * sp * 2.3 + y0), 1, 1)
    sc = (255, 255, 255, 70) if name == 'navy' else ((90, 80, 160, 60) if name == 'dots' else (120, 100, 70, 55))
    for (x0, y0, sp, kind, size, rs) in SHAPES:
        y = (y0 - t * sp) % 1300 - 30; x = x0 + 14 * math.sin(t * 0.7 + x0)
        blit(c, shape_sprite(kind, size, sc), x, y, 1, 1, rot=(t * rs) % 360)
    return c

# =====================================================================
# recordings / camera / marks
# =====================================================================
class Rec:
    """Sequential reader over a constant-30fps clip (use rec_tools.py normalize first)."""
    def __init__(self, path):
        self.cap = cv2.VideoCapture(path); self.idx = -1; self.cur = None
        self.n = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT)); self.cache = {}
        self.w = int(self.cap.get(3)); self.h = int(self.cap.get(4))
    def get(self, src_t):
        tg = max(0, min(int(round(src_t * 30)), self.n - 1))
        if tg in self.cache: return self.cache[tg]
        if tg < self.idx:
            pos = self.idx
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, tg); ok, f = self.cap.read()
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, pos + 1)
            if ok: self.cache[tg] = f; return f
            return self.cur
        while self.idx < tg:
            ok, f = self.cap.read(); self.idx += 1
            if ok: self.cur = f
        if tg == self.idx:
            if len(self.cache) > 40: self.cache.clear()
            self.cache[tg] = self.cur
        return self.cur

RECS = {}
def get_rec(path):
    if path not in RECS: RECS[path] = Rec(path)
    return RECS[path]

def warp(keys, t): return float(np.interp(t, [k[0] for k in keys], [k[1] for k in keys]))
def camera(keys, t):
    if t <= keys[0][0]: k = keys[0]; return k[1], k[2], k[3]
    for a, b in zip(keys[:-1], keys[1:]):
        if a[0] <= t <= b[0]:
            u = smooth((t - a[0]) / max(1e-6, b[0] - a[0]))
            return tuple(a[i] + (b[i] - a[i]) * u for i in (1, 2, 3))
    k = keys[-1]; return k[1], k[2], k[3]

def cam_geom(cx, cy, z, rw, rh):
    cw = rw / z; ch = cw * CH / CW
    if ch > rh: ch = rh; cw = ch * CW / CH
    cx = clamp(cx, cw / 2, rw - cw / 2); cy = clamp(cy, ch / 2, rh - ch / 2)
    return cx - cw / 2, cy - ch / 2, CW / cw

def card_mask():
    return memo('cmask', lambda: (lambda sd: (sd.rrect(0, 0, CW, CH, 26, fill=(255, 255, 255, 255)), sd.out().getchannel('A'))[1])(SD(CW, CH)))
def card_back():
    def mk():
        sd = SD(CW + 24, CH + 24)
        sd.rrect(14, 14, 14 + CW + 8, 14 + CH + 8, 30, fill=INK); sd.rrect(4, 4, 4 + CW + 8, 4 + CH + 8, 30, fill=INK)
        return sd.out()
    return memo('cback', mk)

def rec_card(canvas, rec, srckeys, camkeys, t):
    fr = rec.get(warp(srckeys, t)); cx, cy, z = camera(camkeys, t)
    x0, y0, sc = cam_geom(cx, cy, z, rec.w, rec.h)
    M = np.float32([[sc, 0, -x0 * sc], [0, sc, -y0 * sc]])
    out = cv2.warpAffine(fr, M, (CW, CH), flags=cv2.INTER_AREA if sc < 1 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    img = Image.fromarray(cv2.cvtColor(out, cv2.COLOR_BGR2RGB))
    canvas.paste(card_back(), (CX0 - 6, CY0 - 6), card_back()); canvas.paste(img, (CX0, CY0), card_mask())
    ov = SD(CW, CH); ov.rrect(1, 1, CW - 1, CH - 1, 26, outline=INK, width=4); o = ov.out(); canvas.paste(o, (CX0, CY0), o)
    return (x0, y0, sc)

def ring_sprite(r, color, width, alpha):
    pad = 8; sd = SD(int(2 * r + pad * 2 + 6), int(2 * r + pad * 2 + 6), k=3); c = r + pad + 3
    sd.ellipse(c - r - 2, c - r - 2, c + r + 2, c + r + 2, outline=WHITE, width=width + 4)
    sd.ellipse(c - r, c - r, c + r, c + r, outline=color, width=width)
    im = sd.out()
    if alpha < 1:
        al = im.getchannel('A').point(lambda v: int(v * alpha)); im.putalpha(al)
    return im

def label_sprite(txt): return memo('lab' + txt, lambda: pill_sprite(txt, ORANGE, INK, 26))

def draw_marks(canvas, marks, geom, t):
    x0, y0, sc = geom
    for m in marks:
        if not (m['t0'] <= t <= m['t1']): continue
        px = CX0 + (m['x'] - x0) * sc; py = CY0 + (m['y'] - y0) * sc
        if not (CX0 + 5 < px < CX0 + CW - 5 and CY0 + 5 < py < CY0 + CH - 5): continue
        fade = clamp((t - m['t0']) / 0.15) * clamp((m['t1'] - t) / 0.15)
        blit(canvas, ring_sprite(30 + 4 * math.sin(2 * math.pi * 1.6 * t), PINK, 6, fade), px, py)
        tap = m.get('tap')
        if tap is not None and 0 <= t - tap < 0.5:
            u = (t - tap) / 0.5; blit(canvas, ring_sprite(24 + 70 * u, ORANGE, 5, 1 - u), px, py)
        elif tap is None:
            ph = ((t - m['t0']) % 0.9) / 0.9; blit(canvas, ring_sprite(20 + 50 * ph, ORANGE, 4, (1 - ph) * 0.8 * fade), px, py)
        if m.get('label'):
            ls = label_sprite(m['label']); ly = py - 62 if py - 62 > CY0 + 30 else py + 62
            lx = clamp(px, CX0 + ls.width / 2 + 8, CX0 + CW - ls.width / 2 - 8)
            sa, aa = pop(t, m['t0'] + 0.05, 0.2); blit(canvas, ls, lx, ly, sa, aa * fade)

# =====================================================================
# small sprite helpers
# =====================================================================
def mini(txt, size=30, color=INK, path=None):
    sd = SD(int(tlen(txt, size) if path is None else font(size, path).getlength(txt)) + 8, int(size * 1.6))
    sd.text(2, size * 0.8, txt, size, color, 'l', path); return sd.out()

def arrow_down(): return memo('ad', lambda: (lambda sd: (sd.poly([(8, 8), (42, 8), (25, 44)], fill=INK), sd.out())[1])(SD(50, 54)))
def check(): return memo('ck', check_sprite)
def send_btn():
    def mk():
        sd = SD(64, 64); sd.ellipse(6, 6, 62, 62, fill=INK); sd.ellipse(2, 2, 58, 58, fill=ORANGE, outline=INK, width=3)
        sd.poly([(30, 14), (44, 30), (35, 30), (35, 46), (25, 46), (25, 30), (16, 30)], fill=INK); return sd.out()
    return memo('send', mk)

def no_sign(size=240):
    def mk():
        sd = SD(size + 14, size + 14); sd.ellipse(10, 10, size + 6, size + 6, fill=INK)
        sd.ellipse(4, 4, size, size, outline=RED, width=size * 0.11)
        sd.line([(size * 0.2, size * 0.8), (size * 0.8, size * 0.2)], RED, size * 0.11); return sd.out()
    return memo(f'no{size}', mk)

def coin_sprite():
    def mk():
        sd = SD(54, 54); sd.ellipse(4, 4, 50, 50, fill=INK); sd.ellipse(1, 1, 46, 46, fill=YEL, outline=INK, width=3)
        sd.text(24, 24, '₹', 28, INK, 'm'); return sd.out()
    return memo('coin', mk)

def moon_sprite():
    def mk():
        sd = SD(230, 230); sd.ellipse(20, 20, 210, 210, fill=YEL); sd.ellipse(80, 0, 240, 160, fill=(32, 36, 78)); return sd.out()
    return memo('moon', mk)

def tg_icon(size=70):
    def mk():
        sd = SD(size + 8, size + 8); sd.ellipse(6, 6, size + 4, size + 4, fill=INK)
        sd.ellipse(2, 2, size, size, fill=BLUE, outline=INK, width=3); s = size
        sd.poly([(s * .22, s * .5), (s * .78, s * .26), (s * .66, s * .76), (s * .5, s * .6), (s * .4, s * .72), (s * .38, s * .56), (s * .7, s * .34)], fill=WHITE)
        return sd.out()
    return memo('tg', mk)

def dots_typing(t):
    d = SD(120, 40); ph = int((t * 4) % 3)
    for i in range(3): d.ellipse(8 + i * 38, 8, 30 + i * 38, 30, fill=(PINK if i == ph else GREY))
    return d.out()

def sparkles(c, t, t0, seed=1, n=10):
    rng = np.random.RandomState(seed); st = memo('star2', star_sprite)
    for i in range(n):
        x = rng.randint(70, 650); y = rng.randint(260, 800); ph = rng.rand() * 6
        v = 0.5 + 0.5 * math.sin(t * 6 + ph); s, a = pop(t, t0 + i * 0.05, 0.25)
        blit(c, st, x, y, s * (0.5 + 0.7 * v), a * v)

def confetti(c, t, t0, seed=5, n=70):
    if t < t0: return
    rng = np.random.RandomState(seed); d = ImageDraw.Draw(c); u = t - t0
    cols = [ORANGE, PINK, PURPLE, TEAL, YEL]
    for i in range(n):
        ang = rng.uniform(-math.pi, 0); sp = rng.uniform(250, 650)
        x = 360 + math.cos(ang) * sp * u * 0.7; y = 520 + math.sin(ang) * sp * u + 700 * u * u; w = rng.randint(8, 16)
        if 0 < x < W and y < 900: d.rectangle([x, y, x + w, y + w * 0.6], fill=cols[i % 5], outline=INK)

def pill(text, color='orange', fg='ink', size=34, px=26, py=10):
    return memo(f'pl{text}{color}{fg}{size}', lambda: pill_sprite(text, col(color), col(fg), size, px, py))

def card_with_text(w, h, lines, r=30, fill=WHITE, size=56, color=INK, sub=None):
    def fn(sd, ox, oy):
        n = len(lines); y0 = h / 2 - (n - 1) * size * 0.6 - (18 if sub else 0)
        for i, ln in enumerate(lines): sd.text(ox + w / 2, oy + y0 + i * size * 1.2, ln, size, color, 'm')
        if sub: sd.text(ox + w / 2, oy + h - 52, sub, 32, PURPLE, 'm')
    return card_sprite(w, h, fill=fill, r=r, content=fn)

# =====================================================================
# scene types  (each: fn(spec, t) -> PIL RGB)  ; spec times are absolute seconds
# =====================================================================
def sc_phone_video(sp, t):
    c = bgf(t); PW, PHH = 330, 586
    rec = get_rec(sp['video']); fl = 5 * math.sin(2 * math.pi * t / 1.8)
    s, a = pop(t, sp['t'] + 0.05, 0.35)
    def mk_frame():
        sd = SD(PW + 30, PHH + 30); sd.rrect(16, 16, 16 + PW + 8, 16 + PHH + 8, 36, fill=INK); sd.rrect(4, 4, 4 + PW + 8, 4 + PHH + 8, 36, fill=INK); return sd.out()
    def mk_mask():
        sd = SD(PW, PHH); sd.rrect(0, 0, PW, PHH, 30, fill=(255, 255, 255, 255)); return sd.out().getchannel('A')
    fr = rec.get(sp.get('src0', 0) + (t - sp['t']) * sp.get('speed', 1.0))
    im = cv2.resize(fr, (PW, PHH), interpolation=cv2.INTER_AREA)
    img = Image.fromarray(cv2.cvtColor(im, cv2.COLOR_BGR2RGB)).convert('RGBA'); img.putalpha(memo('pvm', mk_mask))
    box = Image.new('RGBA', memo('pvf', mk_frame).size, (0, 0, 0, 0)); box.alpha_composite(memo('pvf', mk_frame)); box.alpha_composite(img, (4, 4))
    ov = SD(PW + 30, PHH + 30); ov.rrect(5, 5, 5 + PW - 2, 5 + PHH - 2, 32, outline=INK, width=5); box.alpha_composite(ov.out())
    blit(c, box, 345, STAGE_CY + 6 + fl, s, a, rot=-2)
    for tg in sp.get('tags', []):
        s2, a2 = pop(t, tg['t'], 0.3)
        blit(c, pill(tg['text'], tg.get('color', 'red'), 'white', tg.get('size', 30), 24, 10), tg.get('x', 175), tg.get('y', 255) + fl, s2, a2, rot=tg.get('rot', -6))
    if sp.get('play_btn', True):
        def mk():
            sd = SD(110, 80); sd.rrect(10, 8, 100, 68, 20, fill=INK); sd.rrect(4, 2, 94, 62, 20, fill=(235, 40, 50), outline=INK, width=4)
            sd.poly([(38, 18), (38, 46), (64, 32)], fill=WHITE); return sd.out()
        s3, a3 = pop(t, sp['t'] + 0.5, 0.3); blit(c, memo('play', mk), 560, 285 + fl, s3, a3, rot=8)
    sparkles(c, t, sp['t'] + 0.4, 2, 5)
    return c

def sc_big_number(sp, t):
    c = bgf(t); t0 = sp['t']
    tgt = sp.get('number', 0); c0, c1 = sp.get('count_t0'), sp.get('count_t1')
    if c0 is not None: u = smooth((t - c0) / max(0.1, c1 - c0)); num = int(round(tgt * u))
    else: num = tgt
    text = f"{sp.get('prefix', '')}{num}"
    def mk(text=text):
        def fn(sd, ox, oy):
            sd.text(ox + 280, oy + 150, text, 170 if len(text) < 5 else 130, col(sp.get('color', 'purple')), 'm')
            sd.text(ox + 280, oy + 290, sp.get('label', ''), 52, INK, 'm')
        return card_sprite(560, 400, r=40, content=fn)
    spr = memo('bn' + text + sp.get('label', ''), mk)
    s, a = pop(t, t0 + 0.05, 0.32)
    bump = 1 + (0.06 * math.sin((t - c1) * 12) * clamp(1 - (t - c1) / 0.5) if (c1 is not None and t >= c1) else 0)
    blit(c, spr, 360, 480, s * bump, a)
    st = sp.get('stamp')
    if st:
        ss, aa = pop(t, st['t'], 0.18)
        if ss > 0: blit(c, pill(st['text'], st.get('color', 'green'), 'white', 64, 36, 10), 500, 330, 1.7 - 0.7 * min(1, ss), aa, rot=-12)
    if sp.get('coins') and t > sp['coins']:
        for i in range(6):
            u = t - (sp['coins'] + i * 0.12)
            if u > 0: blit(c, coin_sprite(), 130 + i * 90, 740 + 280 * u * u, 1, clamp(1 - u / 0.9), rot=u * 240)
    if sp.get('confetti') is not None: confetti(c, t, sp['confetti'])
    return c

def sc_list(sp, t):
    c = bgf(t); t0 = sp['t']; items = sp['items']
    if sp.get('title'):
        s, a = pop(t, t0 + 0.05, 0.3); blit(c, pill(sp['title'], sp.get('title_color', 'purple'), 'white', 38, 34, 12), 360, 290, s, a)
    grid = sp.get('layout', 'rows') == 'grid2'
    for i, it in enumerate(items):
        hi = it.get('hi_t') is not None and t >= it['hi_t']
        txt = it.get('text')
        if grid:
            x = 205 + (i % 2) * 310; y = 385 + (i // 2) * 95; w, h = 285, 76; size = 32
        else:
            x = 360; y = 420 + i * 140 if len(items) <= 4 else 380 + i * 100; w, h = 540, (108 if len(items) <= 4 else 84); size = 38
        def mk(i=i, txt=txt, hi=hi, w=w, h=h, size=size):
            def fn(sd, ox, oy):
                if grid: sd.text(ox + w / 2, oy + h / 2 + 2, txt, size, INK, 'm'); return
                sd.rrect(ox + 20, oy + h / 2 - 32, ox + 84, oy + h / 2 + 32, 16, fill=(ORANGE if hi else (225, 222, 235)), outline=INK, width=3)
                sd.text(ox + 52, oy + h / 2 + 1, str(i + 1), 34, INK, 'm')
                if txt: sd.text(ox + 110, oy + h / 2 + 1, txt, size, INK, 'l')
                else:
                    sd.rrect(ox + 110, oy + h / 2 - 14, ox + 360, oy + h / 2 + 2, 8, fill=(228, 225, 236)); sd.rrect(ox + 110, oy + h / 2 + 10, ox + 290, oy + h / 2 + 24, 7, fill=(236, 233, 242))
            return card_sprite(w, h, fill=(YEL if hi else WHITE), r=22, bw=3, sh=5, content=fn)
        spr = memo(f"li{sp['t']}{i}{txt}{hi}{grid}", mk)
        s, a = pop(t, it.get('t', t0 + 0.3 + i * 0.2), 0.26)
        if hi: s *= 1 + 0.06 * math.sin(clamp((t - it['hi_t']) / 0.3) * math.pi)
        blit(c, spr, x, y, s, a)
        if hi and it.get('tap') is not False:
            u = t - it['hi_t']
            px = x + w / 2 - 35 if not grid else x + w / 2 - 20
            if 0 <= u < 0.5: blit(c, ring_sprite(24 + 70 * u / 0.5, ORANGE, 5, 1 - u / 0.5), px, y)
            s2, a2 = pop(t, it['hi_t'] + 0.2, 0.25); blit(c, check(), px + 28, y - 10, s2, a2)
    return c

def sc_flow(sp, t):
    c = bgf(t); nodes = sp['nodes']; n = len(nodes)
    ys = [380 + i * (300 if n == 2 else 200 if n == 3 else 150) for i in range(n)]
    for i, nd in enumerate(nodes):
        dark = nd.get('style') == 'dark'
        def mk(nd=nd, dark=dark):
            def fn(sd, ox, oy):
                sd.text(ox + 280, oy + 52, nd['text'], 40, WHITE if dark else INK, 'm')
                if nd.get('wave'): pass
            return card_sprite(560, nd.get('h', 150), fill=(INK if dark else col(nd.get('color', 'white'))), r=34, content=fn)
        spr = memo(f"fl{sp['t']}{i}{nd['text']}", mk)
        s, a = pop(t, nd['t'], 0.3); blit(c, spr, 360, ys[i], s, a)
        if nd.get('wave') and t >= nd['t'] + 0.3:
            sd = SD(14 * 18 + 10, 130)
            for k in range(14):
                v = 0.25 + 0.75 * abs(math.sin(t * 7 + k * 0.9) * math.cos(t * 3 + k)); bh = 120 * v
                sd.rrect(5 + k * 18, 5 + (130 - bh) / 2, 5 + k * 18 + 11, 5 + (130 + bh) / 2, 5, fill=PURPLE)
            blit(c, sd.out(), 360, ys[i] + 25, 0.9, clamp((t - nd['t'] - 0.3) / 0.2))
        if i < n - 1:
            s2, a2 = pop(t, nodes[i + 1]['t'] - 0.25, 0.2); blit(c, arrow_down(), 360, (ys[i] + ys[i + 1]) / 2, s2, a2)
    ch = sp.get('chip')
    if ch and t >= ch['t0']:
        y0, y1 = ys[ch.get('from', 0)] + 125, ys[ch.get('to', 1)]
        u = smooth((t - ch['t0']) / max(0.2, ch['t1'] - ch['t0']))
        s0, a0 = pop(t, ch['t0'], 0.2); blit(c, pill(ch['text'], 'yellow', 'ink', 28, 24, 10), 360, y0 + (y1 - y0) * u, s0, a0)
        if t >= ch['t1'] and not ch.get('no_check'):
            s3, a3 = pop(t, ch['t1'], 0.25); blit(c, check(), 575, y1 + 5, s3, a3)
    return c

def sc_chat(sp, t):
    c = bgf(t); t0 = sp['t']; cx, cy = 360, 530
    def mk_chat():
        def fn(sd, ox, oy):
            sd.rrect(ox, oy, ox + 580, oy + 64, 28, fill=(245, 240, 230), outline=INK, width=4); sd.rrect(ox, oy + 40, ox + 580, oy + 64, 0, fill=(245, 240, 230))
            sd.line([(ox + 4, oy + 64), (ox + 576, oy + 64)], INK, 4)
            for i, cc in enumerate((PINK, YEL, TEAL)): sd.ellipse(ox + 24 + i * 28, oy + 22, ox + 40 + i * 28, oy + 38, fill=cc, outline=INK, width=2)
            sd.text(ox + 290, oy + 33, sp.get('title', 'New chat'), 24, GREY, 'm')
        return card_sprite(580, 560, r=28, content=fn)
    s, a = pop(t, t0 + 0.05, 0.3); blit(c, memo('chat' + sp.get('title', ''), mk_chat), cx, cy, s, a)
    inp = memo('inp', lambda: card_sprite(520, 84, r=22, bw=3, sh=4)); s2, a2 = pop(t, t0 + 0.25, 0.25); blit(c, inp, 355, cy + 190, s2, a2)
    TXT = sp['text']; tp0, tp1, send = sp['type_t0'], sp['type_t1'], sp['send_t']
    n = int(clamp((t - tp0) / max(0.1, tp1 - tp0)) * len(TXT))
    if t >= t0 + 0.25 and t < send:
        txt = TXT[:n] + ('|' if int(t * 3) % 2 == 0 else ''); sp_ = mini(txt if txt else ' ', 29, INK, path=FM); c.paste(sp_, (110, cy + 190 - 24), sp_)
    if sp.get('suggest') and tp1 - 1.0 <= t < send:
        s3, a3 = pop(t, tp1 - 1.0, 0.25); blit(c, memo('sug' + sp['suggest'], lambda: pill_sprite(sp['suggest'], PURPLE, WHITE, 24, 22, 9)), 330, cy + 120, s3, a3)
    s4, a4 = pop(t, t0 + 0.25, 0.25); blit(c, send_btn(), 590, cy + 190, s4, a4)
    if tp1 - 0.2 <= t < send + 0.1:
        blit(c, ring_sprite(32 + 3 * math.sin(t * 10), PINK, 6, 1), 590, cy + 190)
        s5, a5 = pop(t, tp1 - 0.2, 0.2); blit(c, label_sprite('Send'), 560, cy + 124, s5, a5)
    if 0 <= t - send < 0.5:
        u = (t - send) / 0.5; blit(c, ring_sprite(24 + 70 * u, ORANGE, 5, 1 - u), 590, cy + 190)
    if t >= send + 0.05:
        s6, a6 = pop(t, send + 0.05, 0.3); blit(c, memo('msg' + TXT, lambda: pill_sprite(TXT, PURPLE, WHITE, 28, 24, 12, path=FM)), 410, cy - 60, s6, a6)
        if sp.get('reply_dots', True) and t > send + 0.45:
            s7, a7 = pop(t, send + 0.45, 0.25); blit(c, dots_typing(t), 160, cy + 30, s7, a7)
    return c

def sc_recording(sp, t):
    c = bgf(t); rec = get_rec(sp['video'])
    g = rec_card(c, rec, [tuple(k) for k in sp['src']], [tuple(k) for k in sp['cam']], t)
    draw_marks(c, sp.get('marks', []), g, t)
    tg = sp.get('tag')
    if tg:
        s, a = pop(t, tg['t'], 0.3); blit(c, pill(tg['text'], tg.get('color', 'pink'), 'white', 28, 24, 10), tg.get('x', 215), CY0 - 4, s, a, rot=-4)
    return c

def sc_cta(sp, t):
    c = bgf(t); f0 = sp['follow_t']; fl = sp['flip_t']
    off = pill('Follow', 'orange', 'ink', 44, 44, 16); on = pill('Following', 'white', 'ink', 44, 36, 16)
    s, a = pop(t, f0, 0.3)
    if t < fl: blit(c, off, 360, 330, s, a)
    else:
        u = t - fl; blit(c, on, 360, 330, 1 + 0.12 * math.sin(clamp(u / 0.3) * math.pi), 1)
        if u < 0.5: blit(c, ring_sprite(40 + 120 * u / 0.5, ORANGE, 5, 1 - u / 0.5), 360, 330)
    if fl - 0.4 <= t < fl: blit(c, ring_sprite(36 + 3 * math.sin(t * 10), PINK, 6, 1), 360, 330)
    box = memo('cbox', lambda: card_sprite(560, 120, r=30)); tb = sp['type_t0'] - 0.4
    s, a = pop(t, tb, 0.3); blit(c, box, 360, 560, s, a)
    WORD = sp['word']; n = int(clamp((t - sp['type_t0']) / max(0.1, sp['type_t1'] - sp['type_t0'])) * len(WORD))
    if t >= tb + 0.1 and t < sp['post_t'] + 0.5:
        txt = WORD[:n] + ('|' if int(t * 3) % 2 == 0 and t < sp['post_t'] else ''); spr = mini(txt if txt else ' ', 52, INK); c.paste(spr, (110, 560 - 40), spr)
    blit(c, pill('Post', 'purple', 'white', 30, 28, 10), 585, 560, 1, clamp((t - tb - 0.2) / 0.2))
    if sp['post_t'] - 0.45 <= t < sp['post_t']: blit(c, ring_sprite(34 + 3 * math.sin(t * 10), PINK, 6, 1), 585, 560)
    if 0 <= t - sp['post_t'] < 0.5: u = (t - sp['post_t']) / 0.5; blit(c, ring_sprite(24 + 70 * u, ORANGE, 5, 1 - u), 585, 560)
    nt = sp.get('note')
    if nt: s, a = pop(t, nt['t'], 0.3); blit(c, pill(nt['text'], 'teal', 'ink', 32, 28, 12), 360, 740, s, a)
    return c

def sc_doubts(sp, t):
    c = bgf(t)
    def fn(sd, ox, oy):
        sd.text(ox + 270, oy + 90, sp.get('text', 'Koi doubt?'), 64, INK, 'm'); sd.text(ox + 270, oy + 170, sp.get('sub', 'Comment me pucho'), 36, PURPLE, 'm')
    s, a = pop(t, sp['t'] + 0.05, 0.3); blit(c, memo('bub' + sp.get('text', '') + sp.get('sub', ''), lambda: card_sprite(540, 260, r=50, content=fn)), 360, 470, s, a)
    s, a = pop(t, sp['t'] + 0.5, 0.25); blit(c, dots_typing(t * 0.75), 360, 670, s, a)
    return c

def sc_heart_text(sp, t):
    c = bgf(t); s, a = pop(t, sp['t'] + 0.05, 0.35)
    blit(c, memo('heart300', lambda: heart_sprite(300)), 360, 450, s * (1 + 0.06 * math.sin(2 * math.pi * 1.8 * t)), a)
    s, a = pop(t, sp['t'] + 0.6, 0.3); blit(c, pill(sp.get('text', 'THANK YOU'), 'yellow', 'ink', 56, 36, 12), 360, 720, s, a)
    sparkles(c, t, sp['t'] + 0.4, 3); return c

def sc_end_card(sp, t):
    c = bgf(t); text = sp.get('text', 'Byeee!!')
    tt = memo('end' + text, lambda: card_sprite(520, 230, fill=YEL, r=50, content=lambda sd, ox, oy: sd.text(ox + 260, oy + 118, text, 100 if len(text) < 9 else 70, INK, 'm')))
    s, a = pop(t, sp['t'] + 0.05, 0.3); blit(c, tt, 360, 480, s, a, rot=-3); sparkles(c, t, sp['t'] + 0.15, 9)
    s, a = pop(t, sp['t'] + 0.25, 0.3); blit(c, memo('hrt120', lambda: heart_sprite(120)), 360, 680, s, a); return c

def sc_progress(sp, t):
    c = bgf(t); t0 = sp['t']
    night = memo('night', lambda: card_sprite(560, 330, fill=(32, 36, 78), r=36)); s, a = pop(t, t0 + 0.05, 0.3); blit(c, night, 360, 430, s, a)
    st = memo('star', star_sprite)
    for i, (x, y) in enumerate(((150, 320), (240, 280), (560, 300), (500, 400), (170, 480))):
        blit(c, st, x, y, 0.6 + 0.3 * math.sin(t * 5 + i), a * (0.6 + 0.4 * math.sin(t * 4 + i)))
    ms, ma = pop(t, t0 + 0.2, 0.35); blit(c, moon_sprite(), 270, 430 + 6 * math.sin(t * 2), ms * 0.95, ma)
    for i in range(3):
        u = ((t - t0 - 0.4 - i * 0.55) % 1.65) / 1.65
        if t > t0 + 0.4 + i * 0.55: blit(c, memo(f'z{i}', lambda i=i: mini('Z', 40 + i * 12, WHITE)), 410 + u * 70 + i * 22, 440 - u * 110 - i * 14, 1, 1 - u)
    if sp.get('pill'): s, a = pop(t, t0 + 0.5, 0.3); blit(c, pill(sp['pill'], 'orange', 'ink', 44, 34, 12), 360, 650, s, a)
    prog = clamp((t - sp['t0']) / max(0.1, sp['t1'] - sp['t0'])) if 't0' in sp and 't1' in sp else 0
    p0 = sp.get('prog_t0', t0 + 0.7); p1 = sp.get('prog_t1', t0 + 2.6); prog = clamp((t - p0) / max(0.1, p1 - p0))
    bar = SD(540, 60); bar.rrect(2, 2, 536, 54, 26, fill=WHITE, outline=INK, width=4)
    if prog > 0.02: bar.rrect(8, 8, 8 + 522 * prog, 48, 20, fill=TEAL)
    bar.text(270, 31, f"{sp.get('text', 'ho raha hai')}  {int(prog * 100)}%", 22, INK, 'm')
    s, a = pop(t, t0 + 0.8, 0.25); blit(c, bar.out(), 360, 760, s, a); return c

def sc_doc(sp, t):
    c = bgf(t); t0 = sp['t']; lines = (260, 220, 270, 180, 240, 200, 150)
    prog = clamp((t - sp.get('lines_t0', t0 + 0.3)) / max(0.2, sp.get('lines_t1', t0 + 1.3)))
    ws = [max(1, int(w * clamp(prog * 7 - i))) for i, w in enumerate(lines)]
    def mk():
        def fn(sd, ox, oy):
            sd.rrect(ox, oy, ox + 340, oy + 76, 26, fill=col(sp.get('color', 'purple')), outline=INK, width=4)
            sd.rrect(ox, oy + 50, ox + 340, oy + 76, 0, fill=col(sp.get('color', 'purple'))); sd.line([(ox + 4, oy + 76), (ox + 336, oy + 76)], INK, 4)
            sd.text(ox + 170, oy + 40, sp.get('title', 'SCRIPT'), 40, WHITE, 'm')
            for i, w in enumerate(ws): sd.rrect(ox + 36, oy + 116 + i * 44, ox + 36 + w, oy + 134 + i * 44, 9, fill=(214, 217, 236))
        return card_sprite(340, 440, content=fn)
    s, a = pop(t, t0 + 0.05, 0.3); blit(c, memo(f"doc{sp['t']}{tuple(w // 10 for w in ws)}", mk), 360, 520, s, a, rot=-2)
    if sp.get('note'): s, a = pop(t, t0 + 0.8, 0.3); blit(c, pill(sp['note'], 'teal', 'ink', 30, 26, 10), 360, 780, s, a)
    return c

def sc_text_card(sp, t):
    c = bgf(t); lines = sp['lines']
    spr = memo('tc' + '|'.join(lines) + str(sp.get('sub')), lambda: card_with_text(560, 380, lines, sub=sp.get('sub'), size=sp.get('size', 56)))
    s, a = pop(t, sp['t'] + 0.05, 0.3); blit(c, spr, 360, 500, s, a)
    if sp.get('stamp'): ss, aa = pop(t, sp['stamp']['t'], 0.18); ss > 0 and blit(c, pill(sp['stamp']['text'], sp['stamp'].get('color', 'red'), 'white', 60, 34, 10), 480, 330, 1.6 - 0.6 * min(1, ss), aa, rot=-10)
    sparkles(c, t, sp['t'] + 0.3, 4, 5); return c

SCENE_FNS = dict(phone_video=sc_phone_video, big_number=sc_big_number, list=sc_list, flow=sc_flow, chat=sc_chat,
                 recording=sc_recording, cta=sc_cta, doubts=sc_doubts, heart_text=sc_heart_text, end_card=sc_end_card,
                 progress=sc_progress, doc=sc_doc, text_card=sc_text_card)

def draw_overlays(c, ovs, t):
    for o in ovs or []:
        k = o['kind']; t0 = o['t']
        if t < t0: continue
        x, y = o.get('x', 360), o.get('y', 520)
        if k == 'no_sign':
            ss, aa = pop(t, t0, 0.22); sz = o.get('size', 240); blit(c, no_sign(sz), x, y, 1.5 - 0.5 * min(1, ss), aa * 0.95)
        elif k == 'stamp':
            ss, aa = pop(t, t0, 0.18)
            if ss > 0: blit(c, pill(o['text'], o.get('color', 'red'), 'white', o.get('size', 64), 34, 10), x, y, 1.6 - 0.6 * min(1, ss), aa, rot=o.get('rot', -8))
        elif k == 'pill':
            s, a = pop(t, t0, 0.3); blit(c, pill(o['text'], o.get('color', 'orange'), o.get('fg', 'ink'), o.get('size', 34), 28, 11), x, y, s, a, rot=o.get('rot', 0))
        elif k == 'check':
            s, a = pop(t, t0, 0.25); blit(c, check(), x, y, s, a)
        elif k == 'sparkles': sparkles(c, t, t0, o.get('seed', 1), o.get('n', 8))
        elif k == 'confetti': confetti(c, t, t0)
        elif k == 'tg_icon':
            s, a = pop(t, t0, 0.3); blit(c, tg_icon(), x, y, s, a, rot=-8 * math.sin(t * 6))
        elif k == 'arrow':
            s, a = pop(t, t0, 0.2); blit(c, arrow_down(), x, y, s, a)

# =====================================================================
# timeline: stage / headline / host / emotes
# =====================================================================
PLAN = {}

def zoom_img(im, z, cx=360, cy=520):
    if abs(z - 1) < 1e-4: return im
    a = np.asarray(im); M = np.float32([[z, 0, cx - z * cx], [0, z, cy - z * cy]])
    return Image.fromarray(cv2.warpAffine(a, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE))

def scene_img(i, t):
    sp = PLAN['scenes'][i]; img = SCENE_FNS[sp['type']](sp, t)
    draw_overlays(img, sp.get('overlays'), t)
    if sp['type'] != 'recording': img = zoom_img(img, 1 + 0.035 * clamp((t - sp['t']) / 3.0))
    return img

def render_stage(t):
    sc = PLAN['scenes']; idx = 0
    for i, sp in enumerate(sc):
        if t >= sp['t'] - 0.1: idx = i
    cur = scene_img(idx, t)
    if idx > 0:
        a = smooth((t - (sc[idx]['t'] - 0.1)) / 0.2)
        if a < 1:
            prev = zoom_img(scene_img(idx - 1, t), 1 - 0.04 * a); cur = zoom_img(cur, 1.05 - 0.05 * a)
            return Image.blend(prev, cur, a)
    return cur

_hs = {}
def head_sprite(i):
    if i not in _hs:
        h = PLAN['headlines'][i]
        segs = [(txt, (THEME['text'] if cc == 'ink' else col(cc))) for txt, cc in h['segments']]
        sp, rects = headline_sprite2(segs, h.get('kicker', ''), 540 if h.get('step') else 640)
        _hs[i] = (sp, rects, h.get('step', 0))
    return _hs[i]

HEAD_Y = 46
def draw_head(c, t):
    H_ = PLAN['headlines']; idx = 0
    for i, h in enumerate(H_):
        if t >= h['t'] - 0.05: idx = i
    spr, rects, step = head_sprite(idx); age = t - (H_[idx]['t'] - 0.05)
    if idx > 0 and age < 0.2:
        ps, _, _ = head_sprite(idx - 1); blit(c, ps, W / 2, HEAD_Y + ps.height / 2, 1, 1 - age / 0.2)
    k = clamp(age / 0.2); top = HEAD_Y + (1 - smooth(k)) * 14
    blit(c, spr, W / 2, top + spr.height / 2, 1, k)
    d = ImageDraw.Draw(c); u = smooth((age - 0.18) / 0.35)
    for (x0, x1, y, cc) in rects:
        if u > 0.02: d.rounded_rectangle([x0, top + y, x0 + (x1 - x0) * u, top + y + 7], 3, fill=cc)
    if step:
        total = PLAN.get('total_steps', 7)
        bs = memo(f'badge{step}{total}', lambda: step_badge(step, total)); s, a = pop(t, H_[idx]['t'], 0.3) if age < 0.5 else (1, 1)
        blit(c, bs, 650, 118, max(s, 0.01), 1)

def emote_sprite(kind):
    sd = SD(90, 90)
    if kind == '!':
        sd.rrect(36, 8, 54, 56, 8, fill=PINK, outline=INK, width=3); sd.ellipse(36, 64, 54, 82, fill=PINK, outline=INK, width=3)
    elif kind == '?': sd.text(45, 46, '?', 84, PURPLE, 'm')
    elif kind == 'bulb':
        sd.ellipse(18, 6, 72, 60, fill=YEL, outline=INK, width=3); sd.rrect(32, 58, 58, 78, 6, fill=GREY, outline=INK, width=3)
        for a in (-60, -30, 0, 30, 60):
            x = 45 + math.sin(math.radians(a)) * 40; y = 33 - math.cos(math.radians(a)) * 40
            sd.line([(x, y), (45 + math.sin(math.radians(a)) * 52, 33 - math.cos(math.radians(a)) * 52)], INK, 3)
    elif kind == 'zzz': sd.text(45, 46, 'Zzz', 46, (60, 70, 160), 'm')
    elif kind == 'heart': return heart_sprite(70)
    elif kind == 'star': return star_sprite(70)
    return sd.out()

def draw_emotes(c, t):
    for (t0, t1, k) in PLAN.get('emotes', []):
        if t0 <= t <= t1:
            s, a = pop(t, t0, 0.25); fade = clamp((t1 - t) / 0.2)
            blit(c, memo('em' + k, lambda k=k: emote_sprite(k)), 345, 905 + 4 * math.sin(t * 5), s, a * fade, rot=8 * math.sin(t * 4))

def load_plan(plan, phrases):
    global PLAN, CHUNKS
    PLAN = plan; set_theme(plan.get('theme', 'dots'))
    lib.POSES_DIR = plan.get('poses_dir', 'poses'); lib.FULL.clear(); lib.FULL.update(plan.get('full_poses', []))
    spec = {int(k): v for k, v in plan['chunks'].items()}
    CHUNKS = build_chunks(phrases, spec)

def frame(t):
    c = render_stage(t); draw_head(c, t)
    draw_host(c, t, [tuple(p) for p in PLAN['poses']]); draw_emotes(c, t); draw_caption(c, t, CHUNKS)
    return c

# =====================================================================
# audio: auto SFX mixed under the voiceover
# =====================================================================
def sfx_events(plan):
    ev = {'whoosh': [], 'pop': [], 'click': [], 'thud': [], 'ding': [], 'sparkle': []}
    for i, sp in enumerate(plan['scenes']):
        if i > 0: ev['whoosh'].append(sp['t'] - 0.12)
        ev['pop'].append(sp['t'] + 0.06)
        for k in ('stamp',):
            if sp.get(k): ev['thud'].append(sp[k]['t'])
        for m in sp.get('marks', []):
            if m.get('tap') is not None: ev['click'].append(m['tap'])
        for it in sp.get('items', []):
            if it.get('t') is not None: ev['pop'].append(it['t'])
            if it.get('hi_t') is not None: ev['click'].append(it['hi_t']); ev['ding'].append(it['hi_t'] + 0.2)
        for nd in sp.get('nodes', []): ev['pop'].append(nd['t'])
        if sp.get('send_t') is not None: ev['click'].append(sp['send_t'])
        if sp.get('flip_t') is not None: ev['click'].append(sp['flip_t'])
        if sp.get('post_t') is not None: ev['click'].append(sp['post_t'])
        if sp.get('confetti') is not None: ev['sparkle'].append(sp['confetti'])
        if sp['type'] == 'big_number' and sp.get('coins'): ev['pop'].append(sp['coins'])
        for o in sp.get('overlays', []):
            if o['kind'] == 'stamp' or o['kind'] == 'no_sign': ev['thud'].append(o['t'])
            elif o['kind'] == 'check': ev['ding'].append(o['t'])
            elif o['kind'] in ('sparkles', 'confetti'): ev['sparkle'].append(o['t'])
            elif o['kind'] in ('pill', 'tg_icon', 'arrow'): ev['pop'].append(o['t'])
    return ev

def build_mix(plan, voice_path, out_wav):
    import subprocess, wave
    SR = 44100
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', voice_path, '-ac', '1', '-ar', str(SR), '/tmp/_voice44.wav'], check=True)
    w = wave.open('/tmp/_voice44.wav'); v = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    N = len(v); sfx = np.zeros(N + SR, np.float32); rng = np.random.RandomState(3)
    def tt(d): return np.arange(int(d * SR)) / SR
    def add(t, x, g):
        i = int(max(0, t) * SR)
        if i < N: sfx[i:i + len(x)] += (x * g)[:len(sfx) - i]
    def pop_():
        t = tt(0.09); return np.sin(2 * np.pi * np.cumsum(950 - 5200 * t) / SR) * np.exp(-t * 45)
    def click():
        t = tt(0.05); return rng.randn(len(t)) * np.exp(-t * 220) * 0.6 + np.sin(2 * np.pi * 1900 * t) * np.exp(-t * 110) * 0.7
    def whoosh():
        t = tt(0.32); n = rng.randn(len(t)); k = np.convolve(n, np.ones(24) / 24, 'same'); return (n * 0.35 + k * 1.2) * np.sin(np.pi * np.minimum(1, t / 0.32)) ** 2 * 0.5
    def ding():
        t = tt(0.5); return (np.sin(2 * np.pi * 1318 * t) + 0.4 * np.sin(2 * np.pi * 1977 * t)) * np.exp(-t * 9)
    def sparkle():
        y = np.zeros(int(0.7 * SR))
        for i, f in enumerate((2093, 2637, 3136, 3951)):
            t = tt(0.25); x = np.sin(2 * np.pi * f * t) * np.exp(-t * 18); j = int(i * 0.07 * SR); y[j:j + len(x)] += x
        return y
    def thud():
        t = tt(0.16); return np.sin(2 * np.pi * (120 - 300 * t) * t) * np.exp(-t * 22)
    ev = sfx_events(plan); fn = dict(whoosh=(whoosh, 0.22), pop=(pop_, 0.22), click=(click, 0.30), thud=(thud, 0.5), ding=(ding, 0.16), sparkle=(sparkle, 0.2))
    for k, ts in ev.items():
        f, g = fn[k]
        for t in ts: add(t, f(), g)
    out = v + sfx[:N]; out = out / max(1.0, np.abs(out).max() * 1.02)
    pcm = (np.stack([out, out], 1) * 32767).astype(np.int16)
    wo = wave.open(out_wav, 'wb'); wo.setnchannels(2); wo.setsampwidth(2); wo.setframerate(SR); wo.writeframes(pcm.tobytes()); wo.close()
    return N / SR
