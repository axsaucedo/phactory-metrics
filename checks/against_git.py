#!/usr/bin/env python3
"""Compares the day that adds up with git itself. It shares no code with count.py, and takes nothing from it but the numbers that it checks.

  checks/against_git.py         made-up projects in tmp/against, part of make test-all
  checks/against_git.py --real  your own numbers: those that the strip shows now, at each quarter of an hour, and the end of each of the last 7 days

All commits come from plain git log. What was on main at a moment comes from the list that git itself keeps of when a branch moved here, .git/logs. count.py
goes by the times of the merges and never reads that list.
"""
import collections, concurrent.futures, functools, json, os, shutil, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REAL = "--real" in sys.argv
BOX = ROOT + "/tmp/against"
failed = 0


def check(what, got, want):
    global failed
    failed += got != want
    print(("ok    " if got == want else "WRONG ") + what + ("" if got == want else f": {got!r} and not {want!r}"))


def git(where, *args, **env):
    r = subprocess.run(["git", "-C", where, *args], capture_output=True, env={**os.environ, **env})
    return r.stdout.decode(errors="replace") if r.returncode == 0 else ""


def made_up():
    """Projects whose main moves at known times, by real merges."""
    shutil.rmtree(BOX, ignore_errors=True)
    for d in ("work", "ph", "data"):
        os.makedirs(f"{BOX}/{d}")
    noon = int(time.mktime((2026, 3, 11, 12, 0, 0, 0, 0, -1)))
    n = 0

    def at(t, who="me@example.test"):
        return {"GIT_AUTHOR_DATE": f"{t} +0000", "GIT_COMMITTER_DATE": f"{t} +0000", "GIT_AUTHOR_NAME": "Me", "GIT_COMMITTER_NAME": "Me", "GIT_AUTHOR_EMAIL": who, "GIT_COMMITTER_EMAIL": who}

    def commit(r, t, who="me@example.test"):
        nonlocal n
        n += 1
        git(r, "commit", "-q", "--allow-empty", "-m", f"feat: thing {n}", **at(t, who))

    def project(name, remote=None):
        r = f"{BOX}/work/{name}"
        subprocess.run(["git", "init", "-q", "-b", "main", r], check=True)
        if remote:
            git(r, "remote", "add", "origin", f"https://github.com/me/{remote}.git")
        commit(r, noon - 9 * 86400)
        return r

    def branch(r, name, times, lands=None):
        git(r, "checkout", "-q", "-b", name, "main")
        for t in times:
            commit(r, t)
        git(r, "checkout", "-q", "main")
        if lands:
            git(r, "merge", "-q", "--no-ff", "-m", f"Merge {name} of {os.path.basename(r)}", name, **at(lands))

    h = 3600
    for days in range(7, 0, -1):  # a week before, on 2 projects
        for r, k in (("lighthouse", 3), ("harbour", 2)):
            where = f"{BOX}/work/{r}"
            if not os.path.isdir(where):
                project(r, r)
            branch(where, f"day-{days}", [noon - days * 86400 + i * 700 for i in range(k + days % 3)], noon - days * 86400 + 2 * h)
    light, harbour = f"{BOX}/work/lighthouse", f"{BOX}/work/harbour"
    branch(light, "today", [noon - 4 * h + i * 600 for i in range(5)], noon - 2 * h)        # written and merged today
    branch(light, "late", [noon - 14 * h, noon - 13 * h, noon - 1 * h], noon + 600)         # 2 of yesterday, 1 of today, merged today
    branch(harbour, "open", [noon - 3 * h, noon - 2 * h])                                   # on no main yet
    commit(harbour, noon - 5 * h)                                                           # straight onto main
    commit(harbour, noon - 5 * h + 60, "other@example.test")                                # by a stranger
    branch(project("shed"), "x", [noon - 6 * h], noon - 5 * h)                              # no repository at GitHub
    branch(project("boat-here"), "x", [noon - 6 * h, noon - 5 * h], noon - 4 * h)           # pushed from another folder, by the name in the settings
    os.makedirs(f"{BOX}/work/deep")
    subprocess.run(["git", "clone", "-q", light, f"{BOX}/work/deep/lighthouse"], check=True)  # a clone, which counts the same work no second time
    git(f"{BOX}/work/deep/lighthouse", "remote", "set-url", "origin", "https://github.com/me/lighthouse.git")
    carried = git(light, "log", "-1", "--format=%s", "today").strip()
    for i, name in enumerate(("archive/old", "mirrors/new")):                               # 2 folders of copies: work of the lighthouse a second time, and 1 commit that only they have
        r = project(name)
        for t, title in ((noon - 90 * 60 + i * 60, carried), (noon - 80 * 60 + i * 60, "feat: only in copies")):
            git(r, "commit", "-q", "--allow-empty", "-m", title, **at(t))
    for name, text in {"gitconfig": "[user]\n\temail = me@example.test\n", "settings.conf": "target = 240\nusual = 5\ncopies=mirrors archive\non_github = boat-here:boat\n", "ph/log.jsonl": json.dumps({"t": noon * 1000, "op": "version"}) + "\n",
                       "waits.json": '{"open": [], "past": []}'}.items():
        with open(f"{BOX}/{name}", "w") as f:
            f.write(text)
    os.environ.update({"METRICS_WORK": BOX + "/work", "METRICS_PH": BOX + "/ph", "METRICS_CLAUDE": BOX + "/claude", "METRICS_COPILOT": BOX + "/copilot", "METRICS_DATA": BOX + "/data", "METRICS_SETTINGS": BOX + "/settings.conf", "METRICS_WAITS": BOX + "/waits.json", "GIT_CONFIG_GLOBAL": BOX + "/gitconfig"})
    return noon + 3 * h


def read(path):
    try:
        with open(path) as f:
            return f.read()
    except OSError:
        return ""


now = 0 if REAL else made_up()
DATA = os.environ.get("METRICS_DATA", ROOT + "/data")
drawn = json.loads(read(DATA + "/now.json") or "{}") if REAL else {}
now = now or drawn.get("at") or sys.exit("no numbers yet: run count.py first")  # the moment that the strip shows
work = os.path.expanduser(os.environ.get("METRICS_WORK") or read(DATA + "/work").split("\n")[0])
conf = dict(map(str.strip, l.split("=", 1)) for f in (os.environ.get("METRICS_SETTINGS", ROOT + "/settings.conf"), DATA + "/settings.conf") for l in read(f).split("\n") if "=" in l and l[0] != "#")
named = dict((x + ":" + x).split(":")[:2] for x in conf.get("on_github", "").split())
copies = conf.get("copies", "").split()
mine = {*git(work, "config", "--global", "--get-all", "user.email").split(), *read(DATA + "/me").split()}
midnight = lambda days: int(time.mktime((*time.localtime(now)[:2], time.localtime(now)[2] - days, 0, 0, 0, 0, 0, -1)))
starts = [midnight(i) for i in range(8)]
FAR = midnight(9)

# Every repository below the folder, as docs/METRICS.md says which: none in tmp, worktrees and the like.
skip = [x for n in ("tmp", "node_modules", "target", ".venv", "venv", "deps", "worktrees", "*backup*") for x in ("-name", n, "-o")][:-1]
found = subprocess.run(["find", work, "-type", "d", "(", *skip, ")", "-prune", "-o", "-type", "d", "-name", ".git", "-print", "-prune"], capture_output=True, text=True).stdout.split("\n")
repos = sorted(os.path.dirname(g) for g in found if g)


@functools.cache
def settings(r):
    """The addresses and remotes that a repository names."""
    out = collections.defaultdict(list)
    for l in git(r, "config", "--get-regexp", r"^(user\.email|remote\..*\.url)$").split("\n"):
        out[l.split(" ")[0] if l.startswith("user.email") else "remote"].append(l.partition(" ")[2])
    return out


@functools.cache
def steps(r, branch):
    """The steps of a main branch by their own times, for a project whose list doesn't go back so far."""
    return [l.split(" ") for l in git(r, "log", "--first-parent", f"--since=@{FAR - 30 * 86400}", "--format=%ct %H", branch).split("\n") if l]


@functools.cache
def is_there(r, h):
    return bool(git(r, "cat-file", "-t", h))


@functools.cache
def commits(r, *what):
    """Your commits as (second, title), written since FAR."""
    own = mine | set(settings(r).get("user.email", []))
    rows = (l.split("\t", 2) for l in git(r, "log", "--no-show-signature", f"--since=@{FAR}", "--format=%at%x09%ae%x09%s", *what).split("\n") if l)
    return {(int(a), t) for a, e, t in rows if e in own and FAR <= int(a) <= now}


everywhere, first, main, late = set(), {}, {}, []  # first: the repository that gave a title first
is_copy = lambda r: any(f"/{name}/" in r for name in copies)
with concurrent.futures.ThreadPoolExecutor(4) as four:  # each only waits for git
    list(four.map(lambda r: commits(r, "--all"), repos))
for r in sorted(repos, key=lambda r: (is_copy(r), r)):
    got = commits(r, "--all")
    everywhere |= {c for c in got if first.get(c[1], r) == r} if is_copy(r) else got
    for _, t in got:
        first.setdefault(t, r)

# The projects at GitHub: of all folders with the same one, that which lies highest.
taken = set()
for r in sorted((r for r in repos if not is_copy(r)), key=lambda r: (r.count("/"), len(r), r)):
    urls = [u for u in settings(r)["remote"] if "github.com" in u]
    names = {u.rstrip("/").removesuffix(".git").split("/")[-1].lower() for u in urls} | ({named[os.path.basename(r)].lower()} if os.path.basename(r) in named else set())
    if names and not names & taken:
        branch = "main" if git(r, "rev-parse", "--verify", "-q", "main") else "master"
        moves = []
        for l in read(f"{r}/.git/logs/refs/heads/{branch}").split("\n"):
            if l:
                old, new, *_ = l.split(" ")
                moves.append((int(l.split("\t")[0].split(" ")[-2]), new))
        main[r] = (branch, moves)
    taken |= names


def on_main(r, t):
    """The commits on the main branch of a project at a moment, by git's own list, and whether that list goes back so far."""
    branch, moves = main[r]
    before = [new for when, new in moves if when <= t]
    known = bool(before) and is_there(r, before[-1])
    tip = before[-1] if known else next((h for when, h in steps(r, branch) if int(when) <= t), "")
    return commits(r, tip) if tip else set(), known or not tip


def by_git(start, t):
    """All commits of a day until a moment, those of them on main by then, and older ones that came to main on that day."""
    there, before, unknown = {}, set(), []
    for r in main:
        (a, known), (b, too) = on_main(r, t), on_main(r, start - 1)
        there[r], before = a, before | b
        unknown += [] if known and too else [os.path.basename(r)]
    all_ = set().union(*there.values())
    return [sum(start <= c[0] <= t for c in everywhere), len({c for c in all_ if start <= c[0] <= t}), len({c for c in all_ - before if c[0] < start})], unknown, {os.path.basename(r): len({c for c in v if start <= c[0] <= t}) for r, v in there.items()}


ends = [now, *(s - 1 for s in starts[:7])]
r = subprocess.run([sys.executable, ROOT + "/count.py", "--at", *map(str, ends)], capture_output=True, text=True)
if r.returncode:
    sys.exit(r.stderr)
panel = json.loads(r.stdout)
print(f"{len(repos)} repositories, {len(main)} of them projects at GitHub")
rows = []
for i, t in enumerate(ends):
    s, (want, unknown, by) = panel[i]["sums"], by_git(starts[i], t)
    got, day = [s["all"][-1], s["main"][-1], s["older"]], time.strftime("%a %d %b, %H:%M", time.localtime(t))
    rows.append((day, got, want, unknown, by))
    if not REAL:
        check(f"{day}: all commits, those on main, older ones that came to main", got, want)
        check("  and git's own list knows each project", unknown, [])
        check("  the fill never passes the line", all(m <= a for m, a in zip(s["main"], s["all"])), True)
    else:
        print(f"{day}   all {got[0]:5} and {want[0]:5}   on main {got[1]:5} and {want[1]:5}   older {got[2]:5} and {want[2]:5}" + (f"   not in git's list: {', '.join(unknown)}" if unknown else ""))
s, quarters = drawn.get("sums") or panel[0]["sums"], [*range(starts[0], now + 1, 900), now]
curve = [by_git(starts[0], t)[0] for t in quarters]
if REAL:
    far = [abs(a - c[0]) for a, c in zip(s["all"], curve)], [abs(m - c[1]) for m, c in zip(s["main"], curve)]
    print(f"today's {len(quarters)} points: the line is off by at most {max(far[0])}, the fill by at most {max(far[1])}")
    want = sum(starts[1] <= c[0] < starts[0] for c in everywhere)
    print(f"yesterday whole: {s['yesterday'][-1]} here, {want} in git now")
    print("on main today by git's list: " + ", ".join(f"{p} {n}" for p, n in collections.Counter(rows[0][4]).most_common(12) if n))
else:
    check("the line at each quarter of an hour of today", s["all"], [c[0] for c in curve])
    check("and the fill", s["main"], [c[1] for c in curve])
    check("yesterday at each quarter", s["yesterday"], [sum(starts[1] <= c[0] <= t for c in everywhere) for t in range(starts[1], starts[0] + 1, 900)])
    # By hand: 6 and 2 in lighthouse with their merges, 2 on a branch and 1 straight onto main in harbour, 2 in shed, 3 in boat-here, 1 in the copies. Without the branch, shed and the copies 12 are left.
    check("made up so that each kind is there: today's line, fill and older work", rows[0][1], [17, 12, 2])
    shutil.rmtree(BOX)
    print("all right" if not failed else f"{failed} wrong")
sys.exit(failed > 0)
