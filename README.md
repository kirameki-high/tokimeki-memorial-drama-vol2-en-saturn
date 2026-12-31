# Tokimeki Memorial Drama Series Vol. 2: Irodori no Love Song — Sega Saturn English patch

Patches the Japanese Sega Saturn version of *Tokimeki Memorial Drama Series Vol. 2: Irodori no Love Song*
(ときめきメモリアル ドラマシリーズ Vol.2 彩のラブソング, Konami, 1998, two discs) into English. The game's own
engine draws the English: the patch rewrites every scene's text, the subtitles of the voiced lines and the
speaker name tabs, and redraws the title screen, credits, date cards, name-entry tabs, mini-game graphics and
Insert Disc screens. Name entry takes up to 8 Latin letters for each of the player's names, first name first; the confirm buttons read OK! / NO!.

This is an unofficial fan project, and you need your own copy of the game to use it (see the [disclaimer](#disclaimer)).

| | |
|---|---|
| <img src="docs/screenshots/title-screen.png" width="400" alt="Title screen with the English subtitle A Love Song in Many Colors"> | <img src="docs/screenshots/name-entry.png" width="400" alt="Name entry with Kenji Mori filled in, first name first"> |
| <img src="docs/screenshots/opening-scene.png" width="400" alt="Kenji: But a guy like me is actually a bit of a celebrity at school."> | <img src="docs/screenshots/suzune-notebook.png" width="400" alt="Suzune: Oh, here. This is the songwriting notebook you asked for, senpai."> |
| <img src="docs/screenshots/takumi-and-fans.png" width="400" alt="Girl A: Hey, hey. Takumi-senpai, do you have plans for the festival next week?"> | <img src="docs/screenshots/what-kind-of-song.png" width="400" alt="Girl B: Senpai, what kind of song is it going to be this time?"> |

*Emulator screenshots from builds up to v0.5.2. Artwork © Konami.*

**Work in progress (v0.5.5).** The whole script (13,511 lines) and all 5,296 voice-clip subtitles are translated, but
a few menu pictures and the staff roll are still in Japanese and the game hasn't been played through yet: see
[docs/KNOWN_ISSUES.md](docs/KNOWN_ISSUES.md). The translation was made with Claude (Anthropic), scene by
scene, and edited by Craig. The tools come from the
[Vol. 3 project](https://github.com/kirameki-high/tokimeki-memorial-drama-vol3-en), which uses the same engine.

## Disclaimer

This is an unofficial fan project, not affiliated with, endorsed by or sponsored by Konami.
*Tokimeki Memorial* and all related names, characters and artwork are trademarks and copyrights of
Konami Digital Entertainment.

This repository contains no disc images, BIOS files or game files: you need your own copy of the game.
The translation files carry the Japanese text next to the English, for translators to work from. The
patcher only writes a new copy of your disc images and never changes the originals. Don't distribute
patched images.

## Which discs you need

*Irodori no Love Song* for Sega Saturn, Japan (T-9529G, V1.005), both discs, as BIN/CUE images: one `.cue`
per disc, with Track 1 (data) and Track 2 (audio) as separate `.bin` files. Only Track 1 changes.

| Original Track 1 | Size (bytes) |
|---|---|
| Disc 1 | 627,252,528 |
| Disc 2 | 661,403,568 |

## Patching

You need Python 3.10 or newer.

```sh
python -m pip install -r requirements.txt
python patch.py "path/to/your/game folder"
```

Each disc found is built into a new folder next to it, named after the disc with ` [English]` added.
Options: `-o FOLDER` writes there instead, `-f` replaces English discs already built, `--tl DIR` uses another
translations folder.

## Repository layout

| Path | What it holds |
|---|---|
| `patch.py` | The patcher: script (both `GAME1.DPK` and `GAME2.DPK`), voice-clip subtitles, name tabs, longer player names and the English graphics |
| `translations/script.tsv` | Every unique script line, Japanese and English |
| `translations/voice.tsv` | Every unique voice-clip subtitle, Japanese and English |
| `translations/names.tsv` | Speaker name tabs |
| `translations/system.tsv`, `translations/minigames.tsv`, `translations/fights.tsv` | Save and backup-memory messages; the guitar help; the battle text of the two RPG-style fights |
| `translations/batches/` | The per-scene translation batches that `tools/merge.py` merges into `script.tsv` |
| `tools/` | Archive, script, font and disc tools (shared with Vol. 3) plus the Vol. 2 ones; see [docs/README.md](docs/README.md) |
| `tools/glyph_table.tsv` | The Vol. 2 font table (1,778 glyphs) |
| `docs/` | How to translate, known issues, and notes on the game's internals |
