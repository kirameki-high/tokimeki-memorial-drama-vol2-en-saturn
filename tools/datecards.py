"""Date/time cards, the opening season card and the closing credit in English (DATA.DPK scene files).

A scene that opens on a new day shows a blue card in the top-left corner: a date line (9月25日(木))
and a time or place (放課後, 駅前...). Both are small pictures inside the scene's XDT, next to the
empty 88x32 card. Each picture has a record (x, y, w, h, then its chunk index) that places it on the
card. This module redraws every such picture in English on a crop of the card itself, widens the
place line where the English needs it (centred, record updated), re-encodes the chunk with
xdtimg.encode and writes the XDT back at its original size (it may not grow; the slack is zero-filled).

usage: datecards.py IMAGE.bin             patch a build copy in place
       datecards.py --preview DIR IMAGE   write PNG previews only"""
import datetime, hashlib, os, struct, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gfx_en, xdtimg

FONT = gfx_en.FD + 'LiberationSans-Bold.ttf'
RED = (240, 64, 64)

MD5 = {
    'S0010.XDT': 'c8851c5ae0cc39055ee54962f750c8cc',
    'S0012.XDT': 'c6b031075402de904feb9636c350ec1e',
    'S00BE.XDT': '06cdcd88a7c79c8946e82d6eb8231286',
    'S00CD.XDT': 'da9ccfbdf51ffccd20f8a2bc7a9fadce',
    'S00E6.XDT': '0acd096163c0f931d8b9e1c8636f6d8d',
    'S00E7.XDT': '14654395756463fc3bbb0b7b2a771308',
    'S00FF.XDT': '2d7f4f8553ed430c86bd1592f81a9160',
    'S010A.XDT': '6aa79ab9f3ebb0374c3d3855e7ae3c6d',
    'S00E8.XDT': '6a53e03ec101f5002e6b30683aa91ba5',
    'S00E9.XDT': 'abf6182e12c87c8ebc98ce722d57284e',
    'S0163.XDT': '9223285c246568a93b2f9dde0d701009',
}

# Each original picture (md5 of its decoded pixels, first 8 hex digits) -> what it says.
# Dates are 1997 (month, day); 9/28 and 10/5 are Sundays and 10/10 a holiday (Sports Day): red in the original.
PLACES = {'lunch': 'Lunch Break', 'after': 'After School', 'festival': 'Festival Day', 'studio': 'Studio',
          'station': 'Station', 'home_way': 'Going Home', 'home': 'At Home'}
PIECES = {
    '68dfb5c4': (9, 25), 'b0a294a5': (9, 26), 'a736ed63': (9, 27), 'a3d7b597': (9, 29), '251850da': (9, 30),
    'cb53822a': (10, 1), '86290801': (10, 2), 'aacb1e6f': (10, 3), '1e2b95fd': (10, 4), 'e51a89ce': (10, 6),
    '23176863': (10, 7), '46ba8a9a': (10, 8), 'be08415d': (10, 9), '98c0e9a9': (10, 11),
    '1c47d2e1': 'lunch', '626b15b1': 'after', 'f9e74cd6': 'festival',
    'bf9e13ff': (9, 25), '71ddb92a': (9, 26), '3cd0b263': (9, 27), '7f7fb1e0': (9, 29), '6ea6e35b': (10, 1),
    '1644c124': (10, 2), '3091bc58': (10, 3), 'eb8551e0': (10, 4), '09ed9d0a': (10, 6), '704928f5': (10, 8),
    '6d8fb26d': (10, 9), 'f7a66c18': 'lunch', 'c62c1a8f': 'after',
    '3f7aa31f': (9, 28), '40a04ee6': (10, 10), 'b9a509a2': 'studio', 'd8cb8b9c': (10, 5), '0588a18c': 'station',
    '33e6b566': (9, 25), '7a8505f5': (9, 26), '0e815b83': (9, 27), '702d4e17': (9, 29), '65dc2a2f': 'home_way',
    'cfd7f1f0': (10, 2), '20d8ccf8': (10, 4), '9905de1a': (10, 7), 'a58a78bc': (10, 8), 'b0a3d944': 'home_way',
    'd323e28f': (10, 5), '56281148': (10, 10), 'aaa8e135': 'home', 'b80c5fe1': (10, 10), '9dc7e1fe': 'station',
}
HOLIDAYS = {(10, 10)}

def date_text(m, d):
    return datetime.date(1997, m, d).strftime('%a, %b ') + str(d)

def rgb(a):
    return (np.dstack([a & 31, (a >> 5) & 31, (a >> 10) & 31]) * 8).astype(np.uint8)

def vdp(r):
    r = r.astype(np.uint16) >> 3
    return r[..., 0] | (r[..., 1] << 5) | (r[..., 2] << 10) | 0x8000

def label(bg, text, red_upto=0):
    """White text (red for the first red_upto characters), 4 anti-aliasing levels to keep the chunk small."""
    h, w = bg.shape[:2]; S = 4
    f = ImageFont.truetype(FONT, 10 * S)
    out = bg.astype(float)
    parts = [(text[:red_upto], RED), (text[red_upto:], (255, 255, 255))] if red_upto else [(text, (255, 255, 255))]
    d0 = ImageDraw.Draw(Image.new('L', (1, 1)))
    bb = d0.textbbox((0, 0), text, font=f); tw = bb[2] - bb[0]
    x = (w * S - tw) // 2 - bb[0]; y = (h * S - (bb[3] - bb[1])) // 2 - bb[1]
    for part, col in parts:
        if not part: continue
        L = Image.new('L', (w * S, h * S)); ImageDraw.Draw(L).text((x, y), part, font=f, fill=255)
        a = np.round(np.asarray(L.resize((w, h), Image.LANCZOS)).astype(float) / 255 * 4) / 4
        out = out * (1 - a[..., None]) + np.array(col) * a[..., None]
        x += d0.textlength(part, font=f)
    return out.clip(0, 255).astype(np.uint8), tw / S

def text_width(text):
    f = ImageFont.truetype(FONT, 40)
    return ImageDraw.Draw(Image.new('L', (1, 1))).textlength(text, font=f) / 4

def find_record(x, t, k, w, h):
    for p in range(0x18, t - 3, 2):
        if struct.unpack('>I', x[p:p + 4])[0] == k and struct.unpack('>HH', x[p - 4:p]) == (w, h):
            return p - 8
    raise KeyError(k)

def sizes(x, t):
    S = set()
    for i in range(0x18, t - 4, 2):
        w, h = struct.unpack('>HH', x[i:i + 4])
        if 8 <= w <= 320 and 8 <= h <= 240 and w % 2 == 0: S.add((w, h))
    return S

def decode_chunk(ch, S):
    cands = []
    for (w, h) in S:
        try: px, end = xdtimg.decode(ch, w, h, start=8)
        except Exception: continue
        if len(ch) - 4 <= end <= len(ch):
            a = np.array(px, np.uint16).reshape(h, w); cands.append((np.mean(a[1:] != a[:-1]), w, h, a))
    if not cands: return None
    cands.sort(key=lambda c: c[0]); return cands[0][1:]

def redraw(x, default_box=None):
    """Returns (new XDT bytes of the same size, list of preview images)."""
    t, ents = xdtimg.chunk_table(x)
    S = {s for s in sizes(x, t) if s[1] == 12 or s == (88, 32)}
    dec = {}
    for k, (o, s, fl) in enumerate(ents):
        ch = x[o:o + s]
        if ch[:2] == b'\x80\x30' and s < 4000:
            r = decode_chunk(ch, S)
            if r: dec[k] = r
    box = next((a for w, h, a in dec.values() if (w, h) == (88, 32)), default_box)
    boxrgb = rgb(box)
    out = bytearray(x); new_chunks = {}; prev = []
    for k, (w, h, a) in dec.items():
        key = hashlib.md5(a.astype(np.uint16).tobytes()).hexdigest()[:8]
        what = PIECES.get(key)
        if what is None or h != 12: continue
        r = find_record(x, t, k, w, h); X, Y = struct.unpack('>HH', x[r:r + 4])
        if isinstance(what, tuple):
            text = date_text(*what)
            red = 3 if datetime.date(1997, *what).weekday() == 6 or what in HOLIDAYS else 0
            W, NX = w, X
        else:
            text = PLACES[what]; red = 0
            W = max(w, min(80, int(text_width(text) + 8) // 2 * 2)); NX = (88 - W) // 2
        img, tw = label(boxrgb[Y:Y + 12, NX:NX + W], text, red)
        assert tw <= W - 2, (text, tw, W)
        stream = xdtimg.encode(list(vdp(img).reshape(-1)), W, 12)
        stream += b'\0' * (-len(stream) % 4)
        new_chunks[k] = x[ents[k][0]:ents[k][0] + 8] + stream
        out[r:r + 8] = struct.pack('>HHHH', NX, Y, W, 12)
        prev.append((text, img))
    return rebuild(x, new_chunks, out), prev

def rebuild(x, new_chunks, head=None):
    """XDT with some chunks replaced (k -> whole chunk bytes); later chunks move, the file keeps its size."""
    t, ents = xdtimg.chunk_table(x); head = head if head is not None else x
    first = min(o for o, s, fl in ents)
    body = bytearray(); table = []; pos = first
    for k, (o, s, fl) in enumerate(ents):
        ch = new_chunks.get(k, x[o:o + s])
        table.append((pos, len(ch), fl)); body += ch; pos += len(ch)
    new = bytearray(head[:first]) + body
    for j, (o, s, fl) in enumerate(table):
        new[t + 8 * j:t + 8 * j + 8] = struct.pack('>II', o | fl, s)
    assert len(new) <= len(x), 'grew by %d bytes' % (len(new) - len(x))
    return bytes(new) + b'\0' * (len(x) - len(new))

def chunk(x, k, w, h):
    t, ents = xdtimg.chunk_table(x); o, s, fl = ents[k]
    px, _ = xdtimg.decode(x[o:o + s], w, h, start=8)
    return rgb(np.array(px, np.uint16).reshape(h, w))

def put_chunk(x, k, img):
    t, ents = xdtimg.chunk_table(x); o = ents[k][0]
    h, w = img.shape[:2]; v = vdp(img)
    st = xdtimg.encode(list(v.reshape(-1)), w, h); st += b'\0' * (-len(st) % 4)
    return x[o:o + 8] + st

def text_on(img, items):
    """items: (centre x, centre y, text, font, size, colour); 4 anti-aliasing levels."""
    out = img.astype(float); h, w = img.shape[:2]; S = 4
    for cx, cy, text, font, size, col in items:
        f = ImageFont.truetype(font, size * S)
        L = Image.new('L', (w * S, h * S)); d = ImageDraw.Draw(L)
        bb = d.textbbox((0, 0), text, font=f)
        d.text((cx * S - (bb[2] - bb[0]) // 2 - bb[0], cy * S - (bb[3] - bb[1]) // 2 - bb[1]), text, font=f, fill=255)
        a = np.round(np.asarray(L.resize((w, h), Image.LANCZOS)).astype(float) / 255 * 4) / 4
        out = out * (1 - a[..., None]) + np.array(col) * a[..., None]
    return out.clip(0, 255).astype(np.uint8)

def season(x):
    """S0139: the black opening card 1997年　秋 -> Autumn 1997."""
    img = chunk(x, 0, 288, 144)
    bg = np.median(img.reshape(-1, 3), 0).astype(np.uint8); img[:] = bg
    img = text_on(img, [(144, 70, 'Autumn 1997', gfx_en.SERIF_BI, 17, (255, 255, 255))])
    return rebuild(x, {0: put_chunk(x, 0, img)}), [img]

def ending_credit(x):
    """S00ED: 制作／著作 コナミ株式会社 under the closing "fin" -> Produced by / KONAMI CO., LTD."""
    img = chunk(x, 2, 96, 29)
    lum = img.astype(int).sum(2); bg = img[lum.argmax() // 96, lum.argmax() % 96].copy()
    ink = img.reshape(-1, 3)[lum.reshape(-1).argmin()].copy()
    img[:] = bg
    img = text_on(img, [(48, 8, 'Produced by', gfx_en.SANS_B, 9, ink), (48, 21, 'KONAMI CO., LTD.', gfx_en.SANS_B, 9, ink)])
    return rebuild(x, {2: put_chunk(x, 2, img)}), [img]

EXTRA = {'S0139.XDT': ('78dedbfe4b868f2e80c37eafd3a5a38e', season),
         'S00ED.XDT': ('9730fe7b275025ae37242094a6ee830a', ending_credit)}

def build(get, log=print):
    out, prev = {}, {}
    box = None
    for n, m in MD5.items():
        d = get(n)
        if d is None: continue
        if hashlib.md5(d).hexdigest() != m:
            log('  %s differs from the version these cards were drawn for: left in Japanese' % n); continue
        if box is None:                    # scenes without their own card reuse the first one's
            x = d; t, ents = xdtimg.chunk_table(x); S = {(88, 32)}
            box = next(r[2] for o, sz, fl in ents for r in [decode_chunk(x[o:o + sz], S)] if r)
        out[n], prev[n] = redraw(d, box)
    for n, (m, fn) in EXTRA.items():
        d = get(n)
        if d is None: continue
        if hashlib.md5(d).hexdigest() != m:
            log('  %s differs from the version these cards were drawn for: left in Japanese' % n); continue
        out[n], ims = fn(d); prev[n] = [(n, im) for im in ims]
    return out, prev

def apply(img, log=print):
    new, _ = build(lambda n: gfx_en.dpk_get(img, 'DATA.DPK', n), log)
    for n, d in new.items(): gfx_en.dpk_put(img, 'DATA.DPK', n, d)
    log('  date and season cards in English: %d scene files' % len(new))
    return len(new)

if __name__ == '__main__':
    if sys.argv[1] == '--preview':
        od, src = sys.argv[2], sys.argv[3]; os.makedirs(od, exist_ok=True)
        get = (lambda n: open(os.path.join(src, n), 'rb').read()) if os.path.isdir(src) else \
              (lambda n: gfx_en.dpk_get(src, 'DATA.DPK', n))
        new, prev = build(get)
        for n in EXTRA:
            for k, (_, im) in enumerate(prev.get(n, [])): Image.fromarray(im).save(os.path.join(od, '%s_%d.png' % (n, k)))
        rows = [im for n in sorted(prev) if n not in EXTRA for _, im in prev[n]]
        sheet = np.vstack([np.pad(r, ((0, 2), (0, 82 - r.shape[1]), (0, 0)), constant_values=255) for r in rows])
        Image.fromarray(sheet).resize((sheet.shape[1] * 3, sheet.shape[0] * 3), Image.NEAREST).save(os.path.join(od, 'datecards.png'))
        print('written to', od, {n: len(p) for n, p in prev.items()})
    else:
        apply(sys.argv[1])
