#!/usr/bin/env python3
"""Whether one commit answers keys and the pointer slower than another, beyond chance. Both play checks/speed.py on the same machine, in turns.

  checks/slower.py OLD NEW    8 times each, which takes about half an hour. Made for GitHub's Macs

A step is slower if the times of NEW rank above those of OLD as they would by chance in less than 5 of 100 whole comparisons: the exact rank test, to one
side, with its limit divided by the number of steps. All steps of a run together are 1 more such step. Steps that only NEW has can't be compared, so they
keep the limit of speed.py, in the middle of their times.
"""
import itertools, os, re, statistics, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TIMES, CHANCE, MOST, NOTHING = 8, 0.05, 100, 2000


def chance(old, new):
    """How often chance alone ranks new as high as it is here or higher."""
    both = sorted(old + new)
    rank = lambda v: both.index(v) + (both.count(v) + 1) / 2
    ranks, here = [rank(v) for v in both], sum(map(rank, new))
    sums = [sum(c) for c in itertools.combinations(ranks, len(new))]
    return sum(s >= here - 1e-9 for s in sums) / len(sums)


def play(folder):
    """The milliseconds of each step. Some have the same name, so they are counted."""
    said = subprocess.run([folder + "/checks/speed.py"], cwd=folder, capture_output=True, text=True)
    got = {}
    for name, ms in re.findall(r"^(?:ok   |WRONG) (.+): (?:(\d+) ms|nothing changed)$", said.stdout, re.M):
        got[name if name not in got else name + ", again"] = int(ms or NOTHING)
    if len(got) < 10:
        sys.exit(f"{folder} did not play:\n{said.stdout[-800:]}{said.stderr[-800:]}")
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
    return wrong


if __name__ == "__main__":
    if sys.argv[1:] == ["test"]:  # the rule itself, with made-up times
        a, b = [{"x": v, "y": 10 + i} for i, v in enumerate((50, 52, 49, 51, 90, 48, 50, 53))], [{"x": v, "y": 11 + i, "z": 20} for i, v in enumerate((51, 50, 95, 49, 52, 50, 48, 54))]
        sys.exit((verdict(a, b), verdict(a, [{**r, "x": r["x"] + 60} for r in b]), verdict(a, [{**r, "z": 101} for r in b])) != (0, 2, 1))
    folders = []
    for commit in sys.argv[1:3]:
        full = subprocess.run(["git", "-C", ROOT, "rev-parse", "--verify", commit + "^{commit}"], capture_output=True, text=True, check=True).stdout.strip()
        folders.append(f"{ROOT}/tmp/slower/{'new' if folders else 'old'}-{full[:7]}")
        if not os.path.exists(folders[-1]):
            subprocess.run(["git", "-C", ROOT, "worktree", "add", "--quiet", "--detach", folders[-1], full], check=True)
    runs = {f: [] for f in folders}
    play(folders[0]), play(folders[1])  # the first of each also fills the caches, so it doesn't count
    for i in range(TIMES):
        for f in folders if i % 2 == 0 else folders[::-1]:
            runs[f].append(play(f))
    wrong = verdict(runs[folders[0]], runs[folders[1]])
    print(f"{wrong} slower" if wrong else "not slower, beyond chance")
    sys.exit(wrong > 0)
