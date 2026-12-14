rows = [l.split('\t') for l in open('work/glyph_table_v2_draft.tsv', encoding='utf-8').read().splitlines()[1:]]
fx = dict(l.split('\t') for l in open('tools/glyph-table-build/manual_fixes.tsv', encoding='utf-8').read().splitlines() if l.strip())
with open('work/glyph_table_v2.tsv', 'w', encoding='utf-8') as f:
    f.write('glyph\tchar\tstatus\tscore\tocr_candidates\n')
    for r in rows:
        if r[0] in fx: r[1], r[2] = fx[r[0]], 'context'
        f.write('\t'.join(r) + '\n')
