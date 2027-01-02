#!/usr/bin/env python3
"""Looks whether something of this Mac stands in what git has: a whole path, the name of the account, an address, or a project of yours.

  checks/clean.py    the files, and the messages of commits that no other branch has yet. Pictures have to be looked at by hand
"""
import getpass, os, re, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.dont_write_bytecode = True
import count

# Those that this one stands on are named on purpose, and so is the account in their public addresses.
NAMED = {"ph", "phantom-factory", "axsaucedo", "engine-2d", "terminal-charts", "phantom-metrics", "phantom-floor", "phantom-engine", "phantom-charts", os.path.basename(count.HERE)}
sh = lambda *a: subprocess.run(["git", "-C", count.HERE, *a], capture_output=True, text=True, errors="replace").stdout
known = (count.read(count.DATA + "/repositories.json") or {"active": []})["active"]
if not known:
    sys.exit("data/repositories.json is not there, so the names of your projects are not known: run count.py first")
names = {n for p in known for n in (os.path.basename(p), count.SHOWN.get(os.path.basename(p), ""))} - NAMED - {"", *count.lines("public")}  # data/public: names that may be read, one in a line
words = [r"(?i)/Users/\w+|/home/\w+", "(?i)" + re.escape(getpass.getuser()), *("(?i)" + re.escape(a) for a in count.owner()), r"(?<![\w-])(?:" + "|".join(map(re.escape, sorted(names, key=len, reverse=True))) + r")(?![\w-])"]
found = 0
texts = {f: open(f"{count.HERE}/{f}", errors="replace").read() for f in sh("ls-files").split("\n") if f and not f.endswith((".png", ".webp")) and os.path.exists(f"{count.HERE}/{f}")}
texts["a commit message"] = sh("log", "--format=%B", "main..HEAD")
for name, text in texts.items():
    for i, line in enumerate(text.split("\n"), 1):
        for hit in {m.group() for w in words for m in re.finditer(w, line)}:
            found += 1
            print(f"{name}:{i}: {hit}")
print(f"{len(texts) - 1} files, {len(names)} names: " + ("clean" if not found else f"{found} found"))
sys.exit(found > 0)
