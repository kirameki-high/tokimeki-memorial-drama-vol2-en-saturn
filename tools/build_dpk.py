"""Vol. 2: patch the script archive with the English sheet, without a disc image.

    python tools/build_dpk.py GAME1.DPK FONT.DPK OUT.DPK

Writes OUT.DPK (GAMEn.SZ rebuilt by tools/reinsert.py, name tabs redrawn) and prints a size report.
The disc-level build (relocating the archive, voice clips) is done by patch.py."""
import os, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
os.environ.setdefault('TM_GLYPHS', os.path.join(HERE, 'glyph_table.tsv'))
sys.path.insert(0, HERE)
import dpk, sz, reinsert, wrap, nametabs, build_disc

def T2():
    T = {}
    for l in open(os.environ['TM_GLYPHS'], encoding='utf-8').read().splitlines()[1:]:
        g, ch = l.split('\t')[:2]; T[int(g)] = ch
    return T

def patch_dpk(game_dpk, font_dpk, log=print, tl=None):
    T = T2()
    wrap.load_font(dict(dpk.read(font_dpk)[1])['KPRFONT.MDB'])
    english = {r['japanese']: r['english'] for r in build_disc.rows(os.path.join(tl or os.path.join(ROOT, 'translations'), 'script.tsv')) if r.get('english', '').strip()}
    tabs = {}
    for l in open(os.path.join(tl or os.path.join(ROOT, 'translations'), 'names.tsv'), encoding='utf-8'):
        if l.startswith('#') or not l.strip(): continue
        r = l.rstrip('\n').split('\t'); tabs[int(r[0])] = r[2]
    header, files = dpk.read(game_dpk)
    where = {f: {i: english[jp] for i, jp in L.items() if jp in english} for f, L in build_disc.script_lines(files, T).items()}
    out, total = [], 0
    for name, data in files:
        if name.endswith('.SZ') and where.get(name):
            data2, rep = reinsert.rebuild(data, where[name]); total += len(where[name])
            flag = ''
            if rep.get('over_cap'): flag += '  OVER SIZE CAP by %d' % rep['over_cap']
            if rep['too_long_pinned']: flag += '  %d fixed lines too long: %s' % (len(rep['too_long_pinned']), rep['too_long_pinned'][:3])
            log('  %-10s %4d lines  %6d -> %6d bytes%s' % (name, len(where[name]), rep['size'][0], rep['size'][1], flag))
            data = data2
        if name.startswith('NAMEID'):
            data = nametabs.build_bytes(data, tabs)
        out.append((name, data))
    log('%d script lines in English' % total)
    return dpk.write(header, out)

if __name__ == '__main__':
    g, f, o = sys.argv[1:4]
    open(o, 'wb').write(patch_dpk(open(g, 'rb').read(), open(f, 'rb').read()))
