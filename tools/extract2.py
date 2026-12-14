"""Vol. 2 (Irodori no Love Song): dump the script from GAME1.DPK into translation sheets.

    python tools/extract2.py path/to/GAME1.DPK [-o work2]

Reuses the Vol. 3 tools (tools/dpk.py, sz.py, textcodec.py, reinsert.py) with the Vol. 2 glyph table
(tools/glyph_table.tsv). GAME1 and GAME2 carry identical string tables, so one archive is enough for text.
Voice-clip subtitles are not read yet (they need PN_VOX from the disc)."""
import sys, os, re, collections, argparse
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import dpk, sz, reinsert
from textcodec import decode_at
ap = argparse.ArgumentParser(); ap.add_argument('dpk'); ap.add_argument('-o', default='work2')
A = ap.parse_args(); os.makedirs(A.o, exist_ok=True)
T = {}
for l in open(os.path.join(HERE, 'glyph_table.tsv'), encoding='utf-8').read().splitlines()[1:]:
    r = l.split('\t'); T[int(r[0])] = r[1]
def dec(x):
    o, j = '', 0
    while j < len(x):
        r = decode_at(x, j)
        if r is None or (r[0] == 'g' and r[1] not in T): o += '{%02x}' % x[j]; j += 1; continue
        o += T[r[1]] if r[0] == 'g' else r[1]; j += r[2]
    return o
lines = []
for f, d in dpk.read(open(A.dpk, 'rb').read())[1]:
    if not f.endswith('.SZ'): continue
    code, strings, trailer = sz.parse(d)
    offs = reinsert.offsets(strings)
    spk = collections.defaultdict(set)
    for m in re.finditer(rb'\xc0[\x6a\x6b\x6e]\xe3(..)(..)', code, re.S):
        spk[int.from_bytes(m.group(2), 'big')].add(int.from_bytes(m.group(1), 'big'))
    # same pinning rule as tools/reinsert.py: lines also used by choices/letters/file names stay in place
    other = set(int.from_bytes(m.group(1), 'big') for m in re.finditer(rb'\xc0[\x00\x51](..)', code, re.S))
    for m in re.finditer(rb'\xc0\x71((?:..){2,6})', code, re.S):
        g = m.group(1); other.update(int.from_bytes(g[k:k + 2], 'big') for k in range(0, len(g), 2))
    for i, x in enumerate(strings):
        if not x: continue
        text = dec(x)
        if not re.search(r'[぀-ヿ一-鿿　-〿＀-￯…]', text): continue
        w = (offs[i] + 1) // 2
        kind = 'dialogue' if w in spk and w not in other else 'fixed'
        who = ','.join(str(s) for s in sorted(spk.get(w, ())))
        lines.append((f, i, kind, who, len(x), text))
with open(os.path.join(A.o, 'script_lines.tsv'), 'w', encoding='utf-8') as o:
    o.write('file\tindex\tkind\tspeaker_no\tbytes\tjapanese\n')
    for r in lines: o.write('\t'.join(map(str, r)) + '\n')
uniq = collections.OrderedDict()
for f, i, kind, who, nb, jp in lines:
    u = uniq.setdefault(jp, {'n': 0, 'kind': set(), 'who': set(), 'min': nb, 'first': '%s#%d' % (f, i)})
    u['n'] += 1; u['kind'].add(kind)
    if kind == 'fixed': u['min'] = min(u['min'], nb) if 'fixed' in u['kind'] - {kind} or u.get('fx') else nb; u['fx'] = 1
    if who: u['who'].update(who.split(','))
with open(os.path.join(A.o, 'script.tsv'), 'w', encoding='utf-8') as o:
    o.write('id\tjapanese\tenglish\tspeaker\tkind\tmax_bytes\toccurrences\tfirst_seen\n')
    for k, (jp, u) in enumerate(uniq.items(), 1):
        kind = 'fixed' if 'fixed' in u['kind'] else 'dialogue'
        o.write('%d\t%s\t\t%s\t%s\t%s\t%d\t%s\n' % (k, jp, ','.join(sorted(u['who'], key=int)), kind, u['min'] if kind == 'fixed' else '', u['n'], u['first']))
print(len(lines), 'lines,', len(uniq), 'unique')
