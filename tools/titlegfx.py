"""Title screen and opening credit in English (IMAGES.DPK).

  NTITLE.RGB / NTITLE.TIM  the "Press Start" title picture: English subtitle under the logo and the
                           translation's version (from VERSION) in the top-right corner.
  TELOP.RGB                制作・著作 コナミ株式会社 -> Produced by / KONAMI CO., LTD.

usage: titlegfx.py IMAGE.bin             patch a build copy in place
       titlegfx.py --preview DIR IMAGE   write PNG previews only"""
import hashlib, os, sys
import numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gfx_en
from gfx_en import SERIF_BI, SANS_B, text_layer, rgb_read, rgb_write, tim16_read, tim16_write, to555, from555

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SUBTITLE = '~ A Love Song in Many Colors ~'

def version():
    return open(os.path.join(ROOT, 'VERSION')).read().strip()

MD5 = {'NTITLE.RGB': 'b0f7b6cedd5a4f2fabfc9c57026f8807', 'NTITLE.TIM': 'f417a9122c1f6464ca008584aaa1a79e',
       'TELOP.RGB': '372acedff0773da8022f3e02f8a3478f'}

def title(a):
    """a: 240x320 RGB555 (bit 15 set) -> new array and preview."""
    im = Image.fromarray(from555(a & 0x7fff)).convert('RGBA')
    items = [((160, 184), SUBTITLE, SERIF_BI, 13, (200, 60, 150, 255), 'mm')]
    glow = text_layer(im.size, [(xy, t, f, s, (255, 255, 255, 255), an) for xy, t, f, s, _, an in items])
    glow = glow.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(0.7))
    im = Image.alpha_composite(im, glow); im = Image.alpha_composite(im, text_layer(im.size, items))
    tag = [((310, 20), 'English v' + version(), SANS_B, 9, (90, 90, 140, 255), 'rs')]
    halo = text_layer(im.size, [(xy, t, f, s, (255, 255, 255, 220), an) for xy, t, f, s, _, an in tag])
    halo = halo.filter(ImageFilter.MaxFilter(3))
    im = Image.alpha_composite(im, halo); im = Image.alpha_composite(im, text_layer(im.size, tag))
    return to555(np.asarray(im.convert('RGB'))) | 0x8000, im

def ntitle_rgb(orig):
    new, im = title(rgb_read(orig)); return rgb_write(orig, new), im

def ntitle_tim(orig):
    _, a = tim16_read(orig); new, im = title(a); return tim16_write(orig, new), im

JOBS = {'NTITLE.RGB': ntitle_rgb, 'NTITLE.TIM': ntitle_tim, 'TELOP.RGB': gfx_en.telop}

def build(get, log=print):
    out, prev = {}, {}
    for n, fn in JOBS.items():
        d = get(n)
        if d is None: continue
        if hashlib.md5(d).hexdigest() != MD5[n]:
            log('  %s differs from the version these graphics were drawn for: left as is' % n); continue
        new, im = fn(d); assert len(new) == len(d)
        out[n] = new; prev[n] = im
    return out, prev

def apply(img, log=print):
    def get(n):
        try: return gfx_en.dpk_get(img, 'IMAGES.DPK', n)
        except KeyError: return None
    new, _ = build(get, log)
    for n, d in new.items(): gfx_en.dpk_put(img, 'IMAGES.DPK', n, d)
    log('  title and credit graphics in English: %d files (%s), version %s' % (len(new), ', '.join(sorted(new)), version()))
    return len(new)

if __name__ == '__main__':
    if sys.argv[1] == '--preview':
        od, src = sys.argv[2], sys.argv[3]; os.makedirs(od, exist_ok=True)
        _, prev = build(lambda n: gfx_en.dpk_get(src, 'IMAGES.DPK', n))
        for n, im in prev.items(): im.convert('RGB').save(os.path.join(od, n + '.png'))
        print('written to', od)
    else:
        apply(sys.argv[1])
