"""Word wrap for the dialogue box: explicit '|' line breaks, 3 lines per page.
Widths come from the proportional font table in KPRFONT.MDB (px per ASCII char)."""
WIDTH = {}

def load_font(mdb):
    """Read the ASCII widths from KPRFONT.MDB (bytes, from FONT.DPK on the disc). Call before wrapping."""
    WIDTH.clear()
    WIDTH.update({chr(0x20 + i): mdb[8 + 4 * i] for i in range(95)})
NAME_PX = 64           # player name: up to 8 Latin letters (tools/names caps it at 64 px)
AYAKO_PX = 79          # what the player calls Ayako: "Katagiri-san" is the widest (progtext.NICKNAMES)
FIRST, OTHER, LINES = 170, 185, 3

def px(s):
    return sum(NAME_PX if c == '\x01' else AYAKO_PX if c == '\x02' else 0 if c >= '\ue000' else WIDTH[c] for c in s)

def wrap(text, first=FIRST, other=OTHER, lines_per_page=LINES):
    """Returns (wrapped text with '|' breaks, list of lines). '\x01' stands for the player's name, '\x02' for Ayako's."""
    out, cur = [], ''
    for w in text.split(' '):
        limit = first if len(out) % lines_per_page == 0 else other
        cand = w if not cur else cur + ' ' + w
        if px(cand) <= limit or not cur:
            cur = cand
        else:
            out.append(cur); cur = w
    out.append(cur)
    return '|'.join(out), out
