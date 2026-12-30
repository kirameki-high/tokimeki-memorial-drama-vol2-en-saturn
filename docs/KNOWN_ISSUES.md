# Known issues

- The battle text of the two RPG-style fights is still in Japanese: about 80 lines in the Boss fight (`ISUBS5.BIN`) and 30
  in the punk fight (`ISUBSA.BIN`), such as "番長「なかなかやるな". It is inside the programs in `PROG.DPK`, packed without spare room,
  so the English needs the strings moved and their pointers updated. `python tools/progtext.py TRACK1.bin` lists it.
- `ISUBS8.BIN` holds the lyrics of two songs in Japanese; whether the game shows them on screen has not been checked.
- Guitar help ("How do I play guitar"): stray dots cover the first letters of the player's name in the speaker tab.
- Still in Japanese: the menu pictures in PNMENU/SELECT.PAK and the staff roll (ROLL.PAK, a 4-bit picture format that
  hasn't been decoded yet). The ending title card (S0164.XDT) keeps the Japanese logo, and S0003.XDT (a developer
  placeholder, "this cut isn't ready yet") is left as is.
- The English Insert Disc screens are checked by decoding the patched files and by showing a re-encoded picture in the
  start menu; the disc change itself hasn't been reached in an emulator yet.
- Mini-game graphics are in English but mostly not yet seen in the running game: the Extras menu is locked on a new save,
  so they were checked by decoding the patched files. The `nameid` picture in the guitar help screen (GTHELP.TTP) is
  a blank 40x15 speaker-plate frame with no text, so it is left as it is.
- The patched game hasn't been played through from start to finish yet.
- Player names: up to 8 Latin letters each. A Japanese name still has the game's 3-character limit.
- Long player names are squeezed to fit the 40-pixel speaker tab, which shows the given name (or the surname if only that one is in Latin letters).
- Longer names are only tested on Disc 1 in an emulator so far.
- `tools/glyph_table.tsv`: every glyph the script or a voice clip uses was checked against the font bitmaps in v0.5.3.
  Glyphs the game never uses were not checked and may still be mapped to a look-alike.
