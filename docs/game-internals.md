> Written for Vol. 3 (Tabidachi no Uta). Vol. 2 runs on the same engine; see `translating.md` for what differs.

# Game internals

What is known about *Tabidachi no Uta* (Sega Saturn) and how the patch changes it. These are the research
notes written during the translation, lightly edited; some mention files or paths from the original working
setup (`output/…`, `/root/tm/…`) that are not in this repository. The tools in `tools/` are the current
state of everything described here.

Contents:
1. Disc layout
2. Font and text encoding
3. Script files and checksums
4. How the game finds lines, text box rules, reinsertion
5. Disc space, file size limits, how a build is made
6. Translation sheets and voiced lines
7. The proofreading minigame
8. Graphics

---

## 1. Disc layout

Product: T-9532G, V1.001, 2 discs, volume label TABIDACHI_NO_UTA. Engine is Konami's "NAUTS"
(all game files live under /NAUTS/). Analysis ran read-only on the Track 1 images on Craig's Mac.

### Filesystem (Disc 1; Disc 2 is the same layout, GAME1.DPK -> GAME2.DPK, PN_*1 -> PN_*2)
| File | Size | What it is |
|---|---|---|
| BOOT.BIN, AIPL.BIN | 214 KB, 37 KB | Boot loader / first-read program |
| NAUTS/KERNEL.SC | 1 KB | Plain-text boot script: file list and program load order (display, open, menu, itp, subs1..) |
| NAUTS/PROG.DPK | 1.2 MB | 21 SH-2 overlay programs (DISPLAY, MENU, ITP, SUBS1-2, ISUBS3-F, OPEN, ROLL, MV) |
| NAUTS/GAME1.DPK | 2.2 MB | **60 `GAMExx.SZ` files: compiled event/script bytecode (prime script candidate)** + CHNGID1.DAT / NAMEID1.DAT |
| NAUTS/FONT.DPK | 147 KB | **KPRFONT.MDB (2,435 glyphs), KPRFONT.RB (2,303 glyphs), RUBI.DAT (furigana)** |
| NAUTS/DATA.DPK | 55 MB | 555 `Sxxxx.XDT` scene files + DATATBL (some entries compressed: packed vs unpacked sizes listed) |
| NAUTS/IMAGES.DPK | 2.5 MB | Character portraits (CHRxx.TIM), cards (CRDxx.TIM), title/logo/ending screens (.RGB/.TIM), credits (ROLLA/B.PAK) |
| NAUTS/PAK.DPK | 1.7 MB | 53 animation/scene packs (incl. disc-change screens DSKCHG*) |
| NAUTS/SHOTPAC.DPK | 11 MB | 76 event CG packs (.MSP) |
| NAUTS/PN_VOX1.PAC | 321 MB | Voice clips (the game is fully voiced) |
| NAUTS/PN_BGM1.PAC, PN_SE1.PAC | 145 MB, 8 MB | Music and sound effects |
| NAUTS/MOVIE/*.AVI | 22 MB | Konami logo and opening movie |

### Archive format: DIRF (`.DPK`) - solved
Big-endian. `"DIRF"` magic, entry count (u32) at 0x0C, 24-byte entries from 0x20:
name[12], offset u32, size u32, checksum u32. Data is 2 KB aligned. An unpacker works on every
DPK; a repacker is straightforward (the checksum algorithm still needs identifying, or may be unchecked).

### Text: no Shift-JIS anywhere
Scanned every executable, script and scene file: no readable Shift-JIS dialogue. Only a handful of
format strings. So the text uses a **custom encoding**, almost certainly 16-bit indices into the
2,435-glyph KPRFONT table. The GAMExx.SZ files are uncompressed bytecode (they compress to 43%
with zlib, like code) and are the most likely home of the dialogue; the XDT scene files are the
second candidate.

### Font: proportional, which is good news
KPRFONT.MDB: header (u32 0x188, u32 glyph count = 2435), then one 4-byte entry per glyph:
width byte + 24-bit data offset. Each glyph takes 3 bytes per pixel of width. **The engine already
supports per-glyph widths**, so English can probably use a proper variable-width font without
writing a VWF routine from scratch. The exact pixel layout is not decoded yet (straight 1bpp/2bpp
readings don't give clean glyphs, so it may be packed or compressed).

### Next steps
1. Decode the glyph bitmaps, dump the font to a sheet, and build the index -> character table.
2. Use the table to find the text inside GAMExx.SZ (and XDT if needed), then write an extractor that
   outputs one spreadsheet/JSON row per line with speaker and control codes.
3. If step 1 stalls, trace the text renderer in an emulator with a debugger (Mednafen / Kronos /
   Yaba Sanshiro) to read the encoding directly.
4. Reinsertion: rewrite the .SZ bytecode (fix jump/pointer offsets), repack GAME1/2.DPK, rebuild the ISO.
5. Replace glyphs with an English proportional font. 2,435 slots is plenty.
6. Graphics with Japanese text: title screen (NTITLE.RGB), cards, disc-change screens, credits.
7. Voices stay Japanese; the English goes in the text box.

---

## 2. Font and text encoding

### Font: FONT.DPK/KPRFONT.MDB
- Header: u32 0x188 (end of a 96-entry proportional-font table), u32 0x983 (its data size).
- Main font starts at file offset **0x980**: **1,909 glyphs, 12x12 pixels, 2 bits per pixel** (4 shades),
  36 bytes per glyph, row-major, MSB first.
- Order: hiragana ぁ..ん (0-82), katakana ァ..ヶ (83-168), then symbols and kanji (169+).
- Kanji are in a custom order (roughly first-appearance), not JIS order.

### Text encoding in GAMExx.SZ
16-bit big-endian codes mixed into the script bytecode.
- `7Fxx` hiragana: glyph = 0xFF - xx
- `7Exx` katakana: glyph = 83 + (0xFF - xx)
- `6Axx`..`70xx` kanji/symbols: glyph = 169 + (0x70FF - code) - (0x70 - high byte)
  (each "row" holds 255 codes, xx = 01..FF)
- Punctuation in a separate range (from context): `30FE` 、 `30FD` 。 `30FA` ー `3FDD` っ, `30F6` probably …
- `2BA3` line break / end of line,
  `80DD` brackets furigana on names (e.g. {80dd}高見{80dd}{80dd}公人{80dd}).

Verified by rendering the opening of GAME05.SZ with the game's own font:
「卒業を目前に控え みんなそれぞれに胸に思うこともあると思う そこでだ 卒業する前に
俺の名前は高見公人 きらめき高校3年生だ 長く辛かった大学受験もなんとか無事に終え
あとは卒業式を待つばかりののんびりとした毎日を送っている」

### Character table
Kana are exact. Kanji were matched automatically against reference Japanese fonts
(output/glyph_table_ocr_draft.tsv): roughly 80% right; the wrong ones are usually look-alikes
(卒薫 for 卒業, 億 for 俺). A review pass using sentence context is the next step.

### Draft dump
output/script_dump_draft.tsv: every text run found in both discs' GAMExx.SZ (75,622 runs, about 18,000 unique;
some are duplicated across discs or are noise). Columns: file, offset, Japanese, low-confidence kanji.

### Update: character table reviewed (Dec 7)
- Bug fix: glyphs start at **0x983**, not 0x980 (each glyph was shifted down a row before).
- Codes `2Axx`-`3Fxx` are the same characters as `6Axx`-`7Fxx` with bit 14 cleared (a per-character
  flag, maybe a typing pause). So 30FE = 、 30FD = 。 30FA = ー 3FDD = っ, and so on.
- output/glyph_table.tsv: all 1,909 glyphs -> characters. 1,434 glyphs are used by the script;
  1,405 of them were checked by hand against sentence context (98.8% of all character uses).
  Status column: kana / reviewed / auto / unused.
- output/script_dump.tsv: 65,298 text runs from both discs (disc, file, offset, byte length, Japanese).
  `{n}` = line break (2BA3). The two discs share many of the same files, so a lot of lines appear twice.
- Known gaps: some lines are split where a non-text code sits in the middle (likely player-name or place
  variables, or the furigana marker 80DD); about 30 rare glyphs are still guesses; the proofreading
  mini-game deliberately uses wrong kanji, so odd characters there are intended.
- Tools: tools/ocr4.py (visual candidates), lm_fix.py (context re-ranking with SudachiPy),
  sheet.py / ctx.py / fix.py (review helpers), dump2.py (extractor), manual_fixes.tsv.

---

## 3. Script files and checksums

### Result
English text boots and displays in game (Yabause, patched copy of Disc 1).
Screenshot: output/poc_english_line.png (sequence: output/poc_sequence.png).
The original disc images were never modified; all patching was done on /root/tm/disc/t1.bin (copy).

Test line (GAME05.SZ, opening monologue), originally
「（俺の名前は#高見##公人#。きらめき高校3年生だ…）」 → `(My name is #..##..#. A Kirameki High senior)`

What the screenshot shows:
- Single-byte half-width ASCII (byte = 0x100 - ord(c)) renders cleanly, fixed width (half a kanji cell). About 26 characters fit per line, 2 lines visible per box.
- Player-name placeholders (#..##..#) still work inside English text; the game inserted the entered name.
- The box wraps automatically by character count, so words break mid-word ("Kirame / ki"). Reinsertion must insert its own breaks at word boundaries, or we patch the wrap routine. Need to find a forced line-break code (none confirmed yet).
- The speaker name box (top-left tab) is drawn from bytecode, not from the string; it showed the player's family name. Translating names in that box is a separate job.
- Lowercase, period, parentheses all present in the font.

### Corrections to earlier notes
- 2BA3 is the "…" glyph, not a line break. textcodec.py and both dump TSVs are updated ({n} → …).

### GAMExx.SZ layout (what's known)
- u16 at 0: H. String table base B = H + 4; strings start about H + 5.
- Bytes 2–3: unknown (not a checksum the game checks; the patched file loaded without touching them).
- Code region (bytecode) then null-terminated strings.
- No absolute u16/u32 pointers into the string table were found, so strings are likely consumed sequentially or by index. Our test kept the length identical (53 bytes, padded), so this is still unproven. Next test: change a string's length and see if later lines still display correctly.
- Opcode 0x80 with u16 operands around 0x0937: meaning unknown.

### DPK checksum (important)
Each DIRF entry's third u32 is CRC-32/BZIP2 of the file (poly 0x04C11DB7, init 0xFFFFFFFF, not reflected, xorout 0xFFFFFFFF). The game verifies it: a changed file without an updated CRC hangs at a black screen on load. Any reinsertion tool must rewrite it.

### Disc patching
tools/cdsector.py rewrites MODE1/2352 sectors and recomputes EDC/ECC (verified against untouched sectors). Final distribution should still be an xdelta patch against the original bin.

### Emulator workflow (container)
- Yabause 0.9.15 (qt), HLE BIOS, Xvfb :9 with GLX, data-track-only cue (one.cue). The two-track cue fails to load in Yabause.
- tools/press.sh: focus the window, press keys, screenshot. tools/run_to_scene.sh: boot to the opening scene (the name-entry cursor step is timing-fragile).
- For real testing, a better emulator (Mednafen/Kronos with a real BIOS) on Craig's machine would be faster and more accurate.

### Next steps
1. Length-changing test to learn whether strings are indexed or sequential.
2. Find a forced line-break code (or patch wrap), and the max chars per box.
3. Decode speaker opcodes so the name tab can be translated.
4. Optional: a proportional/narrower English font to fit more text per box.

---

## 4. How the game finds lines, text box rules, reinsertion

### Correction to note 06
Lines are **not** read in order. Each text command in the bytecode stores the line's position.
My first length-changing test looked fine only because I happened to view pages that still lined up.

### Line addressing (solved)
- GAMExx.SZ = [u16 H code length][u16 S string-table length][code][strings, NUL-terminated][u32 trailer].
  The trailer is a number that rises from file to file (left unchanged).
- Text commands in the bytecode: `c0 6a|6b|6e  e3 <u16 arg>  <u16 W>`.
  - The arg looks like the speaker: 0x01 = the player (no voice); 6a/6b are followed by `e4 <u32>`, which is probably a voice clip id.
  - W = (offset in string table + 1) // 2, i.e. the position in 2-byte steps. The game reads from table_start - 1 + 2W and skips a leading NUL.
  - Across all 120 files, every 6a/6b/6e operand lands exactly on a line start (63,580 references, 0 misses).
- Other commands also take a line position (these lines stay pinned in place for now):
  - `c0 00 W`: letters / notes
  - `c0 51 W`: file names
  - `c0 71 W W W`: choice menus
  - About 22,700 strings aren't reached by text commands. Most are voice ids (v180127…) and file names; choices and letters are the ones that matter.

### Text box (measured in emulator)
- 3 lines per page; extra lines flow to a new page automatically.
- `|` (byte 0x83) forces a line break.
- Single-byte ASCII uses a proportional font. Per-character widths are in the KPRFONT.MDB header (4-byte entries from 0x08: width, 3-byte offset).
- The auto-wrap breaks mid-word and misbehaves with long ASCII runs, so the tool always inserts its own `|` breaks.
  - Width limits used: first line of a page 170 px, other lines 185 px.
  - Each name placeholder is budgeted at 52 px (4 full-width characters).
- Player names in English: `{SURNAME}` → `#高見#` codes, `{NAME}` → `#公人#` codes; the game substitutes the entered name.

### Reinsertion tool (tools/reinsert.py)
- `rebuild(sz_bytes, {line_index: english})` → new SZ.
  - Lines reached only by text commands are moved: their old slot is freed, and the English is packed first-fit into freed space (odd offsets so 2W is exact) or appended.
  - Every W reference is rewritten.
  - Pinned lines are written in place if the English fits.
  - A no-change rebuild is byte-identical to the original.
- `dpkpatch.replace(img, dpk_lba, name, data)` writes a file into its archive slot on a disc copy and updates the size and the CRC-32/BZIP2. EDC/ECC are fixed via cdsector.py.
- `wrap.py` does pixel-width word wrapping.

### Verified in emulator (output/poc_reinsert_sequence.png)
- 8 English lines in GAME05 display correctly, including multi-page lines and the player's name.
- The untouched Japanese lines around them still display correctly.

### Open items
1. **Teacher's very first line** ("えー、卒業を目前に控え…") is not taken from the script: it still shows in Japanese, and its text differs slightly ("…。"). It's probably pre-rendered (image or movie) and needs a graphics edit.
2. **Speaker name tabs** (先生, girls' names) are drawn from the speaker id: probably graphics (NAMEID1.DAT in GAME1.DPK). They need decoding and redrawing in English.
3. **Archive space:** each SZ sits in a fixed slot with about 1.5 KB of slack, and GAME1.DPK is followed directly by other files on disc.
   - Full English will need GAME1.DPK rebuilt and moved to the end of the data track, with the ISO directory updated.
   - We also need to test the game's maximum SZ size in RAM, and whether the u16 table-size field caps a file at 64 KB of strings.
4. **Choices, letters and file names** use the other commands above. Decode those so they can move too, rather than having to fit in place.

### Speaker name tabs (done for Disc 1)
- Text commands `c0 6a|6b|6e e3 <S> <W>`: S = speaker id. The tab drawn is tile S-1.
  - S = 1 is the player, whose tab shows the entered name.
- NAMEID1.DAT / CHNGID1.DAT (in GAME1.DPK): a 32-byte grey palette, then 34 tiles of 40x15 px at 4bpp.
  - CHNGID is an alternate set; tiles 1, 13, 18, 20 and 24 differ (Announcer, Sotoi, Clerk, Doctor, Starter).
- Craig chose **given names** (Dec 7). The list is in tools/nametabs.tsv; tools/nametabs.py redraws the tiles.
- Verified in game: "Teacher" and "Shiori" tabs (output/poc_name_tabs_ingame.png).
- Disc 2 (GAME2.DPK) presumably has its own NAMEID2/CHNGID2; not yet checked.
- The teacher's first line still shows Japanese even with an English tab, so its text isn't a picture. It comes from somewhere other than GAME05's text commands (still to find).

---

## 5. Disc space, file size limits, how a build is made

### Moving the script archive (works)
- The game finds its files through the disc's ISO9660 directory, not a hard-coded table.
- Test: GAME1.DPK was copied to new sectors appended after the end of the data track, the directory record and the volume size were updated, and the old sectors were zeroed. The game booted and played the scene normally.
- tools/relocate.py: `relocate(img, 'NAUTS/GAME1.DPK', new_dpk_bytes)`.
  - Appends proper MODE1 sectors (header, EDC/ECC) and updates the directory record and the PVD volume size.
  - Optionally blanks the old copy.
  - Track 2 (audio) is a separate file in the cue, so growing track 1 is fine for emulators and ODEs.
- tools/dpk.py: `read()` / `write()` for DIRF archives.
  - Rebuilding GAME1.DPK from its parts is byte-identical to the original.
  - `write()` recomputes every CRC.

### How big a script file can be
| GAMExx.SZ size | String table | Result |
|---|---|---|
| 89 KB | 61.6 KB | works |
| 93 KB | 65.4 KB | works |
| 94 KB | 66.4 KB (table-size field wraps past 16 bits) | works |
| 102 KB | 74.4 KB | works |
| 105.5 KB | 78.0 KB | hangs on a black screen when the scene loads |
| 107 KB, 112 KB | | hang |

- **Working limit: keep every GAMExx.SZ at or under 101,900 bytes** (the largest size proven).
  - The real ceiling is somewhere between 101.9 and 105.5 KB, probably a RAM buffer.
- Line positions are 16-bit counts of 2-byte steps, so they can address 128 KB. They are not the limit.
- The header's 16-bit table-size field overflows above 64 KB. The test still ran, but the field probably locates the 4-byte trailer (a number that rises per file, maybe a "line already read" base).
  - Plan: when the table passes 64 KB, the builder will also place a copy of the trailer where the wrapped size points. Not yet implemented.

### Headroom per file (English bytes allowed ÷ Japanese text bytes, under the 101,900-byte cap)
- Tightest: GAME0A ≈ 1.34×, then GAME12, GAME11, GAME0F, GAME03, GAME07 and GAME02 (about 1.35–1.5×).
- Sample translations so far run 1.3–1.8× the Japanese byte count, including wrap breaks.
- So about 6–8 of the largest files may need help:
  - Reuse identical English lines inside a file (one copy, many pointers).
  - Empty out debug-only strings (警告:… "warning" messages).
  - Keep translations concise in those scenes.
- The builder should report each file's size against the cap on every build.

### Discs 1 and 2
Both discs carry the same 60 script files with near-identical text, but only 10 files are byte-identical; the code differs. Translate once per unique Japanese line and apply it to both discs by matching the text.

### Build steps (current)
1. For each GAMExx.SZ: `reinsert.rebuild(sz, {line_index: english})`. This moves lines, rewrites pointers and wraps text.
2. Redraw NAMEIDn.DAT / CHNGIDn.DAT with `nametabs.py`.
3. `dpk.write()` the new GAME1.DPK / GAME2.DPK.
4. Copy the original bin, then `relocate()` the new DPK to the end of track 1.
5. Make an xdelta patch against the original bin for distribution.

### Still open
- A translation sheet → build script that ties these steps together, and reports file sizes.
- The trailer copy for tables over 64 KB.
- Choices, letters and menus (other commands): they need decoding to move freely.
- The teacher's first line comes from another source (not yet found).
- Other graphics (title screen, menus) are not yet surveyed.

---

## 6. Translation sheets and voiced lines

### New translation sheet (supersedes script_unique.tsv / script_dump.tsv)
- `output/translation_sheet.tsv`: one row per unique Japanese line. Built straight from the string tables, so the line boundaries are exact; the old scan-based dump sometimes cut lines short.
  - 15,977 unique lines: 14,645 dialogue and 1,332 fixed (menus, choices, letters).
  - Columns: id, japanese, **english** (fill this in), speaker (English tab name), kind, max_bytes (fixed lines only: the English must fit in this many bytes, i.e. letters), occurrences, first_seen.
  - Voice ids and other code labels are excluded.
- `output/script_lines.tsv`: every occurrence (disc, file, line index, kind, speaker, bytes, japanese). The build uses it to apply one translation everywhere a line appears, on both discs.
- Name variables: write `#高見#` / `#公人#` (or `{SURNAME}` / `{NAME}`), and other variables like `#館林さん#` exactly as in the Japanese. The game substitutes them.
- Regenerate with `tools/sheet2.py`. It refuses to overwrite a sheet that already has English.

### One-step build (tools/build.py)
```
python3 build.py --disc 1 --orig <original track 1 .bin> --out <new .bin> [--sheet translation_sheet.tsv] [--xdelta out.xdelta]
```
1. Reads the original image; it is never written to.
2. Rebuilds each GAMExx.SZ with the English (moves lines, rewrites pointers, wraps, reuses repeated lines).
3. Redraws the name tabs.
4. Writes a new GAME1.DPK, copies the image, and relocates the DPK to the end of track 1.
5. Optionally writes an xdelta3 patch.
- It prints a size report per file and flags files over the 101,900-byte cap, plus fixed lines whose English is too long.
- Tested: the xdelta patch applies to the original and reproduces the built image exactly. The title menu shows "New Game" and the scene's player lines are English (output/build_test_*.png).
- Disc 2 needs its track 1 .bin in the container (only Disc 1 is here now).

### Discovery: voiced lines carry their own subtitle text
The teacher's and Shiori's lines stayed Japanese even though their script lines were replaced. Reason:
- Voiced lines use `c0 6a|6b e3 <speaker> <W> e4 f0 <voice offset>`.
  - The 24-bit value after f0 is a sector offset into NAUTS/PN_VOX1.PAC; e.g. 0x017e4e → LBA 103218 + 0x17e4e.
- Each voice clip starts with an "SX9"" header block that contains **the subtitle text in a different, compact encoding**, and the game shows that text, not the script's copy:
  - `81 xx` = kana, `9x xx` = kanji (e.g. 卒 = 92 8a, 業 = 91 41), `d0 02` = 、 , `d0 03` = 。 , `d5 5d` = …
  - Pages are separate blocks (length, speaker 0x1b, text).
- So about a third of dialogue references (6a/6b: about 5,400 voice clips per disc) must be translated **inside PN_VOX1.PAC / PN_VOX2.PAC**. Only the header sectors change; the audio does not.
- Player lines (6e) and menus come from the script files and already work.

### Next
1. Decode the voice-clip header format: block layout, the full character mapping (derive it automatically by aligning with the script's copy of each line), and how to write ASCII.
2. Add voice-header rewriting to build.py; PN_VOX1.PAC is patched in place on the copy.
3. Then the remaining open items from notes 07–08 (teacher-line mystery is now explained).

### Voiced lines: solved (Dec 8)
- The clip header subtitle format is decoded (tools/vox.py):
  - Entries of [u32 next][u32 start][u32 length][u32 speaker][text NUL, padded to 4], one entry per page.
  - Codes: 80 xx = ASCII, 81 xx = hiragana (xx-1), 82 xx = katakana, 90–9f xx = kanji ((hi-0x90)*255 + xx + 168). The 0x40 bit on the high byte is a flag.
  - Decoding sample clips reproduces the Japanese exactly.
- **English works:** 80 xx renders in the same proportional font. Verified in the emulator: the teacher's and Shiori's voiced lines show English, timed with the voice (output/build_voiced_test.png).
- build.py now finds the voice clip for every voiced line with English:
  - It rewraps the English into 3-line pages, spreads them over the clip's original time span, and rewrites the clip header on the copy.
  - Only header sectors change; the audio is untouched.
- Limits:
  - Subtitles must fit in the 2 KB clip header (about 1.9 KB of text at 2 bytes per letter, so roughly 900 letters per clip).
  - Name variables (#高見# etc.) in voiced lines are reported and not written yet. They're rare in voiced lines.

### Voice tooling fixes after the pilot scene (Dec 8, from note 10)
1. **Voice text in the sheet.**
   - translation_sheet.tsv has new columns `voice_text` (the clip's decoded subtitle, pages joined by " / ", several clips joined by " + ") and `voice_note`.
   - The note marks lines whose clip also speaks the next line(s), and follow-on lines "spoken inside the clip of: …".
   - Disc 1 clips only, until the Disc 2 image is staged.
2. **New output/voice_sheet.tsv**: one row per unique clip subtitle (4,743).
   - Columns: id, voice_text, english, speaker, clips, script_text, first_seen.
   - **Voiced lines should be translated here**, from what actually shows and is spoken.
   - The build matches each clip by its own decoded text, so one script line driving two clips gets separate English (GAME05 line 11).
3. **Follow-on lines** (`e4 00 01 00 01`) are attached to the preceding clip (tools/voicemap.py, which matches the pilot's list exactly).
   - Fallback when a clip has no voice-sheet English: the head line's English plus its follow-on lines' English, in order.
4. **Page breaks** (vox.paginate, used for both voice subtitles and script lines):
   - Up to 3 lines a page, breaking at sentence ends.
   - A sentence longer than a page is split at the most balanced clause break (comma, semicolon, "...", "--").
   - `||` forces a page break; `|` inside a page is kept as the author's line break.
   - Script lines get the same pages by padding short pages with empty lines (verified to render cleanly).
   - Verified in the emulator on the pilot build: output/pilot_pages_fixed.png.
- About 30 clip pointers don't land on an "SX9" header (mostly in other scenes). They're reported and skipped; to investigate.

---

## 7. The proofreading minigame

### Findings
- The article text is **not text**. It is a pre-rendered 16-bit RGB555 bitmap
  (288x144 per paragraph, beige manuscript grid with mincho glyphs), stored compressed.
  Searched the whole data track for article phrases in SZ codes, voice-clip codes,
  Shift-JIS and raw/offset glyph indices: only the GAME06 *comment* lines match.
- Storage: `NAUTS/DATA.DPK`, scene files `S0639.XDT` … `S0671.XDT`
  (about 11 articles x 3 paragraphs = 33 files). GAME06 loads them with
  `c0 21 e4 0000 NNNN`, where NNNN is the file number written as BCD/hex digits
  (`0639` -> S0639.XDT). Paragraph buttons (前の段落 / 次の段落) switch between the three.
- XDT layout (shared by every background scene in the game, 539 files):
  - Header + hit records. Each typo record: `[u32 0][u16 x][u16 y][u16 w][u16 h]...[u16 hit_id][u16 flag]`,
    e.g. S0639 hit 0x0465 -> flag 0x44DB, rect x=250 y=16 w=30 h=14.
    The hit ids (0x1DC, 0x1DD, 0x46C ...) are the same ones GAME06's bytecode switches on
    (`f0 01dc ...`) to pick the comment line and set the "found" flag (`c0 4d e3 44db`).
  - Chunk table at header offset (u32 at 0x00): (offset, size) pairs.
  - Chunk type 0x8001: polygon outlines, plain u16 coordinates (hit polygons; 0x472 = whole page).
  - Chunk type 0x8031 / 0x8030: compressed RGB555 images. The big one is the paragraph;
    the small ones are the "corrected" patches drawn when a typo is clicked.
- Ground truth: a save state taken on the article screen has the decoded paragraph in
  VDP1 VRAM at 0x6BC00 (288x144, big-endian RGB555). Saved as
  output/proofread_S0639_decoded_from_vram.png. Colours in the stream are stored as
  15-bit RGB with red in the high bits (0x7FDA in stream = 0xEBDF on VDP1).
- Test harness: a disc copy with GAME05.SZ replaced by GAME06.SZ starts the
  proofreading scene right after name entry (~15 presses).

### What replacing them needs
1. Decoder + encoder for the 0x8030/0x8031 image codec (not cracked yet; byte-oriented,
   colours as 2-byte literals or 1-byte refs, `c0 e0` repeating for flat areas).
2. Render English articles onto the manuscript grid (one letter per cell, or a
   proportional layout) and the "corrected" patches.
3. Move the hit rectangles/polygons to where the English typos land (plain data, easy).
4. Rebuild DATA.DPK (55 MB) and relocate it like GAME1.DPK.

### Decoder hunt (status)
- Work RAM from the save state: HighWram at state offset 0x2126DF (16-bit byte-swapped).
  The loaded S0639.XDT sits at 0x060F1800; decoded paragraph goes straight to VDP1 VRAM.
- tools/sh2dis.py is a small SH-2 disassembler for reading the engine in RAM.
- Found the engine's other image decoders around 0x0604B2D4 (4bpp nibble RLE),
  0x0604B688 (16bpp RLE: op byte = top 2 bits opcode, low 6 bits count-1, 2-byte colours),
  0x0604DD58 (4bpp). Colour converter (file RGB -> VDP BGR|0x8000) at 0x0604CEC0.
  The 0x8031 paragraph codec itself (it also has 1-byte colour references) is not located yet;
  it is likely a sibling of these.
- Save state for re-testing: re/proofread_article_state.yss (Yabause, load with F1 after copying to
  /usr/bin/T-9532G_001.yss on the test disc that runs GAME06 first).

### UPDATE: codec cracked (decoder + encoder working, tested in game)
Found with Yabause's SH-2 debugger (memory-write breakpoint on the article's VDP1 VRAM).
Game routines: driver 0x0604DBF8, shape decoder 0x0604D8F0, colour reader 0x0604D7D4,
count reader 0x0604D870, 64-slot LRU colour cache 0x0604D724/758/774.

Format (tools/xdtimg.py):
- Stream = [count: initial skip] then items until width*height pixels are covered.
- Item = colour token, then either a run or a "shape".
  - Colour token: byte >= 0x80 -> cache slot (b&0x7f)>>1, bit0 = mode flag; else 2-byte literal
    RGB555 (red high), inserted into the LRU cache. File bit0 (VDP blue LSB) is the mode flag,
    so blue's lowest bit is never stored.
  - Mode flag set: run = count, then count of pixels to skip.
  - Otherwise shape: first span, then per-row steps (start moves 0/±1/±2, span length changes),
    op 0x80 repeats the last step, op 0x0x/0x1x ends and gives the horizontal advance.
- count: <0x80 one byte; 0x80|hi,lo; 0xC0|b2,b1,b0.
- 0x8031 chunk = [8031 0002][u32 8][u32 len(stream padded)+4][stream][0x30-byte region trailer];
  0x8030 chunk = [8030 0002][u32 8][stream].
- Paragraph = 288x144. Correction patches (red ink) use the w x h of the header record with the
  same id (records at 0x18, 24 bytes: ptr, id, flag, kind, x, y, w, h, 0) and are drawn at x,y.
- DATATBL (first file of DATA.DPK) holds each file's size twice: entry id = 0x639 for S0639 etc.
  (file names are hex). Must be updated when a file changes size.

Verification: decoder output equals the VRAM capture 100%; all 33 files / 210 pictures decode to
exact chunk ends and re-encode losslessly (encoder output 1.87 MB vs 1.88 MB original).
In-game test: S0639 with an English title re-encoded, DATA.DPK rebuilt and moved to the end of the
disc -> output/proofread_english_test.png.

Tools:
- tools/xdtimg.py: decode(), encode(), replace_image().
- tools/articles.py export DATA_DIR OUT_DIR -> output/articles/S06xx_main.png, S06xx_pNNNN.png
- tools/articles.py rebuild DATA_DIR PNG_DIR OUT_DIR -> re-encodes edited PNGs into new XDTs.
Still to do for real English pages: draw the English articles (with typos) on the grid, red-ink
patches, move hit polygons (0x8001 chunks) / rects, add DATA.DPK rebuild to build.py.

### English articles (drawn and tested)

- `tools/draw_articles.py DATA_DIR articles_en/articles_en.py OUT_XDT_DIR PNG_DIR` draws every page as
  proportional English (Liberation Serif 11 px, one line per grid row, over the grid lines), using a blank
  grid row from S0641 to clear the Japanese. All 36 pages fit at 11 px (most use 6-9 of 10 rows).
- Correction patches: the typo is replaced by the fix in red with a red underline. A longer fix is squeezed
  to fit, and the typo gets a slot at least 0.8 times the fix's width. A deletion ("and Hanako", the stray
  "m") is struck through in red. The ink blots are drawn blots, and the A10 gap is a blank slot.
- The game moves a patch only if its width is even (odd widths draw sheared), so widths are rounded up.
- Hit areas: the 0x8001 polygon per typo is set to the word's rect, taking the whole 14 px grid row
  (min 16 px wide). The 0x472 polygon (the page outside the text) is retraced around the English text block.
- Polygon chunk layout: id at +20, 0006 at +22, bbox at +24, u32 count at +32, points from +36.
- `tools/articles_dpk.py` puts the XDTs into DATA.DPK, fixes DATATBL sizes and relocates it.
  `current/build_all.py` and `current/build_disc2.py` now run it when `output/articles_en_xdt/` holds XDTs.
  Disc 2's DATA.DPK is byte-identical to disc 1's.
- Tested in game (S0639): the English page shows, clicking "tournemant", "50 kg" and "they s" registers
  each typo, and the red corrections draw in place. The spoken comments are still the Japanese lines.
- Previews: `output/articles_en_png/contact_solved.png` (every page with all fixes), `*_main.png`, `typos.tsv`.

---

## 8. Graphics

Every file keeps its size and goes back in place with dpkpatch.replace.
- IMAGES.DPK/TELOP.RGB: "制作・著作 コナミ株式会社" -> "Produced by / KONAMI CO., LTD." (old text inpainted). Seen in game.
- IMAGES.DPK/NTITLE.RGB: "~ Song of Departure ~" under the Japanese logo. Seen in game (both discs).
- IMAGES.DPK/CRD00-21.TIM: cast cards in English (role / voice actress), 16bpp grey on transparent. Ending only; not yet seen in game.
- SHOTPAC.DPK/NAME.MSP: name-entry tab buttons (4bpp CLUT TIMs na_bg016/018/019/020/026, 028-031/037) relabelled
  Kanji / ABC / Kana / Sym / Spc with a 5-px pixel font. Seen in game.
- SHOTPAC.DPK/DIC4.TXT: the かな page (!!平) holds full-width A-Z, a-z, 0-9, －, ．. Seen in game.
- MARATHON.MSP and BGTST.MSP: marathon HUD (ma_hi004-009 stats -> Weight/Power/Pace/Guts/Stamina/Health,
  ma_hi039 Energy/Spirit, ma_hi042 vertical 'Race in N days'). Seen in game (output/gfx_en/marathon_ingame.png).
- Not done: the date card overlay (source not found: not SJIS text anywhere, not in SHOTPAC MSP/TTP name lists;
  likely an XDT scene image) (2月13日(土) 自室), disc-change screens (DSKCHG*.PAK) and
  staff roll (ROLLA/B.PAK). The .PAK files use a compression not yet decoded.

### Player names

Craig chose to ship 3-letter names. Long names were blocked: the code that draws the player's name could not be found
statically (no cmp #'#', no literal refs to the name struct; the getter is reached through a kernel dispatcher), and
Yabause's read breakpoints do not fire. Storage is 8 bytes per name (7 usable), so a full fix tops out near 7 letters.

## Player names (tools/names)

Both overlays load at 0x06036bc0: `SUBS1.BIN` (name entry) and `DISPLAY.BIN` (dialogue). The name screen's
state pointer is at 0x06055254: +0x5c/+0x60 the surname and given-name boxes, +0x6c the slot index (0-2
surname, 3-5 given, hard-coded in about 20 places), +0x70 the player's speaker plate (40x15, 4 bpp, stride
20), +0x74/+0x78 the two name blocks, +0x7c the saved-name struct (surname SJIS at +16, given at +24).
The patch keeps each Latin name in its own buffer, mirrors its first 3 letters into the game's 3 slots, draws
the boxes itself, and on confirm writes the Vol. 3 block format (count, magic 0xA54E4D21, up to 8 letters)
into the name blocks; `DISPLAY.BIN`'s substitution routine at 0x06039b48 (the same code as Vol. 3's
0x0603b2c8) reads it back. The code is linked at 0x06055700, just past the original `SUBS1.BIN`.
Given name first (v0.5.2): the game's slots 0-2 box (G+0x5c, on the left, typed first) holds the given name and
the second box the surname. Only the screen is swapped; the stored names and name blocks keep the game's order,
so saves from earlier builds keep their names. `my_draw` creates the first box from the stored given name and the
second from the stored surname; `my_commit` passes the boxes to the game's commit the other way round, swaps its
-2/-1 "name empty" results back, and first re-mirrors each Latin name into its box (a box can be blank under its
Latin name, and the commit's empty check reads the box). Start on the name screen is the game's confirm: an empty
box gets a random Japanese name from the tables at 0x06042741 (surnames) and 0x06042eb5 (given names).
SH-2 pitfall: a PC-relative load (`mov.l label`, `mova`) in a branch delay slot loads the wrong address.

## Mini-game graphics (tools/minigfx.py)

All in `SHOTPAC.DPK`, two container kinds:

- `MINI_TIM.xxx`, `KULT_B`, `RPG_BG`, `BAN_TIM`: u32 count, u32 offsets, then big-endian PS-style TIMs
  (flags 8 = 4 bpp + CLUT, 9 = 8 bpp, 2 = 16 bpp direct).
- `.TTP` (version 4 header): u32 entry count at 0x14, data size at 0x1c (data starts at file size - data size),
  40-byte entries from 0x20: name[16] at +4, w/h at +24, mode at +36 (0x28 bits = 16 bpp, else 4 bpp) and end
  (in 8-byte units) at +38. The data is one stream in entry order; a 4 bpp entry carries its own 32-byte CLUT
  first when its slot has room, otherwise it shows the previous one. The first sprite of a group
  (part_ak0, syou0102) holds a stray CLUT in its slot and is shown with its group's palette.
  TOTYO/TEST/T_TEST.TTP use a version 2 header (shooter assets, nothing to translate).

| Pack | Mini-game | Pictures redrawn |
|---|---|---|
| GUITAR.TTP | Guitar | git_7c "Lボタンはなせ!!" -> RELEASE L!! |
| GTCOMPO.TTP | Guitar (composing) | part_* Aメロ前半/後半, Bメロ, サビ -> Verse 1st/2nd half, Pre-chorus, Chorus; syou* 第n〜m小節 -> Bars n-m |
| MINI_TIM.001 / .006 | Knitting (two duels) | 引き分け DRAW, おわり END, 完成 DONE, 勝ち WIN, 負け LOSE (all blink variants), the あみ目 sign -> KNIT in the 16 bpp backdrops |
| MINI_TIM.002 | Dance lesson | 練習/初級/中級/上級 -> Drill/Easy/Med/Hard, 失敗 meter -> MISS |
| MINI_TIM.100 | Cultman show | 九伊豆戦隊カルトマン logo (two 144x144 halves) -> QUIZ SQUADRON CULTMAN, 四天王 -> FOUR GENERALS, the two title bars |
| MINI_TIM.101 / .106 | Cultman fight | スタート! -> START! |
| MANZAI.TTP | Comedy | 16 bpp backdrops (two 144x144 halves each): stage sign 漫才 -> COMEDY, chalkboard 漫才練習 -> Comedy Practice |
| MINI_TIM.003 / .007 / .103 | RPG battle | commands, items, the three shout lines, おしまい -> THE END, 国語辞典 cover, window names (Punks, Shiori, Boss). .007 and .103 reuse .003's pictures at other slots, so they are matched by pixels |

Nothing to do: PHOTO, TITLE/TXTSHOT/BG*/CH0/STA/FON/TOTYO (Star Crusher and Conquer are already in English),
MINI_TIM.000/.004/.102/.104, KULT_B, RPG_BG, BAN_TIM. GTHELP nameid (mode 0x48) is a 40x15 speaker-plate frame, the same size as the
name tabs, with stray pixels inside and no text; the game shows the player's own tab instead.

Big words are drawn with a heavy face and recoloured from the original: each outline ring takes the colour the
original uses at that depth from its edge, the letter core takes the original's core colour, both by relative
height, so gradients and outlines carry over in the original palette. Each file is checked against its Disc 1
MD5 before it is touched.

## Title, date cards and name tabs (tools/titlegfx.py, tools/datecards.py, minigfx.name_tabs)

- `IMAGES.DPK/NTITLE.RGB` and `NTITLE.TIM` (320x240, 16 bpp) are the Press Start picture; `TELOP.RGB` (288x216) the
  opening 制作・著作 credit. Both redrawn in place. The version tag comes from the `VERSION` file.
- Date cards live in the scene files (`DATA.DPK/Sxxxx.XDT`), as 0x8030 chunks: the empty 88x32 card, date lines
  (72 or 74x12) and time/place lines (28-60x12). Each picture has a record `x, y, w, h, chunk index` (u16 x4, u32)
  in the header that places it on the card; widening a place line only needs that record changed. Eleven scene files
  carry cards (S0010, S0012, S00BE, S00CD, S00E6-E9, S00FF, S010A, S0163). S0139 is the black "1997年 秋" card
  (one 288x144 picture), S00ED the closing "fin" with its credit (96x29). Files are written back at their original
  size: the chunk table is rebuilt and the slack zero-filled.
- `SHOTPAC.DPK/NENTCH2S.PAC`: the name-entry sprites, stored back to back as a 32-byte little-endian RGB555 CLUT plus
  4 bpp pixels (sizes from the 20-byte records at the start: x/8?, y, w/4, h, mode). The four page tabs, dim and lit,
  are 48x24 at 0x820. The confirm buttons OK! and NG! (40x30, dim then lit) follow at 0x1b20; NG! is redrawn
  as NO! from the N of NG! and the O of OK!.
- Found by matching VDP1 VRAM from a Yabause save state against the disc files. In a Yabause state the VDP1 VRAM
  starts 0x34 bytes after the 12-byte `VDP1` section header (big-endian; the command table starts with 0x0009).
- `PAK.DPK` pictures: see the next section.

## Insert Disc screens (tools/pak16.py, tools/diskchange.py)

- A PAK is u32 count, u32 offsets, 8-byte script records, then the pictures. The full-screen 16 bpp ones
  (`DSKCHG*.PAK`, `TKOPEN.PAK` (start-menu backdrop), `END.PAK`) start with `80 00 3b d6 00 9e 01 3f` and 64 zero
  bytes, then one record per row (320x240):
  - u16 L = (2 + ops + terminator, rounded up to 4) / 4 - 2; each record starts on a 4-byte boundary.
  - op byte: top 2 bits kind, low 6 bits n - 1. `01` n literal pixels (2 bytes each), `11` one pixel repeated n
    times, `10` n transparent pixels, `00` end of row. Padding after the terminator is ignored.
  - Pixels are 15-bit RGB with red high; VDP1 gets BGR | 0x8000.
- Checked against the game: `TKOPEN.PAK` decodes to exactly the start-menu backdrop in VDP1 VRAM (save state on the
  menu, VRAM 0x46400), and a copy with re-encoded rows shows correctly in the emulator.
- Six disc-change pictures: `DSKCHG1/2` (lilac "DISC交換" bar), `DSKCHG1P/2P` (+ "press the confirm button"),
  `DSKCHG1S/2S` (+ the Multi Player screen note). `diskchange.py` masks the lettering inside the box, fills it from
  the surroundings and draws English; only changed rows are re-encoded, and each file comes out smaller.
- Still not decoded: `ROLL.PAK` (staff roll, IMAGES.DPK). 17 pictures, 16-colour palette, header like
  `80 00 c7 c3 17 00 00 c7` (200 wide), then `XTRA` and `PDAT` chunks. PDAT holds one record per row, each starting
  on a 4-byte boundary with a length byte L (record = 4 * (L + 2) bytes) and `10`-kind skip ops like the 16 bpp
  format, but the literal/run ops differ and haven't been worked out. The roll only runs after the ending, so there
  is no save state to compare against yet. `ROLL.BIN` turns the 4 bpp rows into 16 bpp through the palette
  (its loop at 0x546).

## Text in the mini-game programs, and the test menu

- Scenes start a mini-game with `c0 4f <W>` (W = position of the program's name in the string table, such as "isubs5") and
  wait for it with `c0 50 e1 ff ff`. The ISUBS programs load at 0x0606d370.
- ISUBS5.BIN (Boss fight) and ISUBSA.BIN (punk fight) keep their battle text in one pool each (0xa8bc and 0x88f0), reached
  through pointers. They draw it with the dialogue engine (0x0603a6b8 in DISPLAY.BIN), which turns a byte below 0x80 into
  the code 80 xx, so English can be stored as one byte a letter. "#" starts a control code (#family#).
- Damage messages are printed with "%s%d%s": name, number, text.
- ISUBS3, 6, 7 and 9 show speaker tabs through their own text palette, which only has levels 0, 5, 10 and 15 (plus 1-3 for
  text). The 16-shade English tabs lost most of their pixels there ("stray dots" in the guitar help), so
  `progtext.apply_tab_palette` fills in the other shades, and the tab fonts don't use levels 1-3 (`nametabs.level`).
- **Test menu:** GAME2A.SZ is a developer menu with every mini-game (Cultman, Knit, Dance, RPG, Swim, Snap, Knit Minori, RPG
  thug). To test one quickly, write GAME2A.SZ over GAME01.SZ in GAME1.DPK of a throwaway image (zero-padded to GAME01's
  size), boot it, start a new game and enter a name. Never release such an image.

## Ayako's name (#片桐さん#)

- About 275 script lines hold `#片桐さん#`. DISPLAY.BIN (loaded at 0x06036bc0) replaces it with one of four names from a
  pointer table at 0x0604ce90, depending on what the player chose to call Ayako: 片桐さん, 片桐, 彩ちゃん or 彩子.
  `progtext.apply_nicknames` makes them Katagiri-san, Katagiri, Aya-chan and Ayako.
- The same table holds ね/な and 俺/おれ/僕/ぼく. No line uses those, so the English names take their space.
- `wrap.AYAKO_PX` (79 pixels) keeps room for the widest name.

## Checksums and the Pillow version

- Pictures with drawn English text can differ by a few pixels between Pillow versions, so a build made elsewhere can have
  other MD5s than the release while the script and voice data are the same. v0.5.5 was built with Pillow 13.0.0.
