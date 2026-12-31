#!/usr/bin/env python3
"""Counts what Claude Code used, in dollars at list price, day by day into data/cost.json. report.py starts it in the background.

  cost.py            count what is new since the last time. The first time it reads 30 days, which takes minutes

Of its records it reads only times, ids, models and numbers of tokens, never what was said. Each answer counts once, also when it stands in
several records. A finished day is kept, since Claude Code deletes old records.
"""
import datetime, fcntl, json, os, sys, time
import count

RECORDS = os.environ.get("METRICS_CLAUDE", os.path.expanduser("~/.claude/projects"))
KEPT = count.DATA + "/cost.json"
FORM, DAYS = 1, 30  # Claude Code keeps its records for 30 days, unless it is told otherwise
# Dollars for a million tokens at Anthropic's list price: new ones, stored for 5 minutes, stored for an hour, read from the cache, written.
OPUS, SONNET, HAIKU = (4, 5, 8, .2, 20), (2, 2.5, 4, .1, 10), (.1, .125, .2, .01, .5)
PRICES = {"claude-opus-5-6": OPUS, "claude-opus-5-5": OPUS, "claude-sonnet-5-6": SONNET, "claude-sonnet-5-5": SONNET, "claude-fable-5-2": (8, 10, 16, .2, 40),
          "claude-fable-5-1": (10, 12.5, 20, .25, 50), "claude-haiku-5-5": HAIKU, "claude-haiku-4-5": (1, 1.25, 2, .1, 5)}


def price(model, tokens):
    """What one answer cost, or None for a model without a price here."""
    p = next((p for name, p in PRICES.items() if model.startswith(name)), None)
    # This one costs five times as much where more than 100,000 tokens go in.
    more = 5 if p is HAIKU and sum(tokens[:4]) > 100000 else 1
    return p and sum(n * d for n, d in zip(tokens, p)) * more / 1e6


def answers(path, start):
    """The answers in one record from a place on, as (id, second, model, tokens), and the place after the last whole line."""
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
                out.append((m["id"], at, m["model"], [u.get("input_tokens") or 0, stored - hour, hour, u.get("cache_read_input_tokens") or 0, u.get("output_tokens") or 0]))
            except (ValueError, KeyError, TypeError, AttributeError):
                continue
    return out, start


def add(kept, now):
    """Reads what is new and adds it to what was kept."""
    first = count.midnight(count.midnight(now) - (DAYS - 1) * count.DAY + count.HOUR)
    day = lambda t: str(count.midnight(t))
    unread, files = [], {}
    for folder, _, names in os.walk(RECORDS):
        for path in (f"{folder}/{n}" for n in names if n.endswith(".jsonl")):
            try:
                s, start = os.stat(path), kept["files"].get(path, 0)
                if s.st_mtime < first:
                    continue
                got, files[path] = ([], start) if s.st_size == start else answers(path, start if start < s.st_size else 0)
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
    files |= {p: kept["files"][p] for p in unread if p in kept["files"]}
    sums, unknown = {}, {}
    for at, model, tokens in kept["open"].values():
        if at > now:  # written while the records were read, so it counts the next time
            continue
        usd = price(model, tokens)
        if usd is None:
            unknown.setdefault(day(at), set()).add(model)
        else:
            sums[day(at)] = sums.get(day(at), 0) + usd
    # A day is finished an hour after its end, and one with a model without a price stays open until it has one.
    over = {d for d in sums if now > count.midnight(int(d) + count.DAY + count.HOUR) + count.HOUR and d not in unknown and not unread}
    return {"form": FORM, "until": now, "files": files, "days": kept["days"] | {d: round(sums[d], 2) for d in over}, "today": {d: round(v, 2) for d, v in sums.items() if d not in over},
            "unknown": {d: sorted(v) for d, v in unknown.items()}, "unread": len(unread), "open": {i: a for i, a in kept["open"].items() if day(a[0]) not in over}}


def main():
    os.makedirs(count.DATA, exist_ok=True)
    with open(count.DATA + "/cost.lock", "w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return  # another one counts
        os.nice(15)
        kept = count.read(KEPT)
        if not kept or kept.get("form") != FORM:
            kept = {"files": {}, "days": {}, "open": {}}
        count.save(KEPT, add(kept, count.clock()))


if __name__ == "__main__":
    main()
