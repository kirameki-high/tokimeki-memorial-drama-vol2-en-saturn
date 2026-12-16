"""Insert Disc screens in English (PAK.DPK: DSKCHG1/2.PAK and their P and S variants).

  DSKCHG1, DSKCHG2     "DISC交換" bar + "CD-ROMをDISC nに交換してください"
  DSKCHG1P, DSKCHG2P   the box + 交換後、決定ボタンを押してください
  DSKCHG1S, DSKCHG2S   the box + CDドアを開けるとマルチプレイヤー画面になります /
                       DISCを入れ替えてゲームをスタートさせてください

The Japanese lettering is masked, the box behind it is filled from its surroundings, and English is
drawn in the original colours. Pictures use the row codec in pak16.py; only changed rows are re-encoded.

usage: diskchange.py IMAGE.bin             patch a build copy in place
       diskchange.py --preview DIR IMAGE   write PNG previews only"""
import hashlib, os, struct, sys
import numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gfx_en, pak16
from gfx_en import SANS_B, text_layer, fit_font, inpaint, dilate

MD5 = {'DSKCHG1.PAK': 'bedcfa53dd50bfe93cf0a1380b1c0ac5', 'DSKCHG2.PAK': '3b3243291be4a4ac41deab684c7d4b9f',
       'DSKCHG1P.PAK': '3697970dc0559a39e434040f4727c8cc', 'DSKCHG2P.PAK': '7a2e4d0324d802eda5e75d76f88b6c5a',
       'DSKCHG1S.PAK': '722881658ddd439319fb02a43d9ba3f0', 'DSKCHG2S.PAK': 'a64b2164904f5bb79631d58619affffd'}
PURPLE = (84, 66, 134, 255)
PINK = (230, 90, 144, 255)
WHITE = (255, 255, 255, 255)

SMALL = {'P': ['After changing discs, press the confirm button.'],
         'S': ['Opening the CD door shows the Multi Player screen.',
               'Swap the disc and start the game from there.']}

def pic_offset(d):
    """Byte offset of the picture inside a DSKCHG pack (after the table and its 8-byte script record)."""
    n = struct.unpack('>I', d[:4])[0]
    return 4 + 4 * n + 8

def to_rgb(rows):
    a = np.array([[0 if p is None else p for p in r] for r in rows], np.uint32)
    return np.dstack([((a >> 10) & 31) << 3, ((a >> 5) & 31) << 3, (a & 31) << 3]).astype(np.uint8)

def from_rgb(rgb, rows):
    """Back to red-high 15-bit, keeping transparent pixels where they were."""
    r, g, b = [(rgb[..., k].astype(np.uint32) >> 3) for k in range(3)]
    a = (r << 10) | (g << 5) | b
    return [[None if old is None else int(v) for v, old in zip(ar, orow)] for ar, orow in zip(a, rows)]

def box_of(rgb):
    """Inner rectangle of the rounded message box (inside its purple border)."""
    R, G, B = [rgb[..., k].astype(int) for k in range(3)]
    purple = (B > R + 20) & (G < R) & (R < 150)
    ys = np.where(purple[:, 60:260].sum(1) > 150)[0]
    ys = ys[ys > 60]
    if len(ys) == 2:
        y0, y1 = ys
    else:                                   # only the top edge is a full line in DSKCHG1/2
        y0 = ys[0]; col = np.where(purple[:, 160])[0]; y1 = col[col > y0 + 40][-1]
    xs = np.where(purple[(y0 + y1) // 2])[0]
    return xs[0] + 3, y0 + 3, xs[-1] - 2, y1 - 2

def lettering(rgb, x0, y0, x1, y1):
    sub = rgb[y0:y1, x0:x1].astype(int)
    lum = sub.sum(2) / 3
    pinkish = (sub[..., 0] - sub[..., 1] > 50)
    m = np.zeros(rgb.shape[:2], bool)
    m[y0:y1, x0:x1] = (lum < 218) | pinkish
    m = dilate(m, 1)
    keep = np.zeros_like(m); keep[y0:y1, x0:x1] = True
    return m & keep

def draw(im, items, shadow=None):
    if shadow:
        sh = text_layer(im.size, [(xy, t, f, s, shadow, an) for xy, t, f, s, _, an in items])
        sh = sh.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(0.6))
        im = Image.alpha_composite(im, sh)
    return Image.alpha_composite(im, text_layer(im.size, items))

def english(name, rows):
    disc = name[6]
    kind = name[7:8]
    rgb = to_rgb(rows)
    x0, y0, x1, y1 = box_of(rgb)
    m = lettering(rgb, x0, y0, x1, y1)
    if not kind:                            # the lilac "DISC交換" bar along the top
        bar = np.zeros_like(m); bar[29:45, 18:120] = True
        lum = rgb.astype(int).sum(2) / 3
        m |= dilate((lum > 215) & bar, 1) & bar
    rgb = inpaint(rgb, m)
    im = Image.fromarray(rgb).convert('RGBA')
    cx, w = (x0 + x1) // 2, x1 - x0 - 12
    halo = (255, 255, 255, 230)
    if not kind:
        im = draw(im, [((27, 37), 'DISC CHANGE', SANS_B, 14, WHITE, 'lm')], shadow=(90, 70, 150, 200))
        big = [((cx, y0 + 21), 'Please insert', SANS_B, 21, PURPLE, 'mm'),
               ((cx, y0 + 48), 'DISC ' + disc, SANS_B, 25, PINK, 'mm')]
        im = draw(im, big, shadow=halo)
    else:
        big = [((cx, y0 + 18), 'Please insert', SANS_B, 21, PURPLE, 'mm'),
               ((cx, y0 + 44), 'DISC ' + disc, SANS_B, 25, PINK, 'mm')]
        im = draw(im, big, shadow=halo)
        lines = SMALL[kind]
        size = min(fit_font(t, SANS_B, 11, w) for t in lines)
        top = y1 - 10 - 13 * (len(lines) - 1) - (4 if len(lines) == 1 else 0)
        small = [((cx, top + 13 * k), t, SANS_B, size, PURPLE, 'mm') for k, t in enumerate(lines)]
        im = draw(im, small, shadow=halo)
    out = np.asarray(im.convert('RGB'))
    return from_rgb(out, rows), im

def convert(name, d):
    off = pic_offset(d)
    rows, _ = pak16.decode(d[off:])
    new, im = english(name, rows)
    return d[:off] + pak16.encode(d[off:], new), im

def build(get, log=print):
    out, prev = {}, {}
    for n in MD5:
        d = get(n)
        if d is None: continue
        if MD5[n] and hashlib.md5(d).hexdigest() != MD5[n]:
            log('  %s differs from the version these graphics were drawn for: left as is' % n); continue
        new, im = convert(n[:-4], d)
        out[n] = new; prev[n] = im
    return out, prev

def apply(img, log=print):
    def get(n):
        try: return gfx_en.dpk_get(img, 'PAK.DPK', n)
        except KeyError: return None
    new, _ = build(get, log)
    for n, d in new.items(): gfx_en.dpk_put(img, 'PAK.DPK', n, d)
    log('  Insert Disc screens in English: %d files' % len(new))
    return len(new)

if __name__ == '__main__':
    if sys.argv[1] == '--preview':
        od, src = sys.argv[2], sys.argv[3]; os.makedirs(od, exist_ok=True)
        _, prev = build(lambda n: gfx_en.dpk_get(src, 'PAK.DPK', n))
        for n, im in prev.items(): im.convert('RGB').save(os.path.join(od, n + '.png'))
        print('written to', od)
    else:
        apply(sys.argv[1])
