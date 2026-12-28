#!/usr/bin/env python3
"""Makes docs/film.webp from the real program with the made-up numbers of docs/demo.py. It needs Pillow and e2d.

e2d test draws without a screen and on a clock of its own. A picture is kept every 100 ms of it, with a line below that says what happens.
"""
import os, pathlib, shutil, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parents[1]
AT, STEP, WIDTH, BAR = ROOT / "tmp/film", 100, 880, 38
STORY = [  # what the line says, commands, how long to look in ms
    ("How do your agents do now? The last 60 minutes against the target", ["wait 30000"], 2800),
    ("t sets the target: so many commits a day", ["key t"], 900),
    ("t sets the target: so many commits a day", ["key 2", "wait 150", "key 4", "wait 150", "key 0", "wait 150", "key 0"], 1100),
    ("The word follows at once", ["key Enter", "wait 9000"], 1900),
    ("Enter shows why, and who waits for you", ["key Enter"], 900),
    ("Enter shows why, and who waits for you", ["key ArrowDown"], 1000),
    ("The left arrow goes back, hour by hour", ["key Escape", "key ArrowLeft", "wait 30000"], 1000),
    ("The left arrow goes back, hour by hour", ["key ArrowLeft"], 800),
    ("The left arrow goes back, hour by hour", ["key ArrowLeft"], 1100),
    ("The pointer shows the numbers of each moment", ["key Escape", "wait 200", "move 1150,250"], 1000),
    ("The pointer shows the numbers of each moment", ["move 1300,250"], 1100),
    ("The pointer shows the numbers of each moment", ["move 300,900"], 1200),
    ("2 is the report of the day", ["move 2,2", "key 2", "wait 60000"], 2000),
    ("3 is the week", ["key 3", "wait 9000"], 1000),
    ("3 is the week", ["move 330,520"], 1200),
    ("3 is the week", ["move 560,520"], 1200),
    ("4 is the month", ["move 2,2", "key 4", "wait 9000"], 2200),
]
shutil.rmtree(AT, ignore_errors=True)
shutil.rmtree(ROOT / "tmp/demo", ignore_errors=True)
AT.mkdir(parents=True)
lines, shots = ["size 100x37"], []
for says, commands, ms in STORY:
    lines += commands
    for _ in range(ms // STEP):
        shots.append((AT / f"{len(shots):04}.png", says))
        lines += [f"wait {STEP}", f"shot {shots[-1][0]}"]
# now itself finds the engine and makes the numbers. Given "test", it plays the story.
r = subprocess.run([ROOT / "now", "demo", "test", "ground"], input="\n".join(lines) + "\n", text=True, capture_output=True)
wrong = [l for l in r.stdout.splitlines() if l.startswith("wrong")]
if wrong or r.returncode:
    sys.exit(f"{wrong or r.stdout[-500:] + r.stderr[-500:]}")
letters, frames, long = ImageFont.truetype("/System/Library/Fonts/SFNS.ttf", 20), [], []
for path, says in shots:
    shot = Image.open(path).convert("RGB")
    height = WIDTH * shot.height // shot.width
    frame = Image.new("RGB", (WIDTH, height + BAR), "#0d0718")
    frame.paste(shot.resize((WIDTH, height), Image.LANCZOS))
    ImageDraw.Draw(frame).text((14, height + 7), says, font=letters, fill="#f1eaff")
    if frames and frame.tobytes() == frames[-1].tobytes():  # one picture for as long as nothing moves
        long[-1] += STEP
    else:
        frames.append(frame), long.append(STEP)
out = ROOT / "docs/film.webp"
frames[0].save(out, save_all=True, append_images=frames[1:], duration=long, loop=0, quality=82, method=6)
print(f"docs/film.webp: {sum(long) / 1000:.1f} seconds, {len(frames)} pictures, {out.stat().st_size // 1024} KB")
