"""Merge translations/batches/*.tsv (id<TAB>english) into translations/script.tsv and check them:
plain ASCII (name variables excepted), fixed lines within max_bytes."""
import glob, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); V2 = os.path.dirname(HERE)  # repo root
P = os.path.join(V2, 'translations', 'script.tsv')
lines = open(P, encoding='utf-8').read().splitlines()
head, rows = lines[0], [l.split('\t') for l in lines[1:]]
byid = {r[0]: r for r in rows}
tr = {}
for f in sorted(glob.glob(os.path.join(V2, 'translations', 'batches', '*.tsv'))):
    for n, l in enumerate(open(f, encoding='utf-8').read().splitlines(), 1):
        if not l.strip(): continue
        i, en = l.split('\t', 1)
        if i not in byid: print('%s:%d unknown id %s' % (f, n, i)); continue
        tr[i] = en
bad = 0
for i, en in tr.items():
    r = byid[i]
    plain = re.sub(r'#[^#]*#', '', en)
    if any(ord(c) > 126 or ord(c) < 32 for c in plain): print('non-ASCII', i, en); bad += 1
    if r[4] == 'fixed' and r[5] and len(en.encode()) > int(r[5]): print('too long (%d > %s)' % (len(en), r[5]), i, en); bad += 1
    for v in re.findall(r'#[^#\s]{1,8}#', r[1].replace('#N', '\n')):
        if v not in en: print('missing name variable', v, i, en); bad += 1
    r[2] = en
open(P, 'w', encoding='utf-8').write('\n'.join([head] + ['\t'.join(r) for r in rows]) + '\n')
print('%d / %d lines translated, %d problems' % (len(tr), len(rows), bad))
