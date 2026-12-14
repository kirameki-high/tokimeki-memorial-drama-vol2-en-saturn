"""Vol. 2 longer player names (up to 8 Latin letters): patch the SUBS1 (name entry) and DISPLAY
(dialogue) overlays inside NAUTS/PROG.DPK of a build image. Same name-block format as Vol. 3
(Vol. 3 repo, tools/names): SUBS1 writes it, DISPLAY reads it. SUBS1 grows, so PROG.DPK is rebuilt and
moved to the end of the data track (relocate.py).

The SH-2 code is subs1_names2.s and disp_names2.s; build.sh reassembles the .bin files
(binutils-sh4-linux-gnu). usage: apply_names2.py IMAGE.bin"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
import dpk, relocate, build_disc, cdsector

BASE = 0x06036bc0          # load address of both overlays
SUBS1_LEN = 0x1eb24        # original SUBS1.BIN (ends at 0x060556e4)
CODE = 0x06055700          # where subs1_names2.bin is linked
# literal-pool words in SUBS1 -> (original value, our symbol)
REDIRECT = {
    0x06041e70: (0x0603fe98, 'my_insert'), # typing a character (the grid redraw shares it: passed through)
    0x0603fe58: (0x060394ac, 'my_draw'),   # draw a name box, when it is created
    0x0603ff4c: (0x060394ac, 'my_draw'),   # draw a name box, after typing
    0x0603ff9c: (0x060394ac, 'my_draw'),   # redraw a name box
    0x06041ce8: (0x0603ff54, 'my_clr'),    # a returning player starts a new name: both boxes blanked
    0x06041e98: (0x0603f4d8, 'my_bs'),     # the B button's sound call: delete a letter
    0x060444d8: (0x0603fcf8, 'my_commit'), # confirm: store the names
}
DISP_AT, DISP_SLOT = 0x06039b48, 0xb0

def rd(name): return open(os.path.join(HERE, name), 'rb').read()

def symbols():
    out = {}
    for l in open(os.path.join(HERE, 'subs1_names2.sym')):
        a, _, n = l.split(); out[n] = int(a, 16)
    return out

def patch_subs1(d, kpr_widths):
    d = bytearray(d)
    assert len(d) == SUBS1_LEN, 'unexpected SUBS1.BIN'
    sym = symbols()
    for a, (orig, name) in REDIRECT.items():
        o = a - BASE
        assert struct.unpack('>I', d[o:o + 4])[0] == orig, hex(a)
        d[o:o + 4] = struct.pack('>I', sym[name])
    d += b'\0' * (CODE - BASE - len(d))
    code = bytearray(rd('subs1_names2.bin')); k = sym['kprw'] - CODE
    assert code[k:k + 95] == bytes(95)
    code[k:k + 95] = kpr_widths
    return bytes(d + code)

def patch_display(d):
    d = bytearray(d); p = rd('disp_names2.bin'); o = DISP_AT - BASE
    assert len(p) <= DISP_SLOT and d[o:o + 4] == b'\x2f\xe6\x4f\x22'
    d[o:o + len(p)] = p
    return bytes(d)

# The symbols tab (記号) of the name-entry dictionary shows 7 of its 13 rows, and the Latin letters
# were in rows 10-13, out of sight. Put them at the top; the rest of the page keeps its symbols.
# Same size (13 rows of 16), so DIC4.TXT and SHOTPAC.DPK keep their lengths.
LATIN_ROWS = ['ＡＢＣＤＥＦＧＨＩＪＫＬＭ−．’',
              'ＮＯＰＱＲＳＴＵＶＷＸＹＺ！？＆',
              'ａｂｃｄｅｆｇｈｉｊｋｌｍ　　　',
              'ｎｏｐｑｒｓｔｕｖｗｘｙｚ　　　',
              '０１２３４５６７８９　　　　　　']

def patch_dic4(d):
    t = d.decode('cp932')
    i = t.index('!!記\n') + 4; j = t.index('\n0208$', i)
    rows = t[i:j].split('\n')
    assert len(rows) == 13 and all(len(r) == 16 for r in rows), 'unexpected DIC4.TXT'
    new = '\n'.join(LATIN_ROWS + rows[:8])
    out = (t[:i] + new + t[j:]).encode('cp932')
    assert len(out) == len(d)
    return out

def apply_dic4(img):
    f = open(img, 'rb')
    rec, lba, size = relocate.find_record(f, 'NAUTS/SHOTPAC.DPK'); f.close()
    header, files = dpk.read(build_disc.read_file(img, 'NAUTS/SHOTPAC.DPK'))
    new = dpk.write(header, [(n, patch_dic4(d) if n == 'DIC4.TXT' else d) for n, d in files])
    assert len(new) == size
    cdsector.patch(img, lba * 2048, new)

def apply(img, log=print):
    apply_dic4(img)
    _, fonts = dpk.read(build_disc.read_file(img, 'NAUTS/FONT.DPK'))
    mdb = dict(fonts)['KPRFONT.MDB']
    kpr_widths = bytes(mdb[8 + 4 * i] for i in range(95))    # ASCII 0x20-0x7E, as wrap.load_font
    header, files = dpk.read(build_disc.read_file(img, 'NAUTS/PROG.DPK'))
    out = []
    for name, data in files:
        if name == 'SUBS1.BIN': data = patch_subs1(data, kpr_widths)
        elif name == 'DISPLAY.BIN': data = patch_display(data)
        out.append((name, data))
    relocate.relocate(img, 'NAUTS/PROG.DPK', dpk.write(header, out))
    log('longer player names: SUBS1.BIN and DISPLAY.BIN patched, PROG.DPK moved to the end of the data track')

if __name__ == '__main__':
    apply(sys.argv[1])
