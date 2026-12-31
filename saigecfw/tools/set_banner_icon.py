"""Put a still 32x32 icon into a DSi animated banner (booter/twl_banner.bin) or a built BOOT.NDS.
Usage: set_banner_icon.py <icon.png> <twl_banner.bin | BOOT.NDS> ..."""
import struct, sys
from PIL import Image
def crc16(d):
    c = 0xFFFF
    for b in d:
        c ^= b
        for _ in range(8): c = (c >> 1) ^ (0xA001 if c & 1 else 0)
    return c
im = Image.open(sys.argv[1]).convert('RGBA'); assert im.size == (32, 32)
pal = [(255, 0, 255)]; px = []
for r, g, b, a in im.getdata():
    if a < 128: px.append(0); continue
    c = (r, g, b)
    if c not in pal[1:]: pal.append(c)
    px.append(pal.index(c, 1))
assert len(pal) <= 16, 'icon needs at most 15 colours'
bitmap = bytearray()
for t in range(16):
    for y in range(8):
        row = (t // 4 * 8 + y) * 32 + t % 4 * 8
        bitmap += bytes(px[row+x] | px[row+x+1] << 4 for x in range(0, 8, 2))
palette = b''.join(struct.pack('<H', (r >> 3) | (g >> 3) << 5 | (b >> 3) << 10) for r, g, b in pal + [(0, 0, 0)] * (16 - len(pal)))
for path in sys.argv[2:]:
    d = bytearray(open(path, 'rb').read())
    o = 0 if len(d) == 0x23C0 else struct.unpack_from('<I', d, 0x68)[0]
    b = d[o:o+0x23C0]
    assert len(b) == 0x23C0 and struct.unpack_from('<H', b)[0] == 0x103, path
    b[0x20:0x220] = bitmap; b[0x220:0x240] = palette
    b[0x1240:0x2240] = bitmap * 8; b[0x2240:0x2340] = palette * 8
    b[0x2340:0x23C0] = struct.pack('<H', 60).ljust(0x80, b'\0')   # one still frame
    for at, a, z in ((2, 0x20, 0x840), (4, 0x20, 0x940), (6, 0x20, 0xA40), (8, 0x1240, 0x23C0)):
        struct.pack_into('<H', b, at, crc16(b[a:z]))
    d[o:o+0x23C0] = b
    open(path, 'wb').write(d)
