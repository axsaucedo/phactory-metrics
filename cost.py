#!/usr/bin/env python3
"""Counts what Claude Code used, in dollars at list price, day by day into data/cost.json, and Copilot's credits into data/copilot.json. report.py and the
screen start it in the background.

  cost.py            count what is new since the last time. The first time it reads 30 days, which takes minutes
  cost.py start      the same in the background. It goes on when the screen that started it ends

Of its records it reads only times, ids, models and numbers of tokens, never what was said. Each answer counts once, also when it stands in
several records. A finished day is kept, since Claude Code deletes old records. Of Copilot's it reads only times and credits.
"""
import datetime, fcntl, json, os, re, subprocess, sys
import count

RECORDS = count.RECORDS
KEPT, FAILED = count.DATA + "/cost.json", count.DATA + "/cost.failed"
FORM, DAYS = 2, 30  # Claude Code keeps its records for 30 days, unless it is told otherwise
# Dollars for a million tokens at Anthropic's list price: new ones, stored for 5 minutes, stored for an hour, read from the cache, written.
OPUS, OLD_OPUS, SONNET, OLD_SONNET, HAIKU = (4, 5, 8, .2, 20), (5, 6.25, 10, .5, 25), (2, 2.5, 4, .1, 10), (3, 3.75, 6, .3, 15), (.1, .125, .2, .01, .5)
PRICES = {"claude-opus-5-6": OPUS, "claude-opus-5-5": OPUS, "claude-sonnet-5-6": SONNET, "claude-sonnet-5-5": SONNET, "claude-sonnet-5": (2, 2.5, 4, .2, 10), "claude-sonnet-4-6": OLD_SONNET, "claude-sonnet-4-5": OLD_SONNET,
          **{f"claude-opus-{v}": OLD_OPUS for v in ("5", "4-8", "4-7", "4-6", "4-5")}, "claude-fable-5-2": (8, 10, 16, .2, 40), "claude-fable-5-1": (10, 12.5, 20, .25, 50), "claude-fable-5": (10, 12.5, 20, 1, 50),
          "claude-haiku-5-5": HAIKU, "claude-haiku-4-5": (1, 1.25, 2, .1, 5)}
SEARCH = .01  # dollars for a search in the web


def price(model, tokens):
    """What one answer cost, or None for a model without a price here."""
    name, fast = re.sub(r"-\d{8}$", "", model.removesuffix(" fast")), model.endswith(" fast")
    p = PRICES.get(name)
    # Haiku costs five times as much where more than 100,000 tokens go in, and the fast mode twice as much.
    more = (5 if p is HAIKU and sum(tokens[:4]) > 100000 else 1) * (2 if fast else 1)
    return p and sum(n * d for n, d in zip(tokens, p)) * more / 1e6 + tokens[5] * SEARCH


def answers(path, start):
    """The answers in one record from a place on, as (id, second, model, tokens and searches), and the place after the last whole line."""
    out = []
    with open(path, "rb") as f:
        f.seek(start)
        for line in f:
            if not line.endswith(b"\n"):  # it is being written
                break
            start += len(line)
            if b'"usage"' not in line or b'"assistant"' not in line:
                continue
            try:
                r = json.loads(line)
                m, at = r["message"], datetime.datetime.fromisoformat(r["timestamp"].replace("Z", "+00:00")).timestamp()
                if r["type"] != "assistant" or m["model"] == "<synthetic>":
                    continue
                u = m["usage"]
                stored, hour = u.get("cache_creation_input_tokens") or 0, (u.get("cache_creation") or {}).get("ephemeral_1h_input_tokens") or 0
                out.append((m["id"], at, m["model"] + (" fast" if u.get("speed") == "fast" else ""), [u.get("input_tokens") or 0, stored - hour, hour, u.get("cache_read_input_tokens") or 0, u.get("output_tokens") or 0,
                            (u.get("server_tool_use") or {}).get("web_search_requests") or 0]))
            except (ValueError, KeyError, TypeError, AttributeError):
                continue
    return out, start


def add(kept, now):
    """Reads what is new and adds it to what was kept."""
    first = count.midnight(count.midnight(now) - (DAYS - 1) * count.DAY + count.HOUR)
    day = lambda t: str(count.midnight(t))
    unread, files = [], {}
    for folder, _, names in os.walk(RECORDS, onerror=lambda e: unread.append(e.filename)):
        for path in (f"{folder}/{n}" for n in names if n.endswith(".jsonl")):
            try:
                s, start = os.stat(path), kept["files"].get(path, 0)
                if s.st_mtime < first:
                    continue
                got, files[path] = ([], start) if s.st_size == start else answers(path, start if start < s.st_size else 0)
            except FileNotFoundError:  # deleted just now
                continue
            except OSError:
                unread.append(path)
                continue
            for i, at, model, tokens in got:
                if i in kept["open"]:  # the same answer again, with more of it written
                    old = kept["open"][i]
                    old[2] = [max(a, b) for a, b in zip(old[2], tokens)]
                elif first <= at and day(at) not in kept["days"]:
                    kept["open"][i] = [int(at), model, tokens]
    # What could not be read is read the next time, from where it was.
    files |= {p: at for p, at in kept["files"].items() if any(p == u or p.startswith(u + "/") for u in unread)}
    sums, unknown, used = {}, {}, {}
    for at, model, tokens in kept["open"].values():
        if at > now or day(at) in kept["days"]:  # written while the records were read, so it counts the next time. Or counted already
            continue
        used[day(at)] = [a + b for a, b in zip(used.get(day(at), [0] * 5), tokens)]
        usd = price(model, tokens)
        if usd is None:
            unknown.setdefault(day(at), set()).add(model)
        else:
            sums[day(at)] = sums.get(day(at), 0) + usd
    end = lambda d: count.midnight(int(d) + count.DAY + count.HOUR)
    # A day is finished an hour after its end, and one with a model without a price stays open until it has one.
    days = {d: round(v, 2) for d, v in sums.items() if now > end(d) + count.HOUR and d not in unknown and not unread} | kept["days"]
    # An answer over midnight has lines on both days, and a copy of it may come later. So its id is kept until the next day is finished too.
    done = lambda d: d in days and str(end(d)) in days or int(d) < first
    return {"form": FORM, "until": now, "files": files, "days": days, "today": {d: round(v, 2) for d, v in sums.items() if d not in days}, "tokens": {d: v for d, v in used.items() if d not in days},
            "unknown": {d: sorted(v) for d, v in unknown.items()}, "unread": len(unread), "open": {i: a for i, a in kept["open"].items() if not done(day(a[0]))}}


QUARTER = 900  # seconds. Each midnight, also that of GitHub, is at the start of one


def uses(path, start):
    """Copilot's credits in one record from a place on, as {quarter of an hour: [credits, answers without a number]}, and the place after the last whole line."""
    used = {}
    with open(path, "rb") as f:
        f.seek(start)
        for line in f:
            if not line.endswith(b"\n"):
                break
            start += len(line)
            if b'"session.usage_record"' not in line and b'"session.compaction_complete"' not in line:
                continue
            try:
                r = json.loads(line)
                # An answer of the session or of its subagents, or a summary of what was said.
                u = {"session.usage_record": lambda d: d["usage"], "session.compaction_complete": lambda d: d["compactionTokensUsed"]}[r["type"]](r["data"])
                if (u.get("provider") or {}).get("kind", "copilot") != "copilot":  # a model that somebody else is paid for
                    continue
                at, nano = datetime.datetime.fromisoformat(r["timestamp"].replace("Z", "+00:00")).timestamp(), (u.get("copilotUsage") or {}).get("totalNanoAiu")
                q = used.setdefault(str(int(at // QUARTER * QUARTER)), [0, 0])
                q[0], q[1] = q[0] + (nano or 0) / 1e9, q[1] + (nano is None)
            except (ValueError, KeyError, TypeError, AttributeError):
                continue
    return used, start


def add_credits(kept, now):
    """Reads what is new in Copilot's records. What a deleted one had used stays."""
    first, files, unread = min(count.month_start(now), count.midnight(now)), {}, 0
    for name in os.listdir(count.COPILOT):
        path, old = f"{count.COPILOT}/{name}/events.jsonl", kept.get(name, {"at": 0, "used": {}})
        try:
            s = os.stat(path)
            if s.st_mtime < first:
                continue
            if s.st_size == old["at"]:
                files[name] = old
                continue
            if s.st_size < old["at"]:  # written anew
                old = {"at": 0, "used": {}}
            used, at = uses(path, old["at"])
        except (FileNotFoundError, NotADirectoryError):
            continue
        except OSError:  # the next time, from where it was
            unread += 1
            continue
        for q, (n, without) in old["used"].items():
            a, b = used.get(q, (0, 0))
            used[q] = [a + n, b + without]
        files[name] = {"at": at, "used": {q: [round(n, 4), b] for q, (n, b) in used.items()}}
    new = {name: f | {"used": {q: u for q, u in f["used"].items() if int(q) >= first}} for name, f in (kept | files).items()}
    return {"until": now, "files": {name: f for name, f in new.items() if name in files or f["used"]}, "unread": unread}


def main():
    os.makedirs(count.DATA, exist_ok=True)
    with open(count.DATA + "/cost.lock", "w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return  # another one counts
        os.nice(15)
        counts = [(claude, FAILED)] + [(copilot, count.DATA + "/copilot.failed")] * os.path.isdir(count.COPILOT)
        wrong = None
        for one, failed in counts:  # one that fails may not stop the other
            try:
                one()
                if os.path.exists(failed):
                    os.remove(failed)
            except Exception as e:  # nobody sees what it prints, so the report says it
                count.save(failed, f"{type(e).__name__}: {e}")
                wrong = wrong or e
        if wrong:
            raise wrong


def claude():
    kept = count.read(KEPT)
    if kept is None and os.path.exists(KEPT):  # its finished days cannot be counted again
        raise OSError("data/cost.json cannot be read, so it is left as it is")
    if not kept or kept["form"] != FORM:
        kept = {"files": {}, "days": (kept or {}).get("days", {}), "open": {}}
    count.save(KEPT, add(kept, count.clock()))


def copilot():
    path = count.DATA + "/copilot.json"
    kept = count.read(path)
    if kept is None and os.path.exists(path):  # a deleted session cannot be counted again
        raise OSError("data/copilot.json cannot be read, so it is left as it is")
    count.save(path, add_credits(kept["files"] if kept else {}, count.clock()))


def start():
    subprocess.Popen([sys.executable, count.HERE + "/cost.py"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)


if __name__ == "__main__":
    start() if sys.argv[1:] == ["start"] else main()
