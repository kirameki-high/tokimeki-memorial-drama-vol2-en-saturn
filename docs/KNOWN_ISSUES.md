# Known issues

- Still in Japanese: the menu pictures (PNMENU/SELECT.PAK), the Insert Disc screens (DSKCHG*.PAK) and the staff roll
  (ROLL.PAK). They use a compressed picture format that hasn't been decoded yet. The ending title card (S0164.XDT) keeps
  the Japanese logo, and S0003.XDT (a developer placeholder, "this cut isn't ready yet") is left as is.
- Mini-game graphics are in English but not yet seen in the running game: the Extras menu is locked on a new save,
  so they were checked by decoding the patched files. The `nameid` picture in the guitar help screen (GTHELP.TTP) is
  a blank 40x15 speaker-plate frame with no text, so it is left as it is.
- The patched game hasn't been played through from start to finish yet.
- id 9604: CD track title 海 (Sea) has a 2-byte slot, left in Japanese.
- Player names: up to 8 Latin letters each. A Japanese name still has the game's 3-character limit.
- Long player names are squeezed to fit the 40-pixel speaker tab, which shows the given name (or the surname if only that one is in Latin letters).
- Longer names are only tested on Disc 1 in an emulator so far.
- A few rare kanji may still be mapped to a look-alike in `tools/glyph_table.tsv`.
