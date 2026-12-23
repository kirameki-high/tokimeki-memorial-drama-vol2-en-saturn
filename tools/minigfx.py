"""English graphics for the Vol. 2 mini-games (SHOTPAC.DPK): guitar composer, Cultman show, knitting duel,
dance lesson and the RPG battle. Every file keeps its size and its palettes; only pixel indices change,
so each one goes back in place with dpkpatch.
usage: minigfx.py IMAGE.bin            patch a build copy in place
       minigfx.py --preview DIR IMAGE  write before/after PNGs only"""
import sys, os, struct
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gfx_en

FD = gfx_en.FD
BLACK = FD + 'ArchivoBlack-Regular.ttf'     # heavy face for the big result words
SANS_B = FD + 'LiberationSans-Bold.ttf'
SANS = FD + 'LiberationSans-Regular.ttf'
SERIF_BI = FD + 'LiberationSerif-BoldItalic.ttf'

# ---------------------------------------------------------------- containers
def col(c):
    c = int(c); return ((c & 31) << 3, ((c >> 5) & 31) << 3, ((c >> 10) & 31) << 3)

class Sprite:
    """A 4-bit (or 8-bit) paletted picture inside a pack: clut (u16 array), idx (HxW), and where it lives."""
    def __init__(self, clut, idx, put):
        self.clut, self.idx, self.put = np.array(clut, dtype=np.uint16), idx.copy(), put
    def rgb(self, idx=None):
        idx = self.idx if idx is None else idx
        pal = np.array([col(c) for c in self.clut], np.uint8)
        a = np.dstack([pal[idx], np.where(idx == 0, 0, 255).astype(np.uint8)])
        return Image.fromarray(a, 'RGBA')

def tim_pack(d):
    n = struct.unpack('>I', d[:4])[0]
    offs = list(struct.unpack('>%dI' % n, d[4:4 + 4 * n])) + [len(d)]
    return [(offs[i], offs[i + 1]) for i in range(n)]

def pack_sprite(buf, i):
    """Sprite i of a MINI_TIM-style pack (u32 count, u32 offsets, big-endian 4/8bpp TIMs)."""
    a, b = tim_pack(bytes(buf))[i]
    t = bytes(buf[a:b])
    clut, idx, poff, bpp = gfx_en.timpal(t)
    def put(new):
        buf[a:b] = gfx_en.timpal_pack(t, new, poff, bpp)
    return Sprite(clut[:16 if bpp == 4 else 256], idx, put)

def pack_rgb16(buf, i):
    """16-bit direct TIM i of a pack: returns (HxWx3 uint8, alpha mask, put)."""
    a, b = tim_pack(bytes(buf))[i]
    t = bytes(buf[a:b])
    bl, x, y, w, h = struct.unpack('>IHHHH', t[8:20])
    px = np.frombuffer(t[20:20 + w * h * 2], '>u2').reshape(h, w)
    def put(rgb, stp):
        v = gfx_en.to555(rgb) | np.where(stp, 0x8000, 0).astype(np.uint16)
        buf[a + 20:a + 20 + w * h * 2] = v.astype('>u2').tobytes()
    return gfx_en.from555(px & 0x7fff), (px & 0x8000) != 0, put

def ttp_entries(d):
    n = struct.unpack('>I', d[0x14:0x18])[0]; base = len(d) - struct.unpack('>I', d[0x1c:0x20])[0]
    out, p, clut_at = {}, 0, None
    for i in range(n):
        e = d[0x20 + 40 * i:0x60 + 40 * i]
        nm = e[4:20].split(b'\0')[0].decode('latin1')
        w, h = struct.unpack('>HH', e[24:28]); mode, end = struct.unpack('>HH', e[36:40])
        if mode & 0x38 == 0x28:
            out[nm] = (None, None, w, h); p += w * h * 2; continue
        size = w * h // 2
        if end * 8 - p - size >= 32: clut_at = base + p; p += 32
        out[nm] = (clut_at, base + p, w, h); p = end * 8
    return out

def ttp_sprite(buf, name, clut_from=None):
    """4bpp sprite `name` of a TTP pack. clut_from names a sprite whose palette the game really shows
    (the first sprite of a group carries a stray palette in its slot)."""
    E = ttp_entries(bytes(buf))
    ca, pa, w, h = E[name + '.tim']
    if clut_from: ca = E[clut_from + '.tim'][0]
    clut = struct.unpack('>16H', bytes(buf[ca:ca + 32]))
    raw = np.frombuffer(bytes(buf[pa:pa + w * h // 2]), np.uint8)
    idx = np.zeros(w * h, np.uint8); idx[0::2] = raw >> 4; idx[1::2] = raw & 15
    def put(new):
        new = new.astype(np.uint8).ravel(); buf[pa:pa + w * h // 2] = ((new[0::2] << 4) | new[1::2]).tobytes()
    return Sprite(clut, idx.reshape(h, w), put)

# ---------------------------------------------------------------- drawing helpers
def text_mask(text, font, size, spacing=0, stretch=1.0):
    """1-bit glyph mask, cropped to ink; spacing adds pixels between letters, stretch scales x."""
    f = ImageFont.truetype(font, size)
    if spacing == 0:
        l, t, r, b = f.getbbox(text)
        im = Image.new('1', (r - l + 4, b - t + 4), 0); d = ImageDraw.Draw(im); d.fontmode = '1'
        d.text((2 - l, 2 - t), text, font=f, fill=1)
    else:
        w = int(sum(f.getlength(c) for c in text) + spacing * len(text)) + 8
        l, t, r, b = f.getbbox(text)
        im = Image.new('1', (w, b - t + 4), 0); d = ImageDraw.Draw(im); d.fontmode = '1'; x = 2.0
        for c in text:
            d.text((round(x), 2 - t), c, font=f, fill=1); x += f.getlength(c) + spacing
    a = np.asarray(im).astype(bool)
    ys, xs = np.nonzero(a); a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    if stretch != 1.0:
        a = np.asarray(Image.fromarray(a.astype(np.uint8) * 255).resize(
            (max(1, round(a.shape[1] * stretch)), a.shape[0]), Image.NEAREST)) > 127
    return a

def fit_mask(text, font, w, h, size=None, spacing=0, minstretch=0.7):
    """Largest size whose mask fits w x h (squeezing horizontally down to minstretch if needed)."""
    size = size or h * 2
    while size > 5:
        m = text_mask(text, font, size, spacing)
        if m.shape[0] <= h:
            if m.shape[1] <= w: return m
            s = w / m.shape[1]
            if s >= minstretch: return text_mask(text, font, size, spacing, s)
        size -= 1
    raise ValueError('cannot fit %r in %dx%d' % (text, w, h))

def dilate(m, r=1, diag=True):
    out = m.copy()
    for _ in range(r):
        p = np.pad(out, 1); n = p[1:-1, 1:-1].copy()
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)) + (((1, 1), (1, -1), (-1, 1), (-1, -1)) if diag else ()):
            n |= p[1 + dy:p.shape[0] - 1 + dy, 1 + dx:p.shape[1] - 1 + dx]
        out = n
    return out

def depth(m, cap=12):
    """Distance (in rings) of each set pixel from the nearest unset one: 1 at the edge."""
    d = np.zeros(m.shape, np.int32); cur = m.copy(); k = 0
    while cur.any() and k < cap:
        k += 1; d[cur] = k
        p = np.pad(cur, 1, constant_values=False); e = cur.copy()
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            e &= p[1 + dy:p.shape[0] - 1 + dy, 1 + dx:p.shape[1] - 1 + dx]
        cur = e
    return d

def place(canvas_shape, m, x=None, y=None):
    """Put mask m into a blank canvas, centred unless x/y given."""
    H, W = canvas_shape; out = np.zeros((H, W), bool)
    y = (H - m.shape[0]) // 2 if y is None else y; x = (W - m.shape[1]) // 2 if x is None else x
    out[y:y + m.shape[0], x:x + m.shape[1]] = m[:H - y, :W - x]
    return out

def rowfrac(mask, ncell=1):
    """Relative row of each pixel inside the ink bounding box (split into ncell bands, top to bottom)."""
    ys = np.nonzero(mask.any(1))[0]; y0, y1 = ys.min(), ys.max() + 1
    band = (y1 - y0) / ncell
    r = ((np.arange(mask.shape[0]) - y0) % band) / band
    return np.clip(np.repeat(r[:, None], mask.shape[1], 1), 0, 0.999)

def restyle(old, glyph, rings=1, old_cells=1, new_cells=1, nb=10, old_mask=None, src=None):
    """Paint a glyph mask, grown by `rings` outline rings, in the colouring of the original lettering.
    Ring j (counted from the outside) takes the colour the original uses at that depth from its edge;
    the glyph itself takes the original's core colour. Colours vary with relative height inside each
    cell (one cell per stacked letter / per original character), so gradients carry over."""
    om = (old != 0) if old_mask is None else old_mask
    od = depth(om); orow = rowfrac(om, old_cells)
    full = dilate(glyph, rings); nrow = rowfrac(full, new_cells)
    nd = np.zeros(glyph.shape, np.int32); nd[glyph] = rings + 1
    for j in range(rings, 0, -1):
        ring = dilate(glyph, j) & ~dilate(glyph, j - 1); nd[ring] = rings - j + 1
    if src is not None:                     # [(x0, x1) of the original to copy colours from, per new cell]
        return _restyle_src(old, om, od, orow, glyph, full, nd, nrow, rings, nb, src, new_cells)
    table = {}
    for y, x in zip(*np.nonzero(om)):
        table.setdefault((min(od[y, x], rings + 1), int(orow[y, x] * nb)), []).append(int(old[y, x]))
    table = {k: max(set(v), key=v.count) for k, v in table.items()}
    keys = np.array(list(table.keys()))
    out = np.zeros(glyph.shape, np.uint8)
    for y, x in zip(*np.nonzero(full)):
        k = (nd[y, x], int(nrow[y, x] * nb))
        if k not in table:
            j = np.argmin(np.abs(keys[:, 0] - k[0]) * 100 + np.abs(keys[:, 1] - k[1]))
            k = tuple(keys[j])
        out[y, x] = table[k]
    return out, full

def _restyle_src(old, om, od, orow, glyph, full, nd, nrow, rings, nb, src, new_cells):
    out = np.zeros(glyph.shape, np.uint8); H = glyph.shape[0]
    band = np.zeros(glyph.shape, int)
    ys = np.nonzero(full.any(1))[0]; y0, y1 = ys.min(), ys.max() + 1
    for y in range(H): band[y] = min(new_cells - 1, max(0, int((y - y0) * new_cells / (y1 - y0))))
    for c, (sx0, sx1) in enumerate(src):
        sub = np.zeros_like(om); sub[:, sx0:sx1] = om[:, sx0:sx1]
        r = rowfrac(sub)
        table = {}
        for y, x in zip(*np.nonzero(sub)):
            table.setdefault((min(od[y, x], rings + 1), int(r[y, x] * nb)), []).append(int(old[y, x]))
        table = {k: max(set(v), key=v.count) for k, v in table.items()}; keys = np.array(list(table.keys()))
        for y, x in zip(*np.nonzero(full & (band == c))):
            k = (nd[y, x], int(nrow[y, x] * nb))
            if k not in table:
                k = tuple(keys[np.argmin(np.abs(keys[:, 0] - k[0]) * 100 + np.abs(keys[:, 1] - k[1]))])
            out[y, x] = table[k]
    return out, full

# ---------------------------------------------------------------- lettering styles
def big_word(sp, text, font=BLACK, rings=2, old_cells=1, stack=False, margin=1, widen=1.6, box=None, spacing=None,
             align='c', minstretch=0.7, nb=10, src=None):
    """Outlined display word (or letters stacked one per line) recoloured like the original.
    box=(x0, y0, x1, y1, bg): the word sits on a plain panel of colour bg inside a frame that stays."""
    full = sp.idx
    if box:
        bx0, by0, bx1, by1, bg = box; old = full[by0:by1, bx0:bx1]; om = old != bg
    else:
        old = full; om = old != 0
    H, W = old.shape; r = rings; e = margin + r
    if stack:
        n = len(text); ch = H // n; g = np.zeros((H, W), bool)
        for k, c in enumerate(text):
            if c == ' ': continue
            m = fit_mask(c, font, W - 2 * e, ch - 2 * r, minstretch=0.85)
            s = min(widen, (W - 2 * e) / m.shape[1])
            if s > 1: m = m[:, (np.arange(int(m.shape[1] * s)) / s).astype(int)]
            g[k * ch:(k + 1) * ch] |= place((ch, W), m)
        cnt = n
    else:
        lines = text.split('\n'); n = len(lines); lh = (H - 2 * margin) // n; g = np.zeros((H, W), bool)
        for k, ln in enumerate(lines):
            m = fit_mask(ln, font, W - 2 * e, lh - 2 * r, spacing=2 * r + 1 if spacing is None else spacing,
                         minstretch=minstretch)
            x = None if align == 'c' else e if align == 'l' else W - e - m.shape[1]
            g[margin + k * lh:margin + (k + 1) * lh] |= place((lh, W), m, x=x)
        cnt = n
    out, new = restyle(old, g, r, old_cells, cnt, nb=nb, old_mask=om, src=src)
    if box:
        out[~new] = bg; full[by0:by1, bx0:bx1] = out
    else:
        sp.idx = out
    return sp


def rgb_text(rgb, m, x, y, ink, shadow=None):
    if shadow is not None:
        for dy, dx in ((1, 1), (0, 1), (1, 0)):
            sub = rgb[y + dy:y + dy + m.shape[0], x + dx:x + dx + m.shape[1]]; sub[m[:sub.shape[0], :sub.shape[1]]] = shadow
    sub = rgb[y:y + m.shape[0], x:x + m.shape[1]]; sub[m[:sub.shape[0], :sub.shape[1]]] = ink

KNIT = ['##..##.##..##.##.######',
        '##.##..###.##.##.######',
        '####...######.##...##..',
        '###....######.##...##..',
        '####...##.###.##...##..',
        '##.##..##..##.##...##..',
        '##..##.##..##.##...##..',
        '##..##.##..##.##...##..']

def bitmap(rows):
    return np.array([[c == '#' for c in r] for r in rows], bool)

def knit_sign(buf, i, side):
    """'あみ目 ←' / 'あみ 目→' pointer sign painted into a 16-bit knitting backdrop: becomes 'KNIT' over the arrow."""
    rgb, stp, put = pack_rgb16(buf, i)
    x0 = 63 if side == 'L' else 13; blk = rgb[3:24, x0:x0 + 21].astype(int)
    ink_m = (blk[..., 0] > 200) & (blk[..., 1] > 110) & (blk[..., 2] < 170)
    ink = tuple(np.median(blk[ink_m], 0).astype(np.uint8))
    sh_m = blk.sum(2) < 150; shadow = tuple(np.median(blk[sh_m], 0).astype(np.uint8))
    # the arrow: ink pixels of line 2 on the arrow's side
    ax0 = 0 if side == 'L' else 11
    arrow = (ink_m | sh_m)[11:21, ax0:ax0 + 10]; arrow_px = blk[11:21, ax0:ax0 + 10].copy()
    hole = np.zeros(rgb.shape[:2], bool); hole[3:24, x0:x0 + 21] = ink_m | sh_m
    c = rgb.astype(int); pipe = (c[..., 0] > 150) & (c[..., 1] < 190) & (c[..., 2] < 60)
    hole = dilate(hole, 1) & ~pipe                                    # keep the brass pipe
    rgb = gfx_en.inpaint(rgb, hole, 200)
    m = bitmap(KNIT)
    px0 = 59 if side == 'L' else 0
    tx = px0 + (37 - m.shape[1]) // 2; rgb_text(rgb, m, tx, 4, ink, shadow)
    ax = px0 + (37 - 10) // 2; sub = rgb[14:24, ax:ax + 10]; sub[arrow] = arrow_px[arrow]
    put(rgb, stp)
    return Image.fromarray(rgb)

# ---------------------------------------------------------------- Cultman title logo (MINI_TIM.100 #47 + #48, two 144x144 halves)
def shear(m, k):
    """Italic slant: shift each row right by k * (rows from the bottom)."""
    H, W = m.shape; out = np.zeros((H, W + int(abs(k) * H) + 1), bool)
    for y in range(H):
        s = int(round(k * (H - 1 - y))); out[y, s:s + W] = m[y]
    return out

def paint(idx, m, x, y, c):
    H, W = idx.shape; h, w = m.shape
    ys, xs = np.nonzero(m); ys = ys + y; xs = xs + x
    ok = (ys >= 0) & (ys < H) & (xs >= 0) & (xs < W); idx[ys[ok], xs[ok]] = c

def cultman_logo(left, right, title='QUIZ SQUADRON', word='CULTMAN'):
    idx = np.hstack([left.idx, right.idx]).copy(); H, W = idx.shape     # 144 x 288
    RED, SH, GREY, HI, B2, B7, B9, YEL, CREAM, WHITE = 10, 12, 3, 5, 2, 7, 9, 4, 1, 14
    idx[3:141, 2:W - 2] = RED
    # --- 'CULTMAN': heavy slanted letters, extruded toward a vanishing point below the middle
    m = text_mask(word, BLACK, 60, spacing=3)
    m = np.asarray(Image.fromarray(m.astype(np.uint8) * 255).resize((206, 46), Image.LANCZOS)) > 110
    m = shear(m, 0.22)
    mx, my = (W - m.shape[1]) // 2 + 2, 52
    face = place((H, W), m, mx, my)
    rim = dilate(face, 2)
    vp = np.array([140.0, 137.0])
    # side faces: rays from every rim edge pixel to the vanishing point, shaded by the edge's facing
    f = rim.astype(float); gy, gx = np.gradient(f)
    edge = rim & ~dilate(~rim, 0) & ((gx != 0) | (gy != 0))
    shades = [11, 9, 8, 7, 6, 2]
    ext = np.zeros((H, W), np.uint8)
    pts = np.argwhere(edge)
    for s in np.linspace(0.0, 1.0, 160):
        for (yy, xx) in pts:
            n = np.array([-gx[yy, xx], -gy[yy, xx]]); nn = np.hypot(*n)
            if nn == 0: continue
            lit = (n[0] * -0.55 + n[1] * -0.83) / nn          # light from the upper left
            c = shades[min(5, max(0, int((lit + 1) / 2 * 6 + 1.5)))]
            p = vp + (np.array([xx, yy]) - vp) * s
            X, Y = int(round(p[0])), int(round(p[1]))
            if 0 <= X < W and 3 <= Y < 141: ext[Y, X] = c
    sel = ext > 0; idx[dilate(sel, 1) & (idx == RED)] = SH; idx[sel] = ext[sel]
    idx[rim] = WHITE
    yy, xx = np.mgrid[0:H, 0:W]
    stripe = ((xx + yy // 1) % 14) < 3
    idx[face] = YEL; idx[face & stripe] = CREAM
    # --- title with bevel and the bar either side of it
    t = text_mask(title, SANS_B, 22, spacing=1)
    t = t[:, :min(t.shape[1], 200)]
    tx, ty = (W - t.shape[1]) // 2, 14
    tm = place((H, W), t, tx, ty)
    bar = np.zeros((H, W), bool); bar[41:46, 3:tx - 6] = True; bar[41:46, tx + t.shape[1] + 6:W - 3] = True
    body = tm | bar
    deep = np.zeros((H, W), bool)
    for k in range(1, 4): deep |= np.roll(tm, k, 0)
    allm = body | deep
    idx[dilate(allm, 1) & ~allm & (idx == RED)] = SH
    for k, c in ((3, B9), (2, B7), (1, B2)): idx[np.roll(tm, k, 0) & ~tm] = c
    idx[tm] = GREY; idx[tm & ~np.roll(tm, 1, 1)] = HI
    for r, c in zip(range(41, 46), (HI, GREY, B2, B7, B9)): idx[r][bar[r]] = c
    left.idx, right.idx = idx[:, :144].copy(), idx[:, 144:].copy()

# ---------------------------------------------------------------- anti-aliased labels on a flat panel
def aa_text(text, font, size, spacing=0):
    """8-bit coverage of text (cropped to ink)."""
    f = ImageFont.truetype(font, size)
    w = int(sum(f.getlength(c) for c in text) + spacing * len(text)) + 8; l, t, r, b = f.getbbox(text)
    im = Image.new('L', (w, b - t + 6), 0); d = ImageDraw.Draw(im); x = 3.0
    for c in text:
        d.text((x, 3 - t), c, font=f, fill=255); x += f.getlength(c) + spacing
    a = np.asarray(im).astype(np.float32) / 255
    ys, xs = np.nonzero(a > 0.05)
    return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]

def aa_label(sp, text, font, box, ink, shadow=None, sdx=1, sdy=1, size=None, spacing=0, align='c', pad=1, avoid=()):
    """Clear the panel box=(x0, y0, x1, y1) to its own colour, then write anti-aliased text: ink is an RGB
    colour or (top, bottom) gradient, shadow an RGB drop shadow. Pixels snap to the sprite's palette."""
    x0, y0, x1, y1 = box; idx = sp.idx
    vals, cnt = np.unique(idx[y0:y1, x0:x1], return_counts=True); bg = int(vals[np.argmax(cnt)])
    idx[y0:y1, x0:x1] = bg
    W, H = x1 - x0 - 2 * pad - (sdx if shadow else 0), y1 - y0 - 2 * pad - (sdy if shadow else 0)
    size = size or H + 4
    while True:
        a = aa_text(text, font, size, spacing)
        if a.shape[0] <= H and a.shape[1] <= W: break
        size -= 1
    pal = np.array([col(c) for c in sp.clut], np.float32)
    img = np.repeat(np.repeat(pal[bg][None, None], y1 - y0, 0), x1 - x0, 1)
    ox = pad + ((W - a.shape[1]) // 2 if align == 'c' else 0 if align == 'l' else W - a.shape[1])
    oy = pad + (H - a.shape[0]) // 2
    def blend(alpha, colour, x, y):
        sub = img[y:y + alpha.shape[0], x:x + alpha.shape[1]]
        al = alpha[:sub.shape[0], :sub.shape[1], None]; sub[:] = sub * (1 - al) + colour[:sub.shape[0]] * al
    if shadow: blend(a, np.full((a.shape[0], a.shape[1], 3), shadow, np.float32), ox + sdx, oy + sdy)
    if isinstance(ink[0], (tuple, list)):
        t = np.linspace(0, 1, a.shape[0])[:, None, None]
        c = np.array(ink[0], np.float32) * (1 - t) + np.array(ink[1], np.float32) * t
        c = np.repeat(c, a.shape[1], 1)
    else:
        c = np.full((a.shape[0], a.shape[1], 3), ink, np.float32)
    blend(a, c, ox, oy)
    d = ((img[:, :, None, :] - pal[None, None]) ** 2).sum(3); d[..., [0] + list(avoid)] = 1e9
    idx[y0:y1, x0:x1] = np.argmin(d, 2)
    return sp

def panel(sp, colour):
    ys, xs = np.nonzero(sp.idx == colour); return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1

# ---------------------------------------------------------------- 5x7 pixel letters (guitar prompt)
P57 = {
 'R': ['####.', '#...#', '#...#', '####.', '#.#..', '#..#.', '#...#'],
 'E': ['#####', '#....', '#....', '####.', '#....', '#....', '#####'],
 'L': ['#....', '#....', '#....', '#....', '#....', '#....', '#####'],
 'A': ['.###.', '#...#', '#...#', '#####', '#...#', '#...#', '#...#'],
 'S': ['.####', '#....', '#....', '.###.', '....#', '....#', '####.'],
 '!': ['##', '##', '##', '##', '##', '..', '##'],
 ' ': ['..', '..', '..', '..', '..', '..', '..'],
}

def p57(text, gap=1):
    rows = [''] * 7
    for k, ch in enumerate(text):
        for r in range(7): rows[r] += ('.' * gap if k else '') + P57[ch][r]
    return bitmap(rows)

def guitar_prompt(sp, text='RELEASE L!!'):
    ink = int(np.bincount(sp.idx.ravel(), minlength=16)[1:].argmax()) + 1
    m = p57(text); sp.idx[:] = 0
    paint(sp.idx, m, (sp.idx.shape[1] - m.shape[1]) // 2, 0, ink)
    return sp

# ---------------------------------------------------------------- dance lesson (MINI_TIM.002)
def dance_level(sp, text):
    """32x26 level tab: light letters on a coloured panel (rows 2-23, columns 1-30)."""
    idx = sp.idx; panel_c = int(idx[3, 2])
    cnt = np.bincount(idx[5:21, 2:29].ravel(), minlength=16); cnt[panel_c] = 0; ink = int(cnt.argmax())
    idx[4:22, 1:30] = panel_c
    m = fit_mask(text, SANS_B, 26, 13, minstretch=0.8)
    paint(idx, m, 2 + (27 - m.shape[1]) // 2, 4 + (18 - m.shape[0]) // 2, ink)
    return sp

MISS = {'M': ['##...##', '###.###', '#######', '##.#.##', '##...##', '##...##'],
        'I': ['######', '..##..', '..##..', '..##..', '..##..', '######'],
        'S': ['.#####', '##....', '.####.', '....##', '....##', '#####.']}

def dance_miss(sp, text='MISS'):
    """'失敗' heading of the vertical miss meter: stacked bold pixel capitals."""
    idx = sp.idx; bg = int(idx[2, 5])
    idx[6:35, 4:19] = bg
    y = 7
    for c in text:
        m = bitmap(MISS[c]); x = 4 + (15 - m.shape[1]) // 2
        paint(idx, m, x + 1, y, 15); paint(idx, m, x, y, 13); y += 7
    return sp

# ---------------------------------------------------------------- RPG battle (MINI_TIM.003 / .007 / .103)
def white_on(sp):
    pal = np.array([col(c) for c in sp.clut], int)
    ink = int(np.argmin(((pal - 248) ** 2).sum(1) + (np.arange(len(pal)) == 0) * 10 ** 9))
    vals, cnt = np.unique(sp.idx[(sp.idx != ink) & (sp.idx != 0)], return_counts=True)
    return ink, int(vals[np.argmax(cnt)])

def rpg_label(sp, text, align='l', pad=3, size=12, font=None, rows=None):
    """White text on the navy menu plate: clears the plate between its side rails and writes text."""
    ink, bg = white_on(sp); idx = sp.idx
    r0, r1 = rows or (1, idx.shape[0] - 2)
    plate = np.all((idx[r0:r1] == bg) | (idx[r0:r1] == ink), 0)
    cols = np.nonzero(plate)[0]; x0, x1 = cols.min(), cols.max() + 1
    idx[r0:r1, x0:x1][idx[r0:r1, x0:x1] == ink] = bg
    w = x1 - x0 - 2 * pad
    for sz in (size, size - 1):
        m = text_mask(text, font or SANS, sz)
        if m.shape[1] <= w: break
    if m.shape[1] > w:
        m = np.asarray(Image.fromarray(m.astype(np.uint8) * 255).resize((w, m.shape[0]), Image.BOX)) > 100
    x = x0 + pad if align == 'l' else x0 + (x1 - x0 - m.shape[1]) // 2
    y = r0 + max(0, (r1 - r0 - m.shape[0]) // 2) if rows else 2 + (11 - m.shape[0]) // 2 + 1
    paint(idx, m, x, y, ink)
    return sp

def rpg_name(sp, box, text, size=12):
    """Replace the white name inside box=(x0, y0, x1, y1) of a status window, keeping the window."""
    ink, bg = white_on(sp); x0, y0, x1, y1 = box; sub = sp.idx[y0:y1, x0:x1]; sub[sub == ink] = bg
    m = text_mask(text, SANS, size)
    paint(sp.idx, m, x0, y0 + (y1 - y0 - m.shape[0]) // 2, ink)
    return sp

def dict_cover(sp, text='DICTIONARY', box=(25, 41, 96, 64)):
    """'国語辞典' stamped in gold on the cover label of the megaton dictionary."""
    x0, y0, x1, y1 = box; idx = sp.idx; idx[y0:y1, x0:x1] = 14
    m = fit_mask(text, SANS_B, x1 - x0 - 6, 13, minstretch=0.75)
    x = x0 + (x1 - x0 - m.shape[1]) // 2; y = y0 + (y1 - y0 - m.shape[0]) // 2
    paint(idx, m, x, y + 1, 10)                       # shadow
    paint(idx, m, x, y, 7)
    top = m & ~np.vstack([np.zeros((1, m.shape[1]), bool), m[:-1]])
    paint(idx, top, x, y, 8)
    return sp

def the_end(sp, text='THE END'):
    """'おしまい' (vertical, 24x112) as stacked capitals."""
    return big_word(sp, text, font=BLACK, rings=1, stack=True, old_cells=4, widen=1.0)

# ---------------------------------------------------------------- what goes where
def _knit(buf, n):
    """Knitting duel words; the two knitting packs hold the same set at different slots."""
    S = {'MINI_TIM.001': dict(draw=(11, 12), end=(13,), done=(17, 18, 19), win=(20, 21, 22), lose=(72, 73, 74), sign=((8, 'L'), (10, 'R'))),
         'MINI_TIM.006': dict(draw=(5, 6), end=(7,), done=(11, 12, 13), win=(14, 15, 16), lose=(43, 44, 45), sign=((2, 'L'), (4, 'R')))}[n]
    for i in S['draw']: _do(buf, i, lambda s: big_word(s, 'DRAW', rings=3))
    for i in S['end']: _do(buf, i, lambda s: big_word(s, 'END', rings=2))
    for i in S['done']:
        _do(buf, i, lambda s: big_word(s, 'DONE', rings=2, stack=True, old_cells=2, box=_inner_box(s)))
    for i in S['win']: _do(buf, i, lambda s: big_word(s, 'WIN', rings=3, stack=True, old_cells=2))
    for i in S['lose']: _do(buf, i, lambda s: big_word(s, 'LOSE', rings=3, stack=True, old_cells=2))
    for i, side in S['sign']: knit_sign(buf, i, side)

def _inner_box(sp):
    """The plain panel inside the dotted frame of the 'complete' banner."""
    bg = int(sp.idx[10, 3]); return (3, 9, sp.idx.shape[1] - 3, sp.idx.shape[0] - 3, bg)

def _do(buf, i, fn):
    sp = pack_sprite(buf, i); fn(sp); sp.put(sp.idx)

RPG = {1: 'Defend', 2: 'Item', 4: 'Attack', 6: 'Skill',
       8: 'Gunpowder', 10: 'Half-HP Drug', 11: 'Odd Drug (Grn)', 12: 'Cult Suit', 13: 'Laser Cannon',
       14: 'Megaton Dictionary', 15: 'Full-HP Drug', 16: 'Odd Drug (Red)', 18: 'Crystal Drug', 19: 'Odd Drug (Yel)',
       20: 'Flame Knitting', 21: 'Mariachi Cannon', 22: 'Charm Dance', 23: 'Rage Backfist',
       25: 'Inspect', 27: 'Use on Self', 29: 'Use on Foe'}
RPG_LINES = {33: ("On my pride as a man, I won't lose!", 2), 34: ('Sode-ryu!', 1), 35: ('Tan Yudon!', 1), 36: ('Doryaaah!', 1)}

def _rpg_fns():
    """Edits for the battle pack MINI_TIM.003, keyed by slot. The other battle packs reuse many of the same
    pictures at other slots, so they are matched by their pixels."""
    F = {i: (lambda s, t=t, i=i: rpg_label(s, t, align='c' if i < 7 else 'l')) for i, t in RPG.items()}
    F.update({i: (lambda s, t=t, p=p: rpg_label(s, t, pad=p)) for i, (t, p) in RPG_LINES.items()})
    F[166] = F[167] = the_end
    F[195] = dict_cover
    return F

def _rpg(packs):
    F = _rpg_fns(); ref = packs.get('MINI_TIM.003')
    known = {}
    if ref is not None:
        for i in F:
            known[pack_sprite(ref, i).idx.tobytes() + bytes(str(pack_sprite(ref, i).idx.shape), 'ascii')] = F[i]
    named = {('MINI_TIM.007', 106): lambda s: rpg_name(s, (33, 14, 72, 27), 'Punks'),
             ('MINI_TIM.007', 107): lambda s: rpg_name(s, (16, 37, 45, 50), 'Shiori'),
             ('MINI_TIM.103', 97): lambda s: rpg_name(s, (16, 37, 45, 50), 'Shiori'),
             ('MINI_TIM.103', 98): lambda s: rpg_name(s, (33, 14, 60, 27), 'Boss')}
    for n, buf in packs.items():
        if n not in ('MINI_TIM.003', 'MINI_TIM.007', 'MINI_TIM.103'): continue
        todo = []
        for i in range(len(tim_pack(bytes(buf)))):
            try: sp = pack_sprite(buf, i)
            except Exception: continue
            fn = named.get((n, i)) or known.get(sp.idx.tobytes() + bytes(str(sp.idx.shape), 'ascii'))
            if fn: todo.append((i, fn))
        for i, fn in todo: _do(buf, i, fn)

GTCOMPO_PARTS = {'part_az0': 'Verse, 1st half', 'part_stg': 'Verse, 1st half', 'part_ak0': 'Verse, 2nd half',
                 'part_bm0': 'Pre-chorus', 'part_sb0': 'Chorus'}

def _gtcompo(buf):
    for n, t in GTCOMPO_PARTS.items():
        sp = ttp_sprite(buf, n, 'part_az0')
        aa_label(sp, t, SERIF_BI, panel(sp, 14), ((120, 248, 112), (16, 248, 32)), (200, 200, 176), 2, 2); sp.put(sp.idx)
    for n in ('syou0102', 'syou0104', 'syou0304', 'syou0506', 'syou0508', 'syou0708', 'syou0912', 'syou1316'):
        sp = ttp_sprite(buf, n, 'syou0104')
        aa_label(sp, 'Bars %d-%d' % (int(n[4:6]), int(n[6:8])), SANS_B, panel(sp, 14),
                 ((208, 184, 120), (192, 176, 96)), (240, 232, 184), 1, 1, size=14); sp.put(sp.idx)

def _cultman(buf):
    _do(buf, 40, lambda s: big_word(s, 'FOUR\nGENERALS', rings=2, margin=0, src=[(60, 116), (0, 58)]))
    _do(buf, 44, lambda s: big_word(s, 'The Final Battle!', font=SANS_B, rings=1, box=(0, 3, 144, 21, 8), align='r', spacing=1, margin=2))
    _do(buf, 45, lambda s: big_word(s, "The Empire's Trap!", font=SANS_B, rings=1, box=(0, 3, 144, 21, 8), align='l', spacing=1, margin=2))
    a, b = pack_sprite(buf, 47), pack_sprite(buf, 48); cultman_logo(a, b); a.put(a.idx); b.put(b.idx)

# ---------------------------------------------------------------- name entry (NENTCH2S.PAC): page tabs, NO! button
# The pack's sprites are stored back to back, each a 32-byte little-endian RGB555 CLUT then 4 bpp pixels.
# The four page tabs (48x24, dim and lit) sit at 0x820: かな, 漢字, カナ, 記号, each dim then lit.
TAB_FONT = {
 'K': ['#..#', '#..#', '#.#.', '##..', '#.#.', '#..#', '#..#', '....'],
 'H': ['#..#', '#..#', '#..#', '####', '#..#', '#..#', '#..#', '....'],
 'A': ['.##.', '#..#', '#..#', '####', '#..#', '#..#', '#..#', '....'],
 'B': ['###.', '#..#', '#..#', '###.', '#..#', '#..#', '###.', '....'],
 'C': ['.##.', '#..#', '#...', '#...', '#...', '#..#', '.##.', '....'],
 'a': ['....', '....', '.##.', '...#', '.###', '#..#', '.###', '....'],
 'n': ['....', '....', '###.', '#..#', '#..#', '#..#', '#..#', '....'],
 'r': ['...', '...', '#.#', '##.', '#..', '#..', '#..', '...'],
 't': ['.#.', '.#.', '###', '.#.', '.#.', '.#.', '..#', '...'],
 'i': ['#', '.', '#', '#', '#', '#', '#', '.'],
 'j': ['.#', '..', '.#', '.#', '.#', '.#', '.#', '#.'],
}
NAME_TABS = ['Hira', 'Kanji', 'Kata', 'ABC']           # かな, 漢字, カナ, 記号 (Latin letters live on the 記号 page)

def name_tabs(buf):
    base, w, h = 0x820, 48, 24; size = 32 + w * h // 2
    for k in range(8):
        o = base + k * size
        a = np.frombuffer(bytes(buf[o + 32:o + size]), np.uint8)
        idx = np.empty(w * h, np.uint8); idx[0::2] = a >> 4; idx[1::2] = a & 15; idx = idx.reshape(h, w)
        area = idx[6:16, 9:32]
        vals, cnt = np.unique(area, return_counts=True); order = np.argsort(-cnt)
        fill, ink = int(vals[order[0]]), int(vals[order[1]])
        idx[5:17, 5:36][idx[5:17, 5:36] == ink] = fill
        rows = [''.join(TAB_FONT[c][r] + '.' for c in NAME_TABS[k // 2])[:-1] for r in range(8)]
        x0 = 21 - len(rows[0]) // 2
        for r, line in enumerate(rows):
            for c, ch in enumerate(line):
                if ch == '#': idx[7 + r, x0 + c] = ink
        flat = idx.reshape(-1)
        buf[o + 32:o + size] = ((flat[0::2] << 4) | flat[1::2]).astype(np.uint8).tobytes()

# The confirm buttons (40x30, 4 bpp) follow the tabs at 0x1b20: OK! dim, OK! lit, NG! dim, NG! lit.
# NG! becomes NO!: the N from NG!, the O from OK! (same state, same palette), the ! kept.
def name_buttons(buf):
    base, w, h = 0x1b20, 40, 30; size = 32 + w * h // 2
    def get(k):
        o = base + k * size; a = np.frombuffer(bytes(buf[o + 32:o + size]), np.uint8)
        idx = np.empty(w * h, np.uint8); idx[0::2] = a >> 4; idx[1::2] = a & 15
        return o, idx.reshape(h, w)
    for lit in (0, 1):
        _, ok = get(lit); o, ng = get(2 + lit)
        assert buf[base + lit * size:base + lit * size + 32] == buf[o:o + 32]
        new = ng.copy(); bg = ng[14, 22]
        new[10:20, 6:27] = bg
        new[10:20, 7:15] = ng[10:20, 8:16]          # N (spaced like OK!: 1 px gaps)
        new[10:20, 16:26] = ok[10:20, 7:17]         # O
        flat = new.reshape(-1)
        buf[o + 32:o + size] = ((flat[0::2] << 4) | flat[1::2]).astype(np.uint8).tobytes()

def name_entry(buf):
    name_tabs(buf); name_buttons(buf)

JOBS = {
    'NENTCH2S.PAC': name_entry,
    'GUITAR.TTP': lambda b: (lambda s: (guitar_prompt(s), s.put(s.idx)))(ttp_sprite(b, 'git_7c')),
    'GTCOMPO.TTP': _gtcompo,
    'MINI_TIM.001': lambda b: _knit(b, 'MINI_TIM.001'),
    'MINI_TIM.006': lambda b: _knit(b, 'MINI_TIM.006'),
    'MINI_TIM.002': lambda b: [_do(b, i, lambda s, t=t: dance_level(s, t)) for i, t in
                               ((43, 'Drill'), (44, 'Easy'), (45, 'Med'), (46, 'Hard'))] + [_do(b, 60, dance_miss)],
    'MINI_TIM.100': _cultman,
    'MINI_TIM.101': lambda b: _do(b, 33, lambda s: big_word(s, 'START!', rings=2, nb=1)),
    'MINI_TIM.106': lambda b: _do(b, 73, lambda s: big_word(s, 'START!', rings=2, nb=1)),
    'MANZAI.TTP': lambda b: manzai(b),
}
RPG_PACKS = ('MINI_TIM.003', 'MINI_TIM.007', 'MINI_TIM.103')

# The edits address pictures by slot, so they only run on the exact files they were written for (Disc 1).
KNOWN = {
    'NENTCH2S.PAC': '77235a8b58511f1b43a0b9b0e1d33f23',
    'GUITAR.TTP': 'b29d68bf521b7bf30e4b06d93b6546a6',
    'GTCOMPO.TTP': 'a6444849028626d9920756f606078d27',
    'MINI_TIM.001': '246b98efee8299828a35b956080c4a04',
    'MINI_TIM.006': 'b43bd288eb681be3840181d5e4ac5cf5',
    'MINI_TIM.002': '0cc6dffec1a84377327bc4983dfa9c2b',
    'MINI_TIM.100': '056e619d76834b8d89540521760e5735',
    'MINI_TIM.101': 'cc845608654106928c41eed6663cbd64',
    'MINI_TIM.106': '97ff3a86d6ce29bee4eb3f46c10ab126',
    'MINI_TIM.003': 'e726ff00692c6acef45152caf86ff255',
    'MINI_TIM.007': '6810fc97bbb73e58d74af73c61108362',
    'MINI_TIM.103': '7f938ef2993e7864724de79542c197d3',
    'MANZAI.TTP': '98a9b74e58269b9348737a24e8be938f',
}

def build(get, log=print):
    """get(name) -> original bytes (or None). Returns {name: new bytes} for every changed file."""
    import hashlib
    raw = get
    def get(n):
        d = raw(n)
        if d is None: return None
        if hashlib.md5(d).hexdigest() != KNOWN[n]:
            log('  %s differs from the version these graphics were drawn for: left in Japanese' % n); return None
        return d
    out = {}
    for n, fn in JOBS.items():
        d = get(n)
        if d is None: continue
        buf = bytearray(d); fn(buf); assert len(buf) == len(d)
        if bytes(buf) != d: out[n] = bytes(buf)
    packs = {n: bytearray(get(n)) for n in RPG_PACKS if get(n) is not None}
    orig = {n: bytes(b) for n, b in packs.items()}
    ref = {'MINI_TIM.003': bytearray(orig['MINI_TIM.003'])} if 'MINI_TIM.003' in orig else {}
    for n, buf in packs.items():
        one = dict(ref); one[n] = buf
        _rpg(one if n != 'MINI_TIM.003' else {n: buf})
        if bytes(buf) != orig[n]: out[n] = bytes(buf)
    return out

def apply(img, log=print):
    def get(n):
        try: return gfx_en.dpk_get(img, 'SHOTPAC.DPK', n)
        except KeyError: return None
    new = build(get, log)
    for n, d in new.items(): gfx_en.dpk_put(img, 'SHOTPAC.DPK', n, d)
    log('  mini-game graphics in English: %d files (%s)' % (len(new), ', '.join(sorted(new))))
    return len(new)

# ---------------------------------------------------------------- comedy (MANZAI.TTP): 16-bit backdrops in two 144x144 halves
def ttp_rgb16(buf, name):
    """16-bit direct entry of a TTP pack: (HxWx3, stp mask, put)."""
    d = bytes(buf); n = struct.unpack('>I', d[0x14:0x18])[0]; base = len(d) - struct.unpack('>I', d[0x1c:0x20])[0]
    p = 0
    for i in range(n):
        e = d[0x20 + 40 * i:0x60 + 40 * i]
        nm = e[4:20].split(b'\0')[0].decode('latin1')
        w, h = struct.unpack('>HH', e[24:28]); mode, end = struct.unpack('>HH', e[36:40])
        if mode & 0x38 == 0x28:
            if nm == name + '.tim':
                a = base + p; px = np.frombuffer(d[a:a + w * h * 2], '>u2').reshape(h, w)
                def put(rgb, stp, a=a, w=w, h=h):
                    v = gfx_en.to555(rgb) | np.where(stp, 0x8000, 0).astype(np.uint16)
                    buf[a:a + w * h * 2] = v.astype('>u2').tobytes()
                return gfx_en.from555(px & 0x7fff), (px & 0x8000) != 0, put
            p += w * h * 2
        else:
            p = end * 8
    raise KeyError(name)

def _split_put(buf, name, rgb, stp):
    for k, sfx in enumerate('ab'):
        _, _, put = ttp_rgb16(buf, name + sfx); put(rgb[:, 144 * k:144 * (k + 1)], stp[:, 144 * k:144 * (k + 1)])

def _halves(buf, name):
    a, sa, _ = ttp_rgb16(buf, name + 'a'); b, sb, _ = ttp_rgb16(buf, name + 'b')
    return np.hstack([a, b]).copy(), np.hstack([sa, sb])

def manzai(buf):
    """Stage sign 漫才 -> COMEDY (stacked, brush black on the white board) and the chalkboard 漫才練習 ->
    Comedy Practice (chalk on the green board)."""
    rgb, stp = _halves(buf, '01back_')
    x0, y0, x1, y1 = 24, 59, 43, 106
    c = rgb[y0:y1, x0:x1].astype(int); ink_m = c.sum(2) < 200
    ink = np.median(c[ink_m], 0).astype(np.uint8)
    blank = np.vstack([c[0:5, 1:-1], c[-4:, 1:-1]]).reshape(-1, 3)      # board above and below the word
    rgb[63:104, 25:x1] = np.median(blank, 0).astype(np.uint8)
    word = 'COMEDY'; ch = (101 - 64) // len(word) + 1; y = 64
    for L in word:
        m = fit_mask(L, BLACK, 15, ch - 1, minstretch=0.9)
        sub = rgb[y:y + m.shape[0], x0 + (x1 - x0 - m.shape[1]) // 2:][:, :m.shape[1]]; sub[m] = ink; y += ch
    _split_put(buf, '01back_', rgb, stp)
    rgb, stp = _halves(buf, '02back_')
    bx0, by0, bx1, by1 = 104, 23, 182, 42
    c = rgb.astype(int); chalk = np.zeros(rgb.shape[:2], bool)
    chalk[by0:by1, bx0:bx1] = c[by0:by1, bx0:bx1].sum(2) > 450
    colour = np.median(c[chalk], 0)
    rgb = gfx_en.inpaint(rgb, dilate(chalk, 1), 300)
    a = aa_text('Comedy Practice', SANS, 14)
    ox, oy = (bx0 + bx1) // 2 - a.shape[1] // 2, (by0 + by1) // 2 - a.shape[0] // 2
    sub = rgb[oy:oy + a.shape[0], ox:ox + a.shape[1]].astype(np.float32); al = (a * 0.9)[..., None]
    rgb[oy:oy + a.shape[0], ox:ox + a.shape[1]] = (sub * (1 - al) + colour * al).astype(np.uint8)
    _split_put(buf, '02back_', rgb, stp)

if __name__ == '__main__':
    if sys.argv[1] == '--preview':
        od, src = sys.argv[2], sys.argv[3]; os.makedirs(od, exist_ok=True)
        get = (lambda n: open(os.path.join(src, n), 'rb').read() if os.path.exists(os.path.join(src, n)) else None) \
            if os.path.isdir(src) else (lambda n: gfx_en.dpk_get(src, 'SHOTPAC.DPK', n))
        for n, d in build(get).items(): open(os.path.join(od, n), 'wb').write(d)
        print('written to', od)
    else:
        apply(sys.argv[1])
