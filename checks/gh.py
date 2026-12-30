#!/usr/bin/env python3
"""Stands in for gh in the checks: answers what github.py asks from the made-up GitHub in $HUB, and reaches no network.

  $HUB   {"repos": {"me/one": {"pushed": SEC, "main": [[id, second, title], ...], "sides": {"branch": [...]}}}, "total": N, "other": N}
Each call is a line in $HUB.calls. With $HUB.slow it says nothing for so many seconds, with $HUB.broken it fails.
$HUB.between is a command that runs once, before the answer to a second page: what else happens in the middle of a look.
"""
import json, os, re, subprocess, sys, time

HUB = os.environ["HUB"]
if sys.argv[1:3] == ["auth", "token"]:
    print("made-up-token")
    sys.exit()
with open(HUB + ".calls", "a") as f:
    f.write(" ".join(sys.argv[1:]) + "\n")
if os.path.exists(HUB + ".slow"):
    with open(HUB + ".slow") as f:
        time.sleep(float(f.read()))
if os.path.exists(HUB + ".broken") or os.environ.get("GH_TOKEN") != "made-up-token":
    sys.exit("no way to GitHub")
asked = sys.stdin.read()
if 'after:"' in asked and os.path.exists(HUB + ".between"):
    with open(HUB + ".between") as f:
        between = json.load(f)
    os.remove(HUB + ".between")
    subprocess.run(between, check=True, stdout=subprocess.DEVNULL)
with open(HUB) as f:
    hub = json.load(f)
iso = lambda t: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))
node = lambda c: {"oid": c[0], "authoredDate": iso(c[1]), "committedDate": iso(c[3] if len(c) > 3 else c[1]), "message": c[2] + "\n\nmore words", "author": {"user": {"id": "ME"}}}
newest = lambda cs: sorted(cs, key=lambda c: -(c[3] if len(c) > 3 else c[1]))


def told(name):
    r = hub["repos"][name]
    return {"nameWithOwner": name, "isFork": r.get("fork", False), "viewerPermission": "ADMIN" if name.startswith("me/") else "READ", "pushedAt": iso(r["pushed"]), "defaultBranchRef": {"target": {"oid": newest(r["main"])[0][0]}}}


def answer(name, how):
    r = hub["repos"][name]
    if "nameWithOwner" in how:
        return told(name)
    after = re.search(r'(?:after|before):"(\d+)"', how)
    at = int(after[1]) if after else 0
    if "history(" in how:
        since = re.search(r'since:"([^"]+)"', how)[1]
        cs = [node(c) for c in newest(r["main"])]
        cs = [c for c in cs if c["committedDate"] >= since]
        return {"defaultBranchRef": {"name": "main", "target": {"history": {"totalCount": len(cs), "pageInfo": {"hasNextPage": at + 100 < len(cs), "endCursor": str(at + 100)}, "nodes": cs[at:at + 100]}}}}
    if "refs(" in how:
        return {"defaultBranchRef": {"name": "main"}, "refs": {"pageInfo": {"hasNextPage": False, "endCursor": None}, "nodes": [{"name": b, "target": {"oid": newest(cs)[0][0], "committedDate": node(newest(cs)[0])["committedDate"]}} for b, cs in {"main": r["main"], **r.get("sides", {})}.items()]}}
    branch = json.loads(re.search(r'headRef:("(?:[^"\\]|\\.)*")', how)[1])
    on = {c[0] for c in r["main"]}
    cs = [node(c) for c in reversed(newest(r["sides"][branch])) if c[0] not in on]
    end = len(cs) - at
    return {"defaultBranchRef": {"compare": {"commits": {"pageInfo": {"hasPreviousPage": end > 100, "startCursor": str(at + 100)}, "nodes": cs[max(0, end - 100):end]}}}}


data = {}
if "contributionCalendar" in asked:
    data["viewer"] = {"contributionsCollection": {"contributionCalendar": {"totalContributions": hub.get("total", 0)}, "totalIssueContributions": 0, "totalPullRequestContributions": hub.get("other", 0), "totalPullRequestReviewContributions": 0, "totalRepositoryContributions": 0}}
elif "commitContributionsByRepository" in asked:
    data["viewer"] = {"contributionsCollection": {"commitContributionsByRepository": [{"repository": told(n)} for n in hub["repos"]]}}
elif "viewer{" in asked:
    own = sorted((n for n in hub["repos"] if n.startswith("me/")), key=lambda n: -hub["repos"][n]["pushed"])
    data["viewer"] = {"id": "ME", "repositories": {"pageInfo": {"hasNextPage": False, "endCursor": None}, "nodes": [told(n) for n in own]}}
for part in re.split(r"(?=\b[to]\d+:repository\()", asked)[1:]:
    alias, owner, name = re.match(r'(\w+):repository\(owner:"([^"]+)",name:"([^"]+)"\)', part).groups()
    data[alias] = answer(f"{owner}/{name}", part)
for name in hub.get("silent", []):  # as GitHub does with one that it cannot read just now
    for alias in [a for a, o, n in re.findall(r'(\w+):repository\(owner:"([^"]+)",name:"([^"]+)"\)', asked) if f"{o}/{n}" == name]:
        data[alias] = None
print(json.dumps({"data": data}))
