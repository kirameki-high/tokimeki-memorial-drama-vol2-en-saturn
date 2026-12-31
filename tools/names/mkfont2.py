"""Rebuild tab2.fnt, the font for the player's speaker tab (same look as tools/nametabs.py:
Liberation Sans Bold 10, centred like the other tabs). field.fnt (name-entry boxes) is the Vol. 3 file:
X11 misc-fixed 6x13 with a drop shadow, see tools/names/mkfont.py in the Vol. 3 repo.
Format: u8 height, 3 pad, then 95 x (u16 offset, u8 advance, u8 0) for ASCII 0x20-0x7E, then per
glyph height x advance bytes, one per pixel, level 0-15 but not 1-3 (see nametabs.level).   usage: python tools/names/mkfont2.py"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from nametabs import level
TTF = os.path.join(HERE, '..', 'fonts', 'LiberationSans-Bold.ttf')
H, PLATE_H, SIZE = 13, 15, 10           # glyph rows drawn from plate row 1

def build():
    f = ImageFont.truetype(TTF, SIZE)
    bb = f.getbbox('Ag'); y = (PLATE_H - (bb[3] - bb[1])) / 2 - bb[1]
    top = round(y) - 1                    # text origin in font rows (plate row 1 = font row 0)
    hdr = bytearray([H, 0, 0, 0]); tab = bytearray(); data = bytearray(); base = 4 + 95 * 4
    for c in range(0x20, 0x7f):
        adv = max(1, round(f.getlength(chr(c))))
        im = Image.new('L', (adv + 4, H), 0)
        ImageDraw.Draw(im).text((0, top), chr(c), fill=255, font=f)
        px = im.load(); off = base + len(data)
        tab += bytes([off >> 8, off & 255, adv, 0])
        for yy in range(H): data += bytes(level(px[x, yy]) for x in range(adv))
    return bytes(hdr + tab + data)

if __name__ == '__main__':
    open(os.path.join(HERE, 'tab2.fnt'), 'wb').write(build())
