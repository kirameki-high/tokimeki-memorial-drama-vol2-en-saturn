"""Text inside the mini-game programs (NAUTS/PROG.DPK): the guitar help in ISUBS3.BIN.

These messages aren't in the scene scripts: the program keeps its own strings, in the voice-subtitle encoding
(2 bytes a character; see vox.py), in fixed 100-byte slots. They are rewritten in place, so the English must fit
in the slot: translations/minigames.tsv gives max_chars for each one. English is written as 80 xx (ASCII from the
proportional font); '|' is a line break. Same tool as Vol. 3, other addresses.

The battle text in ISUBS5.BIN (Boss fight) and ISUBSA.BIN (punk fight) has no spare room, so translations/fights.tsv
goes in another way (apply_fights): one byte a letter (the text engine turns a byte below 0x80 into 80 xx itself), packed
anew into the space of the Japanese strings, with the pointers to each string updated. The player's name in it (#family#)
becomes "You". A string takes one line of the box (LINE_PX), except the damage messages, which are name + number + text.

    python tools/progtext.py TRACK1.bin            # list the strings with their Japanese, from a disc
"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gfx_en

DPK = 'PROG.DPK'
BASE = 0x0606d370                      # load address of the ISUBS programs
LINE_PX = 204                          # widest Japanese line of the battle text: 17 characters of 12 px
PERCENT = b'\x90\x10'                # the font's percent sign, as in the Japanese lines (12 px)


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
        out.append(dict(file=f[0], offset=int(f[1], 16), japanese=f[-2], english=f[-1]))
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


def raw(d, i, T):
    """(text, end) of a battle string at byte i, up to its NUL; None in place of the text if it isn't one."""
    s, j = '', i
    while d[j]:
        c = glyph(d[j], d[j + 1], T) if d[j] >= 0x80 else None
        if c is None: return None, j
        s += c; j += 2
    return s, j


def pack(d, rs, T):
    """The program d with the battle strings rs in English. All or nothing: raises ValueError if anything is off."""
    import wrap
    free, todo = [], []
    for r in sorted(rs, key=lambda r: r['offset']):
        i = r['offset']; jp, end = raw(d, i, T)
        if jp != r['japanese']: raise ValueError('%x: Japanese differs' % i)
        en = r['english']
        if not en or not all(0x20 <= ord(c) < 0x7f and c not in '#|' for c in en): raise ValueError('%x: bad English %r' % (i, en))
        w = wrap.px(en.replace('%', '')) + 12 * en.count('%')
        if w > LINE_PX: raise ValueError('%x: too wide (%d px): %s' % (i, w, en))
        end = (end + 4) & ~3                    # the string, its NUL and the padding to 4 bytes
        if any(d[raw(d, i, T)[1]:end]): raise ValueError('%x: padding in use' % i)
        if free and free[-1][1] == i: free[-1][1] = end
        else: free.append([i, end])
        word = struct.pack('>I', BASE + i)
        refs = [k for k in range(0, len(d) - 3, 4) if d[k:k + 4] == word]
        if refs: todo.append((en.encode().replace(b'%', PERCENT) + b'\0', refs))         # a few strings are never used
    out = bytearray(d); at = {}
    for a, b in free: out[a:b] = bytes(b - a)
    for b in sorted({b for b, _ in todo}, key=lambda b: (-len(b), b)):
        for f in sorted(free, key=lambda f: f[1] - f[0]):       # tightest gap first
            if f[1] - f[0] >= len(b): break
        else: raise ValueError('no room for %r' % b)
        at[b] = f[0]; out[f[0]:f[0] + len(b)] = b; f[0] += len(b)
    for b, refs in todo:
        for k in refs: out[k:k + 4] = struct.pack('>I', BASE + at[b])
    return bytes(out), len(todo)


# Mini-games show the player's and the characters' speaker tabs through a palette that only has the four shades of the
# game's own font (levels 0, 5, 10, 15; 1-3 are for text). The English tabs are smooth, 16 shades, so most of a letter was
# missing there and the rest looked like stray dots. Fill in the shades between.
TAB_PALETTE = bytes.fromhex('0000a108c631e7390000a10800000000 00000000c6310000000000000000e739')
TAB_PROGRAMS = ('ISUBS3.BIN', 'ISUBS6.BIN', 'ISUBS7.BIN', 'ISUBS9.BIN')


def tab_palette():
    p = list(struct.unpack('>16H', TAB_PALETTE))
    for n in range(4, 16):
        if not p[n]: p[n] = 0x8000 | round(n * 25 / 15) * 0x421
    return struct.pack('>16H', *p)


def apply_tab_palette(img, log=print):
    done = 0
    for name in TAB_PROGRAMS:
        d = gfx_en.dpk_get(img, DPK, name)
        if d.count(TAB_PALETTE) != 1: log('  speaker tab palette not found in %s, left as is' % name); continue
        gfx_en.dpk_put(img, DPK, name, d.replace(TAB_PALETTE, tab_palette())); done += 1
    return done


def apply_fights(img, tsv, T, log=print):
    """Write the English battle text of tsv into the PROG.DPK programs of a disc image. Returns the number of strings."""
    by_file, n = {}, 0
    for r in rows(tsv): by_file.setdefault(r['file'], []).append(r)
    for name, rs in sorted(by_file.items()):
        try: d, k = pack(gfx_en.dpk_get(img, DPK, name), rs, T)
        except ValueError as e:
            log('  battle text %s left in Japanese: %s' % (name, e)); continue
        gfx_en.dpk_put(img, DPK, name, d); n += k
    return n


# What the player calls Ayako. About 275 script lines hold #片桐さん#, and the dialogue program (DISPLAY.BIN) puts one of
# four names there: 片桐さん until the player chooses, then 片桐, 彩ちゃん or 彩子. Same idea in the table for な/ね and
# 俺/僕/おれ/ぼく, which no line uses: their space makes room for the longer English names.
DISPLAY_BASE = 0x06036bc0
NICK_TABLE = 0x0604ce90                 # pointers: 4 names, then ね, な, 俺, おれ, 僕, ぼく
NICK_OLD = (0x06039ab7, 0x06039ab2, 0x06039aa9, 0x06039aa4, 0x06039ac3, 0x06039ac0, 0x06039ad3, 0x06039ace, 0x06039acb, 0x06039ac6)
NICKNAMES = ('Katagiri-san', 'Katagiri', 'Aya-chan', 'Ayako')
NICK_FREE = ((0x06039aa4, 0x06039ac3), (0x06039ac6, 0x06039ad3))     # ね and 俺 are search keys too, so they stay


def apply_nicknames(img, log=print):
    d = bytearray(gfx_en.dpk_get(img, DPK, 'DISPLAY.BIN')); t = NICK_TABLE - DISPLAY_BASE
    if struct.unpack('>10I', d[t:t + 40]) != NICK_OLD:
        log('  names for Ayako not found in DISPLAY.BIN, left in Japanese'); return 0
    free = [list(f) for f in NICK_FREE]
    for a, b in free: d[a - DISPLAY_BASE:b - DISPLAY_BASE] = bytes(b - a)
    at = {}
    for n in sorted(NICKNAMES, key=len, reverse=True):
        f = min((f for f in free if f[1] - f[0] > len(n)), key=lambda f: f[1] - f[0])
        at[n] = f[0]; o = f[0] - DISPLAY_BASE; d[o:o + len(n)] = n.encode(); f[0] += len(n) + 1
    ne, ore = NICK_OLD[4], NICK_OLD[6]
    d[t:t + 40] = struct.pack('>10I', *[at[n] for n in NICKNAMES], ne, ne, ore, ore, ore, ore)
    gfx_en.dpk_put(img, DPK, 'DISPLAY.BIN', bytes(d))
    return len(NICKNAMES)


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
