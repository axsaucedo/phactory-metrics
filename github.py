#!/usr/bin/env python3
"""Asks GitHub which commits of yours are on a main branch and which on a side branch there, and keeps them in data/github.json. Reads only.

  github.py    one look. count.py starts it beside itself, every five minutes at most

A look reads the list of your repositories, and then only those that were pushed since the last one. What was once there stays known. Each repository
is kept as soon as it is read, so a first look of many minutes can be cut and goes on where it was. One that fails is asked again at the next look.
"""
import concurrent.futures, datetime, fcntl, json, os, signal, subprocess, sys, time
import count

FILE = count.DATA + "/github.json"
BACK = 45 * count.DAY  # how far back the first look reads: the days of the reports, and some more
LIMIT = float(os.environ.get("METRICS_LIMIT") or 20)  # seconds for a call
iso = lambda t: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))
second = lambda s: int(datetime.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp())
calls = 0


def gh(*args, say=None, **env):
    """What gh prints. It is ended with all that it started when it takes too long."""
    try:
        p = subprocess.Popen(["gh", *args], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env={**os.environ, **env}, start_new_session=True)
    except OSError:
        raise OSError("the program gh is not there") from None
    try:
        out, wrong = p.communicate(say, timeout=LIMIT)
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        p.wait()
        raise OSError(f"GitHub did not answer in {LIMIT:.0f} seconds") from None
    return p.returncode, out, wrong


def ask(query, token):
    """The answer to a query, and which of its parts could not be read, as {name: why}."""
    global calls
    calls += 1
    code, out, wrong = gh("api", "graphql", "-F", "query=@-", say=query, GH_TOKEN=token)
    try:
        said = json.loads(out)
        errors = {str((e.get("path") or [""])[0]): e.get("type") or "error" for e in said.get("errors") or []}
    except (ValueError, AttributeError):
        said, errors = {}, {}
    if not said.get("data"):
        raise OSError("GitHub cannot be read: " + ((wrong or "no answer").strip().split("\n")[0])[:90])
    return said["data"], errors


def title(message):
    """The title as git tells it: the lines until the first empty one, as one."""
    out = []
    for line in message.strip("\n").split("\n"):
        if not line.strip():
            break
        out.append(line.rstrip())
    return " ".join(out)


REPOSITORY = "nameWithOwner isFork viewerPermission pushedAt defaultBranchRef{target{oid}}"
COMMIT = "oid authoredDate committedDate message"
quoted = json.dumps


def listed(kept, now, token):
    """The repositories that may have changed since the last look, and who you are."""
    since, cursor, out, me = kept.get("at", now - BACK) - count.HOUR, "", {}, None
    hourly = now - kept.get("others_at", 0) >= count.HOUR
    # Of the repositories of others those that had commits of yours are looked at each time, and all of them once an hour.
    known = [n for n, r in kept["repos"].items() if r.get("other") and any(at > now - 8 * count.DAY for at, _ in r["main"] + r["side"])]
    more = " ".join(f"o{i}:repository(owner:{quoted(n.split('/')[0])},name:{quoted(n.split('/')[1])}){{{REPOSITORY}}}" for i, n in enumerate(known))
    while True:
        after = f",after:{quoted(cursor)}" if cursor else ""
        said, _ = ask(f"{{viewer{{id repositories(first:50{after},isFork:false,affiliations:[OWNER],ownerAffiliations:[OWNER],orderBy:{{field:PUSHED_AT,direction:DESC}}){{pageInfo{{hasNextPage endCursor}} nodes{{{REPOSITORY}}}}}}} {more}}}", token)
        me, page = said["viewer"]["id"], said["viewer"]["repositories"]
        out |= {r["nameWithOwner"]: r for r in page["nodes"] if r and r["pushedAt"]}
        out |= {r["nameWithOwner"]: r | {"other": True} for k, r in said.items() if k != "viewer" and r}
        more, cursor = "", page["pageInfo"]["endCursor"]
        if not page["pageInfo"]["hasNextPage"] or second(page["nodes"][-1]["pushedAt"] or iso(0)) < since:
            break
    if hourly:
        said, _ = ask(f'{{viewer{{contributionsCollection(from:"{iso(now - BACK)}",to:"{iso(now)}"){{commitContributionsByRepository(maxRepositories:100){{repository{{{REPOSITORY}}}}}}}}}}}', token)
        out = {r["nameWithOwner"]: r | {"other": True} for c in said["viewer"]["contributionsCollection"]["commitContributionsByRepository"] for r in [c["repository"]] if r} | out
        kept["others_at"] = now
    # GitHub counts no commits of a copy of somebody's repository, and neither does this.
    due = [r for n, r in out.items() if not r["isFork"] and r["defaultBranchRef"] and second(r["pushedAt"]) >= now - BACK and kept["repos"].get(n, {}).get("pushed") != r["pushedAt"]]
    return me, due


def own_number(now, token):
    """GitHub's own number of this day, and what it counts beside commits."""
    # GitHub takes the days of the clock that stands in a commit, so it is asked for the date and not for a moment.
    date = time.strftime("%Y-%m-%d", time.localtime(now))
    said, _ = ask(f'{{viewer{{contributionsCollection(from:"{date}T00:00:00Z",to:"{date}T23:59:59Z"){{contributionCalendar{{totalContributions}} totalIssueContributions totalPullRequestContributions totalPullRequestReviewContributions totalRepositoryContributions}}}}}}', token)
    c = said["viewer"]["contributionsCollection"]
    return {"day": date, "total": c["contributionCalendar"]["totalContributions"], "other": sum(v for k, v in c.items() if k.startswith("total"))}


def look(kept, now, token):
    """Reads what is new into kept, and names there what could not be read. Gives the first thing that went wrong, or an empty text."""
    since, wrong = now - BACK, ""
    me, due = listed(kept, now, token)
    new, before = {}, lambda r: (len(r["main"]), len(r["side"]))
    for r in due:
        n = r["nameWithOwner"]
        old = kept["repos"].setdefault(n, {"pushed": None, "on": {}, "branches": {}, "main": [], "side": []})
        old["other"] = bool(r.get("other"))
        aside = count.is_apart(n.split("/")[1])
        # Side branches are read where you decide about the repository. Those of others hold what is not yours to count yet.
        new[n] = {"pushed": r["pushedAt"], "head": r["defaultBranchRef"]["target"]["oid"][:12], "sides": r["viewerPermission"] == "ADMIN" and not aside, "read": {}, "branches": {}, "size": before(old)}

    def part(task):
        """What to ask for a task: (which, repository, cursor, branch)."""
        which, n, cursor, branch = task
        owner, name = n.split("/")
        after = f",after:{quoted(cursor)}" if cursor else ""
        if which == "main":
            inner = f'defaultBranchRef{{name target{{... on Commit{{history(first:100,since:"{iso(since)}",author:{{id:{quoted(me)}}}{after}){{totalCount pageInfo{{hasNextPage endCursor}} nodes{{{COMMIT}}}}}}}}}}}'
        elif which == "refs":
            inner = f'defaultBranchRef{{name}} refs(first:100,refPrefix:"refs/heads/",orderBy:{{field:TAG_COMMIT_DATE,direction:DESC}}{after}){{pageInfo{{hasNextPage endCursor}} nodes{{name target{{oid ... on Commit{{committedDate}}}}}}}}'
        else:  # what the branch has and the main one has not, the newest first
            inner = f"defaultBranchRef{{compare(headRef:{quoted(branch)}){{commits(last:100{after.replace('after', 'before')}){{pageInfo{{hasPreviousPage startCursor}} nodes{{{COMMIT} author{{user{{id}}}}}}}}}}}}"
        return f"repository(owner:{quoted(owner)},name:{quoted(name)}){{{inner}}}"

    def taken(task, said):
        """Takes the answer to a task, and gives the tasks that follow from it."""
        which, n, _, branch = task
        old, r = kept["repos"][n], new[n]
        if which == "main":
            h = said["defaultBranchRef"]["target"]["history"]
            r["read"] |= {c["oid"][:12]: second(c["committedDate"]) for c in h["nodes"]}
            add(old["main"], [[second(c["authoredDate"]), title(c["message"])] for c in h["nodes"]])
            known = {o: at for o, at in old["on"].items() if at >= since}
            newest = max(known, key=known.get, default=None)
            # A history that only grew is whole as soon as what is known and what is new add up. One that was replaced is read to its end.
            if h["pageInfo"]["hasNextPage"] and not (newest in r["read"] and len(known | r["read"]) == h["totalCount"]):
                return [("main", n, h["pageInfo"]["endCursor"], None)]
            r["on"] = known | r["read"] if h["pageInfo"]["hasNextPage"] else r["read"]
        elif which == "refs":
            main, page, out = said["defaultBranchRef"]["name"], said["refs"], []
            for b in page["nodes"]:
                if b["name"] != main and second(b["target"].get("committedDate") or iso(0)) >= since:
                    r["branches"][b["name"]] = b["target"]["oid"][:12]
                    if old["branches"].get(b["name"]) != b["target"]["oid"][:12]:
                        out.append(("side", n, None, b["name"]))
            if page["pageInfo"]["hasNextPage"] and second(page["nodes"][-1]["target"].get("committedDate") or iso(0)) >= since:
                out.append(("refs", n, page["pageInfo"]["endCursor"], None))
            return out
        elif said["defaultBranchRef"]["compare"]:  # none where the branch has gone meanwhile
            page = said["defaultBranchRef"]["compare"]["commits"]
            add(old["side"], [[second(c["authoredDate"]), title(c["message"])] for c in page["nodes"] if ((c["author"] or {}).get("user") or {}).get("id") == me])
            if page["pageInfo"]["hasPreviousPage"] and second(page["nodes"][0]["committedDate"]) >= since:
                return [("side", n, page["pageInfo"]["startCursor"], branch)]
        return []

    def add(there, more):
        known = {tuple(c) for c in there}
        there += [c for c in more if tuple(c) not in known and not known.add(tuple(c))]

    def several(tasks):
        try:
            return tasks, *ask("{" + " ".join(f"t{i}:{part(t)}" for i, t in enumerate(tasks)) + "}", token), ""
        except OSError as e:
            return tasks, {}, {}, str(e)

    def close(n):
        """Keeps a repository that is read to its end."""
        r, old = new.pop(n), kept["repos"][n]
        if before(old) != r["size"]:
            kept["changed"] = now
        old |= {k: r[k] for k in ("pushed", "on", "branches")}

    todo = [(which, n, None, None) for n in new for which in ("main", "refs") if which == "main" or new[n]["sides"]]
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        number, broken = pool.submit(own_number, now, token), set()
        while todo:
            heavy, light = [t for t in todo if t[0] != "side"], [t for t in todo if t[0] == "side"]
            some = [heavy[i:i + 8] for i in range(0, len(heavy), 8)] + [light[i:i + 20] for i in range(0, len(light), 20)]
            todo = []
            for tasks, said, errors, bad in pool.map(several, some):
                wrong = wrong or bad
                for i, t in enumerate(tasks):
                    if said.get(f"t{i}") and f"t{i}" not in errors:
                        todo += taken(t, said[f"t{i}"])
                    else:
                        broken.add(t[1])
                        wrong = wrong or f"GitHub does not give {t[1]}"
            for n in set(new) - broken - {t[1] for t in todo}:
                close(n)
            if todo:
                count.save(FILE, kept)
        try:
            kept["today"] = number.result()
        except OSError:
            pass  # it only stands beside our own number, and the screen leaves it out
    # What came of the others before they failed counts too, but they stay open.
    if any(before(kept["repos"][n]) != r["size"] for n, r in new.items()):
        kept["changed"] = now
    kept["unread"] = sorted(new)
    return wrong


def main():
    name, now = count.settings().get("github"), count.clock()
    if not name:
        sys.exit("a line github = NAME in settings.conf says whose commits to look for")
    os.makedirs(count.DATA, exist_ok=True)
    with open(count.DATA + "/asking", "w") as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return  # another one is at it
        kept = count.read(FILE) or {"repos": {}}
        if kept.get("account") != name:  # what the other account had there stays known, and all is read anew for this one
            for r in kept["repos"].values():
                r |= {"pushed": None, "on": {}, "branches": {}}
            kept |= {"account": name, "others_at": 0}
        kept["tried"], begin, others = now, time.time(), kept.get("others_at", 0)
        count.save(FILE, kept)
        try:
            code, token, _ = gh("auth", "token", "--user", name)
            if code or not token.strip():
                raise OSError(f"gh has no token for {name}")
            wrong = look(kept, now, token.strip())
            kept["at"] = now
            if not wrong:
                kept.setdefault("whole", now)
        except OSError as e:
            wrong = str(e)
        if wrong:
            kept |= {"failed": wrong, "others_at": others}
        else:
            kept.pop("failed", None)
        kept["cost"] = {"calls": calls, "seconds": round(time.time() - begin, 1)}
        count.save(FILE, kept)


if __name__ == "__main__":
    main()
