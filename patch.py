"""Patch Tokimeki Memorial Drama Series Vol. 2: Irodori no Love Song (Sega Saturn, Japan) into English.

    python patch.py "path/to/your/game folder"
    python patch.py "path/to/Disc 1.cue" "path/to/Disc 2.cue"

Give the folder that holds your .cue/.bin files (or the .cue files themselves). Each disc found is
built into a new folder next to it, named after the disc with " [English]" added: Track 1 gets the
English script (both GAME1.DPK and GAME2.DPK) and voice-clip subtitles from translations/; the other
tracks and the .cue are copied as they are. Name entry takes up to 8 Latin letters per name. Mini-game, title, date-card, name-entry and Insert Disc
graphics are in English; the start menu and the staff roll are not yet.
Your original files are never changed.

Options:
  -o FOLDER    write the English discs to FOLDER instead
  -f           replace English discs that are already there
  --tl DIR     use these translations instead of translations/
"""
import argparse, os, re, shutil, sys, time

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import build_dpk                         # sets TM_GLYPHS to the Vol. 2 glyph table
import build_disc, relocate, dpk, sz, iso, vox, voicemap, cdsector, wrap
sys.path.insert(0, os.path.join(ROOT, 'tools', 'names'))
import apply_names2                      # English name entry: up to 8 letters per name
import minigfx                           # English mini-game graphics in SHOTPAC.DPK
import titlegfx                          # title screen (with the version) and opening credit in IMAGES.DPK
import datecards                         # date/time cards, season card, closing credit in DATA.DPK
import diskchange                        # Insert Disc screens in PAK.DPK
import progtext                          # guitar help and battle text in PROG.DPK (minigames.tsv, fights.tsv)
import sysmsg                            # backup-RAM and save messages in PROG.DPK (translations/system.tsv)

def disc_number(img):
    """Both discs carry GAME1.DPK and GAME2.DPK; the voice archive (PN_VOX1/2.PAC) tells them apart."""
    names = {p for p, _, _ in iso.files(img)}
    for n in ('1', '2'):
        if 'NAUTS/PN_VOX%s.PAC' % n in names and 'NAUTS/GAME1.DPK' in names: return n
    raise ValueError('%s is not Track 1 of Irodori no Love Song' % img)

def voice_entries(old, english):
    """Hand-split pages ('||') that match the clip's own pages one to one keep the original timing and speakers,
    so multi-speaker clips stay in sync with the audio. Anything else is spread over the clip as in Vol. 3."""
    blocks = [b.strip() for b in english.split('||') if b.strip()]
    if len(blocks) == len(old) > 1:
        pages = [vox.paginate(b) for b in blocks]
        if all(len(pg) == 1 for pg in pages):
            return [(o['start'], o['length'], o['speaker'], vox.encode_ascii(pg[0])) for o, pg in zip(old, pages)]
    return vox.english_entries(old, english)

def patch_voice(orig, out, tl, log=print):
    disc = disc_number(orig)
    T = build_dpk.T2()
    voice_en = {}
    for l in open(os.path.join(tl, 'voice.tsv'), encoding='utf-8').read().split('\n')[1:]:
        r = l.split('\t')
        if len(r) > 2 and r[2].strip(): voice_en[r[1]] = r[2].strip()
    clips = set()
    for name in ('NAUTS/GAME1.DPK', 'NAUTS/GAME2.DPK'):
        for fn, data in dpk.read(build_disc.read_file(orig, name))[1]:
            if fn.endswith('.SZ'): clips.update(cl['clip'] for cl in voicemap.clips(sz.parse(data)[0]))
    vbase = {p: l for p, l, _ in iso.files(out)}['NAUTS/PN_VOX%s.PAC' % disc]
    done, missing, bad = 0, 0, []
    with open(out, 'rb') as f:
        secs = {v: iso.sector(f, vbase + v, 1) for v in sorted(clips)}
    for v, sec in secs.items():
        try:
            _, old = vox.parse(sec)
        except ValueError:
            continue
        vt = ' / '.join(vox.decode(e['text'], T) for e in old)
        if not vt.strip() or old[-1]['start'] + old[-1]['length'] <= old[0]['start']:
            continue  # clip shows no subtitle in the original: leave it
        en = voice_en.get(vt)
        if not en: missing += 1; continue
        try:
            cdsector.patch(out, (vbase + v) * 2048, vox.build(sec, voice_entries(old, en))); done += 1
        except Exception as e:
            bad.append((hex(v), str(e)))
    log('  voice clips with English subtitles: %d   no translation: %d%s' % (
        done, missing, '   failed: %d %s' % (len(bad), bad[:5]) if bad else ''))
    return done, missing, bad

def build2(orig, out, tl=None, log=print):
    assert os.path.abspath(orig) != os.path.abspath(out)
    # Vol. 2 carries both GAME1.DPK and GAME2.DPK on each disc (same text, different code): patch both
    font = build_disc.read_file(orig, 'NAUTS/FONT.DPK')
    shutil.copyfile(orig, out)
    for name in ('NAUTS/GAME1.DPK', 'NAUTS/GAME2.DPK'):
        new = build_dpk.patch_dpk(build_disc.read_file(orig, name), font, log=log, tl=tl)
        relocate.relocate(out, name, new)
        log('%s rebuilt (%d bytes) and moved to the end of the data track' % (name, len(new)))
    wrap.load_font(dict(dpk.read(font)[1])['KPRFONT.MDB'])
    patch_voice(orig, out, tl or os.path.join(ROOT, 'translations'), log=log)
    apply_names2.apply(out, log=log)
    log('  save and memory messages: %d' % sysmsg.apply(
        out, os.path.join(tl or os.path.join(ROOT, 'translations'), 'system.tsv'), build_dpk.T2(), log))
    log('  names for Ayako: %d' % progtext.apply_nicknames(out, log))
    log('  guitar help messages: %d' % progtext.apply(
        out, os.path.join(tl or os.path.join(ROOT, 'translations'), 'minigames.tsv'), build_dpk.T2(), log))
    log('  battle text lines: %d' % progtext.apply_fights(
        out, os.path.join(tl or os.path.join(ROOT, 'translations'), 'fights.tsv'), build_dpk.T2(), log))
    log('  speaker tab palettes in the mini-games: %d' % progtext.apply_tab_palette(out, log))
    minigfx.apply(out, log=log)
    titlegfx.apply(out, log=log)
    datecards.apply(out, log=log)
    diskchange.apply(out, log=log)


def cue_files(cue):
    """The files a .cue refers to, in order."""
    out = []
    for line in open(cue, encoding='utf-8', errors='replace'):
        m = re.match(r'\s*FILE\s+"?(.*?)"?\s+(BINARY|MOTOROLA|WAVE|MP3|AIFF)\s*$', line, re.I)
        if m: out.append(os.path.join(os.path.dirname(cue), m.group(1)))
    return out


def find_cues(paths):
    cues = []
    for p in paths:
        if os.path.isdir(p):
            cues += sorted(os.path.join(p, f) for f in os.listdir(p) if f.lower().endswith('.cue'))
        elif p.lower().endswith('.cue'):
            cues.append(p)
        else:
            sys.exit('%s: give a folder or a .cue file' % p)
    return cues


def main():
    ap = argparse.ArgumentParser(description='Patch Irodori no Love Song (Saturn) into English.')
    ap.add_argument('paths', nargs='+', help='folders with your .cue/.bin files, or .cue files')
    ap.add_argument('-o', dest='out', help='write the English discs to this folder')
    ap.add_argument('-f', dest='force', action='store_true', help='replace English discs already there')
    ap.add_argument('--tl', help='translations folder (default: translations/)')
    a = ap.parse_args()

    cues = find_cues(a.paths)
    if not cues: sys.exit('No .cue files found.')
    done = 0
    for cue in cues:
        files = cue_files(cue)
        if not files or not os.path.exists(files[0]):
            print('skipped %s: its Track 1 file is missing' % os.path.basename(cue)); continue
        try:
            disc = disc_number(files[0])
        except Exception:
            print('skipped %s: not Irodori no Love Song' % os.path.basename(cue)); continue
        name = os.path.splitext(os.path.basename(cue))[0]
        dest = a.out or os.path.join(os.path.dirname(os.path.abspath(cue)), name + ' [English]')
        os.makedirs(dest, exist_ok=True)
        track1 = os.path.join(dest, os.path.basename(files[0]))
        if os.path.exists(track1) and not a.force:
            print('skipped Disc %s: %s already exists (use -f to replace it)' % (disc, track1)); continue
        print('Disc %s: %s' % (disc, os.path.basename(cue)))
        t = time.time()
        build2(files[0], track1, a.tl, log=lambda s: print('  ' + s))
        for f in files[1:]:
            shutil.copyfile(f, os.path.join(dest, os.path.basename(f)))
        shutil.copyfile(cue, os.path.join(dest, os.path.basename(cue)))
        print('  -> %s (%.0f s)' % (dest, time.time() - t))
        done += 1
    print('Done: %d disc(s).' % done if done else 'Nothing was patched.')


if __name__ == '__main__':
    main()
