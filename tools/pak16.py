"""16-bit row codec of the full-screen pictures in PAK.DPK (DSKCHG*.PAK, TKOPEN.PAK, END.PAK ...).

Checked against the game: TKOPEN.PAK decodes to exactly the start-menu backdrop that a save state
holds in VDP1 VRAM (240 rows, no pixel differs).

Picture = 8-byte header (80 00 3b d6 00 9e 01 3f), 64 zero bytes, then one record per row:
  u16 L        record length: (2 + ops + terminator, rounded up to 4) / 4 - 2
  ops          byte c: top two bits = kind, low six bits = n - 1
                 01  n literal pixels follow (2 bytes each)
                 11  one pixel follows, repeated n times
                 10  n pixels left transparent (no data)
                 00  (c == 0) end of row
  padding      to the next 4-byte boundary (relative to the header); the game ignores its value
Pixels are 15-bit RGB with red in the high bits (VDP1 gets BGR | 0x8000)."""
import struct

HEAD = 8 + 64

def decode(b, W=320, H=240):
    """b: picture stream from its header. Returns (rows, recs); a row is a list of 15-bit pixels,
    None for transparent. recs[i] = (start, end) byte range of row i's whole record."""
    i = HEAD
    rows, recs = [], []
    while len(rows) < H:
        st = i
        i += 2
        row = []
        while True:
            c = b[i]; i += 1
            if c == 0: break
            k, n = c >> 6, (c & 63) + 1
            if k == 1:
                row += struct.unpack('>%dH' % n, b[i:i + 2 * n]); i += 2 * n
            elif k == 3:
                row += [struct.unpack('>H', b[i:i + 2])[0]] * n; i += 2
            elif k == 2:
                row += [None] * n
            else:
                raise ValueError('bad op %02x at %x (row %d)' % (c, i - 1, len(rows)))
        if len(row) != W:
            raise ValueError('row %d is %d pixels wide' % (len(rows), len(row)))
        i = (i + 3) & ~3
        rows.append(row); recs.append((st, i))
    return rows, recs

def encode_row(row):
    ops = bytearray()
    lit = []
    def flush():
        while lit:
            part = lit[:64]; del lit[:64]
            ops.append(0x40 | (len(part) - 1)); ops.extend(struct.pack('>%dH' % len(part), *part))
    x = 0
    while x < len(row):
        p = row[x]; n = 1
        while x + n < len(row) and row[x + n] == p and n < 64: n += 1
        if p is None:
            flush(); ops.append(0x80 | (n - 1))
        elif n >= 3:
            flush(); ops.append(0xC0 | (n - 1)); ops.extend(struct.pack('>H', p))
        else:
            lit.extend([p] * n)
        x += n
    flush()
    ops.append(0)
    body = bytes(ops)
    size = (2 + len(body) + 3) & ~3
    return struct.pack('>H', size // 4 - 2) + body + b'\0' * (size - 2 - len(body))

def encode(orig, rows):
    """Re-encode a picture: rows equal to the original keep their original bytes."""
    old, recs = decode(orig, len(rows[0]), len(rows))
    out = bytearray(orig[:HEAD])
    for r, o, (s, e) in zip(rows, old, recs):
        out += orig[s:e] if list(r) == list(o) else encode_row(r)
    return bytes(out) + orig[recs[-1][1]:]
