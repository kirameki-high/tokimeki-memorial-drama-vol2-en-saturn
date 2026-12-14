import os
import numpy as np, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from glyphs2 import *
pairs = {int(k): v for k, v in json.load(open('work/align.json')).items()}
T3 = {}
for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'vol3_glyph_table.tsv'), encoding='utf-8').read().splitlines()[1:]:
    r = l.split('\t'); T3[int(r[0])] = r[1]
# charset: JIS X 0208 row 1-84
cs = []
for hi in range(0x81, 0xa0):
    for lo in list(range(0x40, 0x7f)) + list(range(0x80, 0xfd)):
        try: c = bytes([hi, lo]).decode('shift_jis')
        except: continue
        cs.append(c)
for hi in range(0xe0, 0xeb):
    for lo in list(range(0x40, 0x7f)) + list(range(0x80, 0xfd)):
        try: c = bytes([hi, lo]).decode('shift_jis')
        except: continue
        cs.append(c)
cs = sorted(set(cs) - set(T3[j] for j in range(169)) | set('ⅠⅡⅢⅣⅤ♪♥☆★'))
R = np.array([[norm_box(render(c, f)) for f in range(3)] for c in cs])
np.save('work/R_cs.npy', R); json.dump(cs, open('work/cs.json','w'))
table = {}
for i in range(1778):
    if i < 169: table[i] = (T3[i], 'kana', 1.0, ''); continue
    v = norm_box(g2(i))
    s = (R @ v).max(1); top = np.argsort(-s)[:5]
    cand = ' '.join('%s%.2f' % (cs[k], s[k]) for k in top)
    if i in pairs and pairs[i][1] >= 0.6:
        c = T3[pairs[i][0]]
        st = 'aligned' if pairs[i][1] >= 0.7 else 'aligned-weak'
        table[i] = (c, st, pairs[i][1], cand)
    else:
        table[i] = (cs[top[0]], 'ocr', float(s[top[0]]), cand)
with open('work/glyph_table_v2_draft.tsv', 'w', encoding='utf-8') as f:
    f.write('glyph\tchar\tstatus\tscore\tocr_candidates\n')
    for i in range(1778):
        c, st, sc, cand = table[i]; f.write('%d\t%s\t%s\t%.3f\t%s\n' % (i, c, st, sc, cand))
import collections; print(collections.Counter(t[1] for t in table.values()))
