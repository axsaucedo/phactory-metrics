#!/usr/bin/env python3
"""The pace over the day as a strip, for the top of the Phactory Floor. now strip WIDTH HEIGHT OUT calls it.

It writes OUT.rgba, WIDTH times HEIGHT pixels with a clear ground, and OUT.json, where the points are and what stands behind them. At
once from the numbers that are there, and if they are older than 240 seconds it counts and writes both again. Each is swapped in whole.
"""
import fcntl, json, os, subprocess, sys, zlib
import count

OLD = 240


def pixels(png):
    """The size and the RGBA of a PNG as the engine writes it: 8 bits, not interlaced."""
    data, at, size = b"", 8, None
    while at < len(png):
        n, kind = int.from_bytes(png[at:at + 4], "big"), png[at + 4:at + 8]
        body, at = png[at + 8:at + 8 + n], at + 12 + n
        if kind == b"IHDR":
            size = int.from_bytes(body[:4], "big"), int.from_bytes(body[4:8], "big")
            if (body[8], body[9], body[12]) != (8, 6, 0):
                raise OSError("the engine wrote another kind of picture")
        elif kind == b"IDAT":
            data += body
    raw, line, out, above = zlib.decompress(data), size[0] * 4, [], bytearray(size[0] * 4)
    for y in range(size[1]):
        how, row = raw[y * (line + 1)], bytearray(raw[y * (line + 1) + 1:(y + 1) * (line + 1)])
        if how == 1:
            for i in range(4, line):
                row[i] = (row[i] + row[i - 4]) & 255
        elif how == 2:
            row = bytearray((a + b) & 255 for a, b in zip(row, above))
        elif how == 3:
            for i in range(line):
                row[i] = (row[i] + ((row[i - 4] if i > 3 else 0) + above[i] >> 1)) & 255
        elif how == 4:
            for i in range(line):
                a, b, c = row[i - 4] if i > 3 else 0, above[i], above[i - 4] if i > 3 else 0
                p, q, r = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                row[i] = (row[i] + (a if p <= q and p <= r else b if q <= r else c)) & 255
        out.append(bytes(row))
        above = row
    return size, out


def draw(engine, width, height, out):
    """Draws from data/now.json, if it has the form of this version."""
    mine = f"{out}.{os.getpid()}"
    # The engine draws whole cells of 16 by 33 pixels, and keeps a row for itself.
    say = f"size {-(-width // 16)}x{-(-height // 33) + 1}\nwait 200\nshot {mine}.png\n"
    r = subprocess.run([engine, "test", count.HERE + "/now.js", f"data={count.DATA}", f"strip={width}x{height}", f"points={mine}.points", *(["demo"] if "METRICS_NOW" in os.environ else [])], input=say, capture_output=True, text=True)
    try:
        if not os.path.exists(mine + ".points"):
            raise OSError("the strip was not drawn: " + (r.stdout + r.stderr).strip().split("\n")[-1][:200])
        with open(mine + ".png", "rb") as f:
            _, rows = pixels(f.read())
        with open(mine + ".rgba", "wb") as f:
            f.write(b"".join(row[:width * 4] for row in rows[:height]))
        os.replace(mine + ".rgba", out + ".rgba")
        os.replace(mine + ".points", out + ".json")
    finally:
        for left in (".png", ".points", ".rgba"):
            if os.path.exists(mine + left):
                os.remove(mine + left)


def written():
    """When the numbers were written, to see whether there are others since."""
    try:
        return os.stat(count.DATA + "/now.json").st_mtime_ns
    except OSError:
        return None


def numbers():
    """How old the numbers are, in seconds, or None if there are none of this version."""
    kept = count.read(count.DATA + "/now.json")
    return count.clock() - kept["at"] if kept and kept.get("form") == count.FORM else None


if __name__ == "__main__":
    try:
        engine, width, height, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), os.path.abspath(sys.argv[4])
        if not (200 <= width <= 8000 and 40 <= height <= 2000):
            sys.exit("a strip is from 200 to 8000 pixels wide and from 40 to 2000 high")
    except (IndexError, ValueError):
        sys.exit("now strip WIDTH HEIGHT OUT, with a size in pixels")
    try:
        os.makedirs(count.DATA, exist_ok=True)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        drawn = None
        if numbers() is not None:
            drawn = written()
            draw(engine, width, height, out)
        if numbers() is None or numbers() > OLD:
            with open(count.DATA + "/counting", "w") as f:
                fcntl.flock(f, fcntl.LOCK_EX)  # of two at once the second waits, and finds the numbers new
                if numbers() is None or numbers() > OLD:
                    count.count_now()
        if written() != drawn:  # also if another strip counted while this one drew
            draw(engine, width, height, out)
    except OSError as e:
        sys.exit(str(e))
