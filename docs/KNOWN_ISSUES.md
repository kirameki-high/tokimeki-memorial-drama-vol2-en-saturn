# Known issues

- The two RPG-style fights were played in an emulator (both to the end, with the Boss fight's items). The Boss's
  surrender lines (about 15) haven't been seen on screen yet.
- `ISUBS8.BIN` holds the lyrics of two songs in Japanese; whether the game shows them on screen has not been checked.
- The "After School" title card (放課後編, with the game logo), seen after a mini-game in the test menu, is still a Japanese picture.
- Still in Japanese: the menu pictures in PNMENU/SELECT.PAK and the staff roll (ROLL.PAK, a 4-bit picture format that
  hasn't been decoded yet). The ending title card (S0164.XDT) keeps the Japanese logo, and S0003.XDT (a developer
  placeholder, "this cut isn't ready yet") is left as is.
- The English Insert Disc screens are checked by decoding the patched files and by showing a re-encoded picture in the
  start menu; the disc change itself hasn't been reached in an emulator yet.
- Mini-game graphics: both fights, the Cultman show and the dance lesson were seen in English in the running game (see "Test
  menu" in game-internals.md); the others were checked by decoding the patched files.
- The patched game hasn't been played through from start to finish yet.
- Player names: up to 8 Latin letters each. A Japanese name still has the game's 3-character limit.
- Long player names are squeezed to fit the 40-pixel speaker tab, which shows the given name (or the surname if only that one is in Latin letters).
- Longer names are only tested on Disc 1 in an emulator so far.
- `tools/glyph_table.tsv`: every glyph the script or a voice clip uses was checked against the font bitmaps in v0.5.3.
  Glyphs the game never uses were not checked and may still be mapped to a look-alike.
