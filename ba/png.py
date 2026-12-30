"""Read Mesen's screenshots."""
import struct, zlib
import numpy as np

def png_gray(data):
    w = h = 0
    idat, i = b"", 8
    while i < len(data):
        n, kind = struct.unpack(">I4s", data[i:i + 8])
        body = data[i + 8:i + 8 + n]
        if kind == b"IHDR":
            w, h, depth, ctype = struct.unpack(">IIBB", body[:10])
        if kind == b"IDAT":
            idat += body
        i += 12 + n
    bpp = {2: 3, 6: 4}[ctype]
    raw = zlib.decompress(idat)
    img = np.zeros((h, w * bpp), np.uint8)
    for y in range(h):
        f = raw[y * (w * bpp + 1)]
        row = bytearray(raw[y * (w * bpp + 1) + 1:(y + 1) * (w * bpp + 1)])
        up = img[y - 1] if y else np.zeros(w * bpp, np.uint8)
        for x in range(w * bpp):
            a = row[x - bpp] if x >= bpp else 0
            b = int(up[x]); c = int(up[x - bpp]) if x >= bpp else 0
            if f == 1: row[x] = (row[x] + a) & 255
            elif f == 2: row[x] = (row[x] + b) & 255
            elif f == 3: row[x] = (row[x] + (a + b) // 2) & 255
            elif f == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                row[x] = (row[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        img[y] = np.frombuffer(bytes(row), np.uint8)
    return img.reshape(h, w, bpp)[..., :3].mean(axis=2)

def window(shot):
    """The 160x120 video window: tiles 6..25 across, 7..21 down (NTSC crops 8 lines if 224 tall)."""
    top = 56 - (240 - shot.shape[0]) // 2
    return shot[top:top + 120, 48:208]
