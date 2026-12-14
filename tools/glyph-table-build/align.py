import os
import numpy as np, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from glyphs2 import *
T3 = {}
for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'vol3_glyph_table.tsv'), encoding='utf-8').read().splitlines()[1:]:
    r = l.split('\t'); T3[int(r[0])] = r[1]
C3 = [T3[j] for j in range(169, 1909)]
V2 = np.array([norm_box(g2(i)) for i in range(169, N)])
R = np.array([[norm_box(render(c, f)) for f in range(4)] for c in C3])  # (n3,4,256)
S = np.einsum('ik,jfk->ijf', V2, R).max(2)   # (n2,n3)
np.save('work/S.npy', S)
n2, n3 = S.shape
G = -0.02
D = np.zeros((n2+1, n3+1)); P = np.zeros((n2+1, n3+1), np.int8)
D[1:,0] = G*np.arange(1,n2+1); D[0,1:] = G*np.arange(1,n3+1); P[1:,0]=1; P[0,1:]=2
M_ = S - 0.55
for i in range(1, n2+1):
    a = D[i-1,:-1] + M_[i-1]
    b = D[i-1,1:] + G
    # need row-wise left gaps sequentially
    row = np.empty(n3+1); row[0] = D[i,0]; pr = np.empty(n3+1, np.int8); pr[0]=1
    for j in range(1, n3+1):
        m, u, l = a[j-1], b[j-1], row[j-1] + G
        if m >= u and m >= l: row[j], pr[j] = m, 0
        elif u >= l: row[j], pr[j] = u, 1
        else: row[j], pr[j] = l, 2
    D[i] = row; P[i] = pr
i, j = n2, n3; pairs = {}
while i > 0 and j > 0:
    if P[i,j] == 0:
        pairs[i-1+169] = (j-1+169, float(S[i-1,j-1])); i -= 1; j -= 1
    elif P[i,j] == 1: i -= 1
    else: j -= 1
json.dump(pairs, open('work/align.json','w'))
sc = [s for _, s in pairs.values()]
print('aligned', len(pairs), 'of', n2, 'mean', np.mean(sc), 'lt0.6', sum(s<0.6 for s in sc))
