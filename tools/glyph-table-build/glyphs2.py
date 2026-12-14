import numpy as np, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
M = open('work/KPRFONT.MDB','rb').read()
BASE, N = 0x9D7, 1778
def g2(i):
    b = M[BASE+36*i:BASE+36*i+36]; a = np.zeros((12,12))
    for p in range(144):
        a[p//12, p%12] = (b[p//4] >> (6-2*(p%4))) & 3
    return a/3
FONTS = [('/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc', 0), ('/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc', 0),
         ('/usr/share/fonts/opentype/ipafont-mincho/ipam.ttf', 0), ('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', 0)]
def ttc_jp(path):
    # find JP face index
    for k in range(10):
        try:
            f = ImageFont.truetype(path, 12, index=k)
            if 'JP' in f.getname()[0]: return k
        except Exception: break
    return 0
FONTS = [(p, ttc_jp(p) if p.endswith('ttc') else 0) for p, _ in FONTS]
_F = {}
def render(ch, fi, S=48):
    key = (ch, fi)
    if key in _F: return _F[key]
    p, k = FONTS[fi]
    f = ImageFont.truetype(p, S, index=k)
    im = Image.new('L', (S, S), 0); d = ImageDraw.Draw(im)
    bb = d.textbbox((0,0), ch, font=f)
    d.text(((S-(bb[2]-bb[0]))/2-bb[0], (S-(bb[3]-bb[1]))/2-bb[1]), ch, font=f, fill=255)
    a = np.asarray(im.resize((12,12), Image.LANCZOS), float)/255
    _F[key] = a; return a
def norm_box(a):
    """crop to ink bbox and rescale to 12x12 so position/size differences matter less"""
    ys, xs = np.where(a > 0.3)
    if len(ys) == 0: return np.zeros(256)
    c = a[ys.min():ys.max()+1, xs.min():xs.max()+1]
    im = Image.fromarray((c*255).astype('uint8')).resize((16,16), Image.BILINEAR).filter(ImageFilter.GaussianBlur(0.8))
    v = np.asarray(im, float).ravel(); v -= v.mean(); n = np.linalg.norm(v)
    return v/n if n else v
