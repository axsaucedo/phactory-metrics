#!/usr/bin/env python3
"""Whether one commit is slower than another, beyond chance. Both play the same command on the same machine, in turns. For what judges time on GitHub's
Macs, where a fixed limit says more about the machine than about the code. It is the same file in all projects.

  checks/slower.py OLD NEW COMMAND    8 times each, and once before that which doesn't count. COMMAND plays in a checkout of each commit, and builds
                                      there first if it has to: checks/slower.py origin/main HEAD 'make build && checks/speed.py'
  checks/slower.py test               the rule itself, with made-up times

COMMAND prints a line for each step, `ok NAME: 12 ms` or `WRONG NAME: 120 ms`, or `nothing changed` in place of the time. Its own verdict isn't asked.

A step is slower if the times of NEW rank above those of OLD as they would by chance in less than 5 of 100 whole comparisons: the exact rank test, to one
side, with its limit divided by the number of steps. All steps of a run together are 1 more such step. Steps that only NEW has can't be compared, so the
middle of their times stays below SLOWER_MOST, which is 100 ms if nothing is said. A step that only OLD has is wrong too, since NEW may have broken off
before it. Those that are gone on purpose are named in SLOWER_GONE, with a semicolon between them.

Green says that nothing was found. What is slower everywhere by a tenth is found nearly always, and a single step that is slower by a fifth often isn't.
"""
import itertools, os, re, shutil, statistics, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TIMES, CHANCE, MOST, NOTHING = 8, 0.05, float(os.environ.get("SLOWER_MOST", 100)), 2000
GONE = {s.strip() for s in os.environ.get("SLOWER_GONE", "").split(";")}


def chance(old, new):
    """How often chance alone ranks new as high as it is here or higher."""
    both = sorted(old + new)
    rank = lambda v: both.index(v) + (both.count(v) + 1) / 2
    ranks, here = [rank(v) for v in both], sum(map(rank, new))
    sums = [sum(c) for c in itertools.combinations(ranks, len(new))]
    return sum(s >= here - 1e-9 for s in sums) / len(sums)


def play(folder, command, first=None):
    """The milliseconds of each step. Some have the same name, so they are counted. Each run of a commit has the steps of its first one, or no comparison holds."""
    said = subprocess.run(["sh", "-c", command], cwd=folder, capture_output=True, text=True)
    got = {}
    for name, ms in re.findall(r"^(?:ok|WRONG) +(.+): (?:([\d.]+) ms|nothing changed)$", said.stdout, re.M):
        got[name if name not in got else name + ", again"] = float(ms or NOTHING)
    if not got:
        sys.exit(f"{folder} told no time:\n{said.stdout[-800:]}{said.stderr[-800:]}")
    if first and set(got) != set(first):
        sys.exit(f"{folder} did not play the same steps each time: {sorted(set(got) ^ set(first))}")
    print(folder.split("/")[-1], re.findall(r"^load.*", said.stdout, re.M), list(got.values()), flush=True)
    return got


def verdict(old, new):
    """Prints each step, and gives how many are slower."""
    steps = [s for s in new[0] if all(s in r for r in old + new)]
    rows = {s: ([r[s] for r in old], [r[s] for r in new]) for s in steps}
    rows["all of these together"] = tuple([sum(r[s] for s in steps) for r in runs] for runs in (old, new))
    wrong = 0
    for s, (a, b) in rows.items():
        p = chance(a, b)
        slower = p < CHANCE / len(rows)
        wrong += slower
        print(f"{'WRONG' if slower else 'ok   '} {s}: {statistics.median(a):.0f} ms before, {statistics.median(b):.0f} ms now, by chance {p:.4f}")
    for s in [s for s in new[0] if s not in steps]:
        ms = statistics.median(r.get(s, NOTHING) for r in new)
        wrong += ms > MOST
        print(f"{'ok   ' if ms <= MOST else 'WRONG'} {s}: {ms:.0f} ms, new")
    for s in dict.fromkeys(s for r in old for s in r if not any(s in n for n in new)):
        wrong += s not in GONE
        print(f"{'ok    ' + s + ': gone on purpose' if s in GONE else 'WRONG ' + s + ': only the old one has it'}")
    return wrong


if __name__ == "__main__":
    if sys.argv[1:] == ["test"]:  # the rule itself, with made-up times
        a, b = [{"x": v, "y": 10 + i} for i, v in enumerate((50, 52, 49, 51, 90, 48, 50, 53))], [{"x": v, "y": 11 + i, "z": 20} for i, v in enumerate((51, 50, 95, 49, 52, 50, 48, 54))]
        sys.exit((verdict(a, b), verdict(a, [{**r, "x": r["x"] + 60} for r in b]), verdict(a, [{**r, "z": 101} for r in b]), verdict(a, [{"x": r["x"]} for r in b])) != (0, 2, 1, 1))
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    # Made anew each time: a cache on GitHub can bring back the folders of a run before, which git doesn't know there.
    shutil.rmtree(f"{ROOT}/tmp/slower", ignore_errors=True)
    subprocess.run(["git", "-C", ROOT, "worktree", "prune"], check=True)
    folders = []
    for commit in sys.argv[1:3]:
        full = subprocess.run(["git", "-C", ROOT, "rev-parse", "--verify", commit + "^{commit}"], capture_output=True, text=True, check=True).stdout.strip()
        folders.append(f"{ROOT}/tmp/slower/{'new' if folders else 'old'}-{full[:7]}")
        subprocess.run(["git", "-C", ROOT, "worktree", "add", "--quiet", "--detach", folders[-1], full], check=True)
    runs = {f: [] for f in folders}
    first = {f: play(f, sys.argv[3]) for f in folders}  # it also fills the caches, so it doesn't count
    if not set(first[folders[0]]) & set(first[folders[1]]):
        sys.exit("the 2 commits have no step in common, so nothing can be compared")
    for i in range(TIMES):
        for f in folders if i % 2 == 0 else folders[::-1]:
            runs[f].append(play(f, sys.argv[3], first[f]))
    wrong = verdict(runs[folders[0]], runs[folders[1]])
    print(f"{wrong} wrong" if wrong else "no step found slower")
    sys.exit(wrong > 0)
