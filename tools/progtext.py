"""Text inside the mini-game programs (NAUTS/PROG.DPK): the guitar help in ISUBS3.BIN.

These messages aren't in the scene scripts: the program keeps its own strings, in the voice-subtitle encoding
(2 bytes a character; see vox.py), in fixed 100-byte slots. They are rewritten in place, so the English must fit
in the slot: translations/minigames.tsv gives max_chars for each one. English is written as 80 xx (ASCII from the
proportional font); '|' is a line break. Same tool as Vol. 3, other addresses.

ISUBS5.BIN (Boss fight) and ISUBSA.BIN (punk fight) hold their battle text the same way, but packed without spare
room and with the player's name in it. That text is still in Japanese (docs/KNOWN_ISSUES.md).

    python tools/progtext.py TRACK1.bin            # list the strings with their Japanese, from a disc
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gfx_en

DPK = 'PROG.DPK'


def glyph(h, l, T):
    hh = h & ~0x60 if h >= 0x90 else h & ~0x40
    if hh == 0x80 and 0x20 <= l < 0x7f: return chr(l)
    if hh == 0x81 and l: return T.get(l - 1, '?')
    if hh == 0x82 and l: return T.get(83 + l - 1, '?')
    if 0x90 <= hh <= 0x9f: return T.get((hh - 0x90) * 255 + l + 168, '?')
    return None


def decode(d, i, T):
    """(text, end) of the string at byte i, or (None, end) if it isn't one."""
    s, j = '', i
    while j + 1 < len(d):
        h, l = d[j], d[j + 1]
        if h == 0 and l == 0: return s, j
        if h == 0x25 and l == 0x73: s += '%s'; j += 2; continue
        c = glyph(h, l, T)
        if c is None: return None, j
        s += c; j += 2
    return None, j


def slot(d, i, T):
    """Japanese text at i and the bytes free for text (the string plus the NUL padding after it, less one NUL)."""
    s, j = decode(d, i, T)
    k = j + 2
    while k < len(d) and d[k] == 0: k += 1
    return s, k - i - 2


def encode(en):
    if not all(0x20 <= ord(c) < 0x7f for c in en): raise ValueError('not plain ASCII: %r' % en)
    return b''.join(bytes([0x80, ord(c)]) for c in en)


def rows(path):
    out = []
    for l in open(path, encoding='utf-8'):
        if l.startswith('#') or not l.strip(): continue
        f = l.rstrip('\n').split('\t')
        out.append(dict(file=f[0], offset=int(f[1], 16), japanese=f[3], english=f[4] if len(f) > 4 else ''))
    return out


def apply(img, tsv, T, log=print):
    """Write the English of tsv into the PROG.DPK programs of a disc image. Returns the number of strings."""
    by_file, n = {}, 0
    for r in rows(tsv):
        if r['english'].strip(): by_file.setdefault(r['file'], []).append(r)
    for name, rs in sorted(by_file.items()):
        d = bytearray(gfx_en.dpk_get(img, DPK, name))
        for r in rs:
            jp, room = slot(d, r['offset'], T)
            if jp != r['japanese']:
                log('  minigame text %s@%x: Japanese differs on this disc, left as is' % (name, r['offset'])); continue
            b = encode(r['english'])
            if len(b) > room:
                log('  minigame text %s@%x: too long (%d > %d chars), left in Japanese' % (name, r['offset'], len(b) // 2, room // 2)); continue
            d[r['offset']:r['offset'] + room + 2] = b + b'\0' * (room + 2 - len(b))
            n += 1
        gfx_en.dpk_put(img, DPK, name, bytes(d))
    return n


if __name__ == '__main__':
    import build_dpk
    T = build_dpk.T2()
    for name in ('ISUBS3.BIN', 'ISUBS5.BIN', 'ISUBSA.BIN'):
        d = gfx_en.dpk_get(sys.argv[1], DPK, name); i = 0
        while i < len(d) - 3:
            s, j = decode(d, i, T)
            if s and len(s) >= 3 and sum(c >= '\u3000' for c in s) >= 3 and s.count('?') < 2:
                print('%s\t%x\t%d\t%s' % (name, i, slot(d, i, T)[1] // 2, s)); i = j + 2
            else: i += 2
