#!/usr/bin/env python3
"""How long from a key or a move of the pointer to the first change on the screen, in a terminal of its own with the made-up numbers.

  checks/speed.py    over 100 ms is wrong. A busy Mac makes it slower, so the load stands beside it
"""
import base64, fcntl, os, pty, re, select, struct, subprocess, sys, termios, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
subprocess.run([ROOT + "/docs/demo.py"], check=True)
if os.path.exists(ROOT + "/tmp/demo/data/targets.json"):
    os.remove(ROOT + "/tmp/demo/data/targets.json")
# An error of the script is a picture too, and answers keys. So first whether each view stands there without one.
seen = subprocess.run([ROOT + "/now", "demo", "test", "floor"], input="size 38x47\nwait 9000\nfind Cost\nkey 3\nwait 9000\nkey 1\nkey Enter\nwait 100\nkey Escape\nkey t\nwait 100\nkey Escape\nkey ArrowLeft\nwait 20000\nmove 200,120\nwait 200\nfind commits\n", capture_output=True, text=True)
wrong = [l for l in (seen.stdout + seen.stderr).split("\n") if l.startswith("wrong")]
if wrong or seen.returncode:
    sys.exit("\n".join(wrong) or seen.stdout[-600:] + seen.stderr[-600:])
pid, fd = pty.fork()
if pid == 0:
    time.sleep(0.3)
    os.execv(ROOT + "/now", [ROOT + "/now", "demo", "floor"])
fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", 47, 38, 608, 1551))


kept, taken = b"", None


def heard(seconds, until=None):
    """What comes in that time, answering as a terminal does. Gives the moment of the first picture."""
    global kept, taken
    end, first = time.perf_counter() + seconds, None
    while time.perf_counter() < end:
        if not select.select([fd], [], [], 0.002)[0]:
            continue
        got = os.read(fd, 1 << 20)
        if b"\x1b[16t" in got:
            os.write(fd, b"\x1b[6;33;16t")
        if b"\x1b[c" in got:
            os.write(fd, b"\x1b_Gi=1;OK\x1b\\\x1b[?62c")
        # A terminal reads the file of each picture, and the engine waits for that.
        kept = (kept + got)[-6000:]
        for name in re.findall(rb"\x1b_G[^;\x1b]*a=T[^;\x1b]*;([^\x1b]+)\x1b\\", kept):
            if name != taken:
                taken = name
                try:
                    with open(base64.b64decode(name), "rb", 0) as f:
                        f.read(1)
                except OSError:
                    pass
        if b"a=T" in got and first is None:
            first = time.perf_counter()
            if until:
                return first
    return first


failed = 0
heard(8)
move = lambda x, y: b"\x1b[<35;%d;%dM" % (x, y)
for what, keys, rest in (("the pointer on the pace", move(200, 120), 0.6), ("one further on it", move(260, 120), 0.6), ("the day adding up", move(260, 280), 0.6), ("a gauge", move(300, 460), 0.6), ("the cost", move(300, 820), 0.6), ("the work scheduled", move(300, 1285), 0.6), ("away from all", move(2, 1540), 0.6),
                         ("t, the target", b"t", 0.6), ("a digit", b"2", 0.6), ("Escape", b"\x1b", 0.6), ("t again", b"t", 0.6), ("Enter, sets it", b"\r", 9), ("Enter, why", b"\r", 0.6), ("Escape", b"\x1b", 0.6),
                         ("3, the week", b"3", 9), ("the pointer on a bar", move(380, 470), 0.6), ("left, the week before", b"\x1b[D", 9), ("1, now", b"1", 0.6), ("left, an hour back", b"\x1b[D", 20), ("one more", b"\x1b[D", 0.6), ("Backspace", b"\x7f", 0.6)):
    heard(0.4)
    at = time.perf_counter()
    os.write(fd, keys)
    first = heard(2, True)
    ms = (first - at) * 1000 if first else None
    failed += ms is None or ms > 100
    print(("ok    " if ms is not None and ms <= 100 else "WRONG ") + f"{what}: " + (f"{ms:.0f} ms" if ms is not None else "nothing changed"))
    heard(rest)
os.write(fd, b"\x7f")
end = time.time() + 3
while time.time() < end and os.waitpid(pid, os.WNOHANG)[0] == 0:
    heard(0.1)
print(f"load {os.getloadavg()[0]:.0f} on {os.cpu_count()} cores")
print("all right" if not failed else f"{failed} wrong")
sys.exit(failed > 0)
