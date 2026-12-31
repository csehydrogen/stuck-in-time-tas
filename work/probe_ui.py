"""Read installed GameMaker UI frames into memory for local pixel checks."""
import bz2
from functools import lru_cache
import struct
from PIL import Image
from game import chunks, d, entries, i, s, u


_sprites = entries(chunks["SPRT"])
_textures = entries(chunks["TXTR"])
_names = {s(u(ptr)): index for index, ptr in enumerate(_sprites)}


@lru_cache(maxsize=4)
def _page(index):
    entry = _textures[index]
    start = u(entry + 12)
    end = start + u(entry + 8)
    assert d[start:start+4] == b"2zoq"
    data = bz2.decompress(d[start+8:end])
    magic, w, h, n = struct.unpack_from("<4sHHI", data)
    assert magic == b"fioq" and len(data) == n + 12
    seen = [(0, 0, 0, 0)] * 64
    r, g, b, a = 0, 0, 0, 255
    pixels = bytearray()
    p = 12
    while p < len(data):
        op = data[p]
        p += 1
        run = 1
        if op < 0x40:
            r, g, b, a = seen[op]
        elif op < 0x60:
            run += op & 31
        elif op < 0x80:
            run += 32 + ((op & 31) << 8) + data[p]
            p += 1
        elif op < 0xc0:
            r += (((op >> 4) & 3) ^ 2) - 2
            g += (((op >> 2) & 3) ^ 2) - 2
            b += ((op & 3) ^ 2) - 2
        elif op < 0xe0:
            v = data[p]
            p += 1
            r += ((op & 31) ^ 16) - 16
            g += ((v >> 4) ^ 8) - 8
            b += ((v & 15) ^ 8) - 8
        elif op < 0xf0:
            v = (op << 16) | (data[p] << 8) | data[p+1]
            p += 2
            r += (((v >> 15) & 31) ^ 16) - 16
            g += (((v >> 10) & 31) ^ 16) - 16
            b += (((v >> 5) & 31) ^ 16) - 16
            a += ((v & 31) ^ 16) - 16
        else:
            if op & 8:
                r = data[p]
                p += 1
            if op & 4:
                g = data[p]
                p += 1
            if op & 2:
                b = data[p]
                p += 1
            if op & 1:
                a = data[p]
                p += 1
        r, g, b, a = r & 255, g & 255, b & 255, a & 255
        color = r, g, b, a
        seen[(r ^ g ^ b ^ a) & 63] = color
        pixels.extend(bytes(color) * run)
    assert len(pixels) == w*h*4
    return Image.frombytes("RGBA", (w, h), bytes(pixels))


def _sprite_ptr(key):
    return _sprites[_names[key] if isinstance(key, str) else key]


def origin(key):
    ptr = _sprite_ptr(key)
    return i(ptr + 48), i(ptr + 52)


def frame_count(key):
    return u(_sprite_ptr(key) + 84)


def sprite(key, frame=0, scale=1):
    """Return an RGBA PIL image on the original canvas by sprite name or ID."""
    ptr = _sprite_ptr(key)
    if not 0 <= frame < frame_count(key):
        raise IndexError((key, frame))
    item = u(ptr + 88 + 4*frame)
    x, y, w, h, tx, ty, tw, th, _, _, page = struct.unpack_from("<11H", d, item)
    patch = _page(page).crop((x, y, x+w, y+h))
    if (tw, th) != patch.size:
        patch = patch.resize((tw, th), Image.Resampling.NEAREST)
    canvas = Image.new("RGBA", (u(ptr+4), u(ptr+8)))
    canvas.paste(patch, (tx, ty))
    if scale != 1:
        canvas = canvas.resize((round(canvas.width*scale), round(canvas.height*scale)),
                               Image.Resampling.NEAREST)
    return canvas


load_sprite = sprite
