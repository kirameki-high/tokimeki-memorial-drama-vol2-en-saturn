# Docs

- `translating.md`: how to edit the translation and rebuild the discs. **Translators: start here.**
- `KNOWN_ISSUES.md`: what is still wrong or untranslated.
- `game-internals.md`: the engine notes from Vol. 3. Vol. 2 uses the same engine; the differences are listed in `translating.md`.

Tools (`../tools/`, pure Python plus numpy and Pillow):

| Tool | What it does |
|---|---|
| `build_dpk.py <GAME1.DPK> <FONT.DPK> <OUT.DPK>` | Rebuilds a script archive with the English sheet, without a disc image, and prints a size report |
| `extract2.py <GAME1.DPK> [-o work]` | Dumps every script line into an empty `script.tsv` |
| `merge.py` | Merges `translations/batches/*.tsv` into `translations/script.tsv` and checks line lengths and codes |
| `build_disc.py`, `make_xdelta.py` | Vol. 3 disc builder (`patch.py` reuses its helpers) and the xdelta release helper |
| `iso.py`, `cdsector.py` | ISO 9660 listing, sector reads, writes with EDC/ECC (MODE1/2352 images) |
| `relocate.py` | Moves a file to the end of the data track and repoints the directory record |
| `dpk.py`, `dpkpatch.py` | DIRF `.DPK` archives |
| `sz.py` | The `GAMExx.SZ` script container (bytecode + string table) |
| `textcodec.py`, `jpenc.py`, `glyph_table.tsv` | Game text codes ↔ characters (the Vol. 2 1,778-glyph table) |
| `reinsert.py`, `wrap.py` | Rebuild a script file with English lines: repointing, packing, word wrap and pages |
| `voicemap.py`, `vox.py` | Which script lines own which voice clips; the subtitle text inside `PN_VOXn.PAC` clips |
| `nametabs.py` | Redraws the speaker name tabs (`NAMEIDn.DAT`) |
| `names/` | Longer player names: SH-2 code for the name-entry (`SUBS1.BIN`) and dialogue (`DISPLAY.BIN`) overlays in `PROG.DPK`, Latin letters at the top of the 記号 page, and the player's speaker tab. `build.sh` reassembles the code (binutils-sh4-linux-gnu), `mkfont2.py` rebuilds the tab font |
| `minigfx.py` | Mini-game graphics in English (`SHOTPAC.DPK`): guitar composer, Cultman show, knitting duel, dance lesson, RPG battle, comedy, and the name-entry page tabs and NO! button (`NENTCH2S.PAC`). Redraws each picture in place with its own palette; `--preview DIR IMAGE` writes the new files without patching |
| `titlegfx.py` | Title screen (`NTITLE.RGB/.TIM`: English subtitle and the version from `VERSION`) and opening credit (`TELOP.RGB`) in `IMAGES.DPK` |
| `pak16.py` | Row codec of the 16 bpp full-screen pictures in `PAK.DPK` (decode/encode) |
| `diskchange.py` | Insert Disc screens (`DSKCHG*.PAK`, six versions) in English |
| `datecards.py` | Date/time cards ("Thu, Sep 25" / "After School"), the "Autumn 1997" opening card and the closing credit, all small pictures inside `DATA.DPK` scene files (XDT); re-encoded with `xdtimg.py`, each file kept at its size |
| `progtext.py` | Text inside the mini-game programs (`PROG.DPK`): guitar help from `translations/minigames.tsv`, battle text of the two RPG-style fights from `translations/fights.tsv` |
| `gfx_en.py`, `xdtimg.py`, `fonts/` | Vol. 3 graphics tools (container helpers that `minigfx.py` reuses) and fonts: Liberation, DejaVu and Archivo Black, each with its licence |
| `glyph-table-build/` | The one-off scripts that built `glyph_table.tsv` from the Vol. 3 table, plus `manual_fixes.tsv` |
