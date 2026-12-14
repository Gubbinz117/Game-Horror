"""Validate a tile-grid level JSON and optionally render a small preview PNG.

Level format (design/levels/*.json):
{
  "name": "scout_ship",
  "width": 12, "height": 7,
  "legend": {"#": "wall", ".": "floor", "D": "door", "S": "spawn", "X": "exit", " ": "void"},
  "tiles": ["############", "#S...D....X#", ...]
}
Roles "wall" and "void" block movement; everything else is walkable.

Usage:
  python3 tools/level_check.py design/levels/scout_ship.json --png scratch/levels/scout_ship.png
Exit code 0 = valid, 1 = problems (listed briefly).
"""
import argparse, json, struct, sys, zlib
from collections import deque

COLOURS = {"wall": (40, 44, 52), "void": (0, 0, 0), "floor": (150, 150, 160), "door": (160, 110, 60),
           "spawn": (60, 200, 90), "exit": (220, 70, 70), "hazard": (230, 180, 40)}
OTHER = (80, 140, 230)
BLOCKING = {"wall", "void"}


def write_png(path, w, h, rows):
    raw = b"".join(b"\x00" + r for r in rows)
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("level")
    ap.add_argument("--png", help="write a preview image here")
    ap.add_argument("--scale", type=int, default=8)
    a = ap.parse_args()

    with open(a.level, encoding="utf-8") as f: L = json.load(f)
    problems = []
    tiles, legend = L.get("tiles", []), L.get("legend", {})
    W, H = L.get("width", len(tiles[0]) if tiles else 0), L.get("height", len(tiles))

    if len(tiles) != H: problems.append(f"height {H} but {len(tiles)} rows")
    for y, row in enumerate(tiles):
        if len(row) != W: problems.append(f"row {y} has {len(row)} tiles, expected {W}")
        bad = sorted({c for c in row if c not in legend})
        if bad: problems.append(f"row {y} uses undefined tiles {bad}")

    role = lambda x, y: legend.get(tiles[y][x], "?") if 0 <= y < len(tiles) and 0 <= x < len(tiles[y]) else "void"
    cells = [(x, y) for y in range(len(tiles)) for x in range(len(tiles[y]))]
    spawns = [c for c in cells if role(*c) == "spawn"]
    exits = [c for c in cells if role(*c) == "exit"]
    if len(spawns) != 1: problems.append(f"need exactly 1 spawn, found {len(spawns)}")
    if not exits: problems.append("no exit")

    if spawns:
        seen, q = {spawns[0]}, deque([spawns[0]])
        while q:
            x, y = q.popleft()
            for n in ((x+1, y), (x-1, y), (x, y+1), (x, y-1)):
                if n not in seen and role(*n) not in BLOCKING:
                    seen.add(n); q.append(n)
        walk = [c for c in cells if role(*c) not in BLOCKING]
        unreached = [c for c in walk if c not in seen]
        if any(e not in seen for e in exits): problems.append("an exit is unreachable from spawn")
        if unreached: problems.append(f"{len(unreached)} walkable tiles unreachable, e.g. {unreached[:5]}")
        print(f"{L.get('name', a.level)}: {W}x{H}, {len(walk)} walkable, {len(seen)} reachable")

    if a.png and tiles:
        s = a.scale
        rows = []
        for y in range(H):
            line = b"".join(bytes(COLOURS.get(role(x, y), OTHER)) * s for x in range(W))
            rows.extend([line] * s)
        write_png(a.png, W * s, H * s, rows)
        print(f"preview: {a.png}")

    if problems:
        print("PROBLEMS:\n- " + "\n- ".join(problems[:20]))
        sys.exit(1)
    print("OK")


if __name__ == "__main__":
    main()
