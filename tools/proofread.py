"""Write a plain-text proofreading copy of the English: every script line in game order, with the
voiced lines showing the voice-clip subtitle that the game actually puts on screen.
usage: python tools/proofread.py OUT.txt"""
import csv, collections, difflib, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def rows(name):
    return list(csv.DictReader(open(os.path.join(ROOT, 'translations', name), encoding='utf-8'),
                               delimiter='\t', quoting=csv.QUOTE_NONE))
S, V = rows('script.tsv'), rows('voice.tsv')
tabs = {}
for l in open(os.path.join(ROOT, 'translations', 'names.tsv'), encoding='utf-8'):
    if l.startswith('#') or not l.strip(): continue
    t, _, en = l.rstrip('\n').split('\t')[:3]
    tabs[int(t) + 1] = en
tabs[1] = 'Naoto'
def who(sp):
    if sp.count(',') > 2: return 'Several'
    return '/'.join(tabs.get(int(n), '?') for n in sp.split(',')) if sp else ''
def clean(t):
    t = t.replace('#公人#', '[Naoto]').replace('#高見#', '[Takami]').replace('#片桐さん#', '[Katagiri-san]')
    return t.replace('||', ' / ').replace('|', ' ')
def key(s):
    f, n = s['first_seen'].split('#'); return (f, int(n))
byjp = collections.defaultdict(list)
for s in S: byjp[s['japanese']].append(s)
voice, extra, covered = {}, [], set()   # script id -> voice row; unplaced clips; ids shown inside a clip
def vfile(v): return next(p for p in v['id'].split(':') if p.endswith('.SZ'))
def plain(t): return re.sub(r'\{[0-9a-f]{4}\}|[\s/|（）()…。、!?]', '', t)
def fits(s, v):                            # one of the line's speakers, in the scene file it first appears in
    return v['speaker'] in s['speaker'].split(',') and s['first_seen'].split('#')[0] == vfile(v)
def paired(v):                             # the clip's own text is close to the script text it was mapped to
    a, b = plain(v['script_japanese']), plain(v['voice_text'])
    return a[:3] == b[:3] or difflib.SequenceMatcher(None, a, b).ratio() > 0.4
for v in V:
    if not paired(v): extra.append(v); continue
    j = v['script_japanese']
    whole = [s for s in byjp.get(j, []) if fits(s, v)]
    if whole and whole[0]['id'] not in voice:
        voice[whole[0]['id']] = v; continue
    parts = j.split(' ')
    hits = [next((s for s in byjp.get(p, []) if fits(s, v)), None) for p in parts]
    if len(parts) > 1 and all(hits) and hits[0]['id'] not in voice:
        voice[hits[0]['id']] = v; covered.update(h['id'] for h in hits[1:])
    else: extra.append(v)
out = ['Tokimeki Memorial Drama Series Vol. 2: Irodori no Love Song - English text for proofreading',
       '',
       'Each line: [number] Speaker: text. Quote the number when you send a correction.',
       'A line marked (voiced) shows the voice-clip subtitle, which is what the game displays for it;',
       'its voice id is at the end in braces. " / " is a page break. [Naoto] [Takami] are the player\'s',
       'names and [Katagiri-san] is what he currently calls Ayako (it changes during the game).',
       'Lines appear once, at the first place the game uses them, grouped by scene file. Voice clips that',
       'could not be tied to one script line are listed at the end.', '']
cur = None
for s in sorted((s for s in S if s['kind'] == 'dialogue' and s['id'] not in covered), key=key):
    f = key(s)[0]
    if f != cur:
        out += ['', '=' * 20 + ' ' + f + ' ' + '=' * 20, '']; cur = f
    v = voice.get(s['id'])
    sp = who(s['speaker'])
    text = clean(v['english'] if v else s['english'])
    out.append('[%s] %s%s%s' % (s['id'], sp + ': ' if sp else '', text,
                                '   (voiced {%s})' % v['id'] if v else ''))
out += ['', '=' * 20 + ' Menus and system text ' + '=' * 20, '']
for s in sorted((s for s in S if s['kind'] == 'fixed'), key=lambda s: int(s['id'])):
    if s['english'].strip(): out.append('[%s] %s' % (s['id'], clean(s['english'])))
if extra:
    out += ['', '=' * 20 + ' Other voice clips ' + '=' * 20, '']
    def vkey(v):
        p = v['id'].split(':')
        return (vfile(v), int(p[-1], 16) if re.fullmatch('[0-9a-f]+', p[-1]) else 0)
    for v in sorted(extra, key=vkey):
        sp = who(v['speaker'])
        out.append('{%s} %s%s' % (v['id'], sp + ': ' if sp else '', clean(v['english'])))
open(sys.argv[1], 'w', encoding='utf-8').write('\n'.join(out) + '\n')
print(len(out), 'lines;', len(voice), 'voiced lines matched,', len(extra), 'other voice clips')
