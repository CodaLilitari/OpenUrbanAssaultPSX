"""A disc image with a few files in it, in the layout of a PlayStation disc and without anything of a game."""
import struct
from pathlib import Path

SECTOR = 2048


def both(value: int, size: str) -> bytes:
    return struct.pack("<" + size, value) + struct.pack(">" + size, value)


def entry(name: bytes, at: int, size: int, folder: bool = False) -> bytes:
    body = (b"\0" + both(at, "I") + both(size, "I") + bytes([99, 5, 14, 12, 0, 0, 0, 2 if folder else 0, 0, 0])
            + both(1, "H") + bytes([len(name)]) + name)
    body += b"\0" * ((len(body) + 1) % 2)
    return bytes([len(body) + 1]) + body


def write_disc(path: Path, files: dict[str, bytes]) -> Path:
    """A raw image, 2352 bytes a sector, with these files in its root folder."""
    root, at = 18, 19
    listing, sectors = entry(b"\0", root, SECTOR, True) + entry(b"\1", root, SECTOR, True), {}
    for name in sorted(files):
        data = files[name]
        listing += entry(name.encode("ascii") + b";1", at, len(data))
        for i in range(0, max(len(data), 1), SECTOR):
            sectors[at] = data[i:i + SECTOR]
            at += 1
    volume = bytearray(SECTOR)
    volume[0:7] = b"\1CD001\1"
    volume[8:40], volume[40:72] = b"PLAYSTATION".ljust(32), b"MADEUP".ljust(32)
    volume[80:88], volume[120:124], volume[124:128] = both(at, "I"), both(1, "H"), both(1, "H")
    volume[128:132] = both(SECTOR, "H")
    volume[156:190] = entry(b"\0", root, SECTOR, True)[:34]
    sectors |= {16: bytes(volume), 17: b"\xffCD001\1", root: listing}
    with open(path, "wb") as image:
        for n in range(at):
            minute, second, frame = (n + 150) // 4500, (n + 150) // 75 % 60, (n + 150) % 75
            head = b"\0" + b"\xff" * 10 + b"\0" + bytes(int(str(v), 16) for v in (minute, second, frame)) + b"\2"
            image.write((head + bytes([0, 0, 8, 0]) * 2 + sectors.get(n, b"").ljust(SECTOR, b"\0")).ljust(2352, b"\0"))
    return path
