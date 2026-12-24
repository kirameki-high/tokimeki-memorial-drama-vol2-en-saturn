# Translating

Everything a translator edits is in `translations/`.

| File | What it holds |
|---|---|
| `script.tsv` | All story text, menus and choices: one row per unique Japanese line (13,511 rows: 12,590 dialogue, 921 fixed-length). GAME1.DPK and GAME2.DPK carry identical string tables, so one sheet covers both discs. The speaker column holds speaker numbers (tile + 1, see `names.tsv`). |
| `voice.tsv` | Subtitles of voiced lines, one row per unique clip text (5,296 rows). Use `||` to split the English into pages that match the clip's own pages one to one; the patcher then keeps the original timing and speakers. |
| `names.tsv` | Speaker name tabs (NAMEID set: tile, Japanese, English). |
| `batches/` | Per-scene batches (`id<TAB>english`). Run `python tools/merge.py` to merge them into `script.tsv` and check them. **The batches lack the later proofreading fixes (about 150 lines), so merging them now would undo those: edit `script.tsv` directly.** |

The `.tsv` files are tab-separated UTF-8. Keep the columns in the same order.

## Rebuild and test

```sh
python patch.py "path/to/your/game folder" -f
```

Or, to check sizes without a disc image: `python tools/build_dpk.py GAME1.DPK FONT.DPK OUT.DPK`.

## How Vol. 2 differs from Vol. 3 (checked Dec 9)

| Area | Vol. 2 | Reuse |
|---|---|---|
| Platform / engine | Saturn, Konami NAUTS engine, same /NAUTS layout | as is |
| Archives | DIRF .DPK, CRC-32/BZIP2 checksums | `dpk.py` unchanged |
| Script | GAME1.DPK / GAME2.DPK, 60 GAMExx.SZ each, same container; patch both | `sz.py` unchanged |
| Text codes | same 16-bit glyph codes and half-width ASCII | `textcodec.py` unchanged (glyphs < 1778) |
| Font | KPRFONT.MDB, 12x12 2bpp, main font at 0x9D7, 1,778 glyphs (Vol. 3: 1,909) | own `glyph_table.tsv` |
| Glyph order | kana/symbols identical; kanji almost index-for-index the same as Vol. 3 | see `tools/glyph-table-build/` |
| Name tabs | NAMEID1/2.DAT, 34 tiles 40x15 4bpp, same format; new cast | `nametabs.py` + `translations/names.tsv` |
| Discs | all 10 DPKs byte-identical on both discs; the voice archive (PN_VOX1/2.PAC) tells them apart | one sheet for both discs |
| Largest scene | 82 KB (limit ~102 KB) | room for English |

## Glyph table

`tools/glyph_table.tsv` was built by aligning the Vol. 2 glyph sequence with Vol. 3's verified table
(`glyph-table-build/align.py`; bitmaps differ in shading, so the match uses rendered reference fonts plus
sequence order), OCR for the rest (`ocrrest.py`), and context fixes (`manual_fixes.tsv`, applied by
`mktable.py`). Every glyph the script or a voice clip uses was compared with its font bitmap in v0.5.3, which
corrected 20 look-alikes in use. To fix another one, change `tools/glyph_table.tsv` and `manual_fixes.tsv`, and also the
Japanese text in `script.tsv` and `voice.tsv`: the patcher finds each English line by its decoded Japanese.

## CD player titles

Track titles have fixed slots. If a title's English is too long for its slot, `reinsert.py` moves the title and
updates the CD player's pointer to it (海, "Sea", in `GAME12.SZ`), so its `max_bytes` is blank in `script.tsv`.

## Version number

`VERSION` (one line, e.g. `0.5.1`) is drawn on the title screen as "English v0.5.1", so test builds can be told
apart. Bump it in every change that alters the discs (0.5.1, 0.5.2, ...); changes to docs alone leave it as is.
