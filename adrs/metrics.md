# Metrics: how are we doing now?

The sources are in [how others measure](how-others-measure.md).

## 1. NOW comes first, the report behind it

The first screen answers one question: are we on target in this hour, and what holds us up. "This hour" is always the last 60 minutes, since at five past twelve the hour on the clock says nothing. It is compared with the 60 minutes before and with the same 60 of yesterday. A difference under 15% is "about the same", because so few commits vary that much by chance.

| Word | When |
|---|---|
| **On target** | the target or more |
| **Nearly** | from 80% |
| **Behind** | less |
| **Stopped** | no commit in 60 minutes |

At the top stand the two charts of the Floor's strip, the pace and the day adding up. The same code draws both places, and the pointer finds the same words. Below them are three gauges, each against its own goal:

- **Commits** of the last 60 minutes, against the target.
- **Agents at work** at this moment, against as many as the target needs. The average of the last 60 minutes stands below it, since many may have come just now.
- **Cost per commit** today by Claude's list price, against the line `cost` in the settings. Below it Copilot's credits for a commit and its month, and without Copilot the tokens and the share of the input that came from the cache. They share no sum, since a month of credits is bought and the list price isn't what you pay. Under 50 commits it shows the number and does not judge.

What holds it up is one line. Then come the numbers of the day, who waits, the sessions, the projects, what is not on main yet and what landed, as far as there is room. What is not on main goes before what landed. All numbers behind it come at the pointer, and with Enter. The arrows show the same screen for an earlier hour. `2`, `3` and `4` are the reports for a day, a week and a month.

How many stand side by side comes from `BANDS` in `now.js`: 4 fixed widths for the whole screen, and no chart has a width of its own. In the narrow ones all stand below each other, and the two charts, the gauges and the sessions stay. Only a low pane takes something away, what matters least first.

The screen draws the last numbers at once, until its own count is through. On a busy Mac that takes half a minute. Numbers older than 3 minutes say so, and what would be read as one of now isn't drawn from them: no commits, nobody at work and nobody who waits. In the night that was true. The strip has its own limit of 15 minutes, since it is counted every 5, and keeps its curve.

**Not taken:** a page of many numbers without an order. It shows everything and says nothing.

## 2. You set the target

`t` asks for the commits of a day, and for hours of rest. An hour's target is the day's, divided by the hours that count. Nights count, since agents do not sleep. In a rest the screen says "Resting" and does not judge. Half an hour after it, only half an hour's target is needed. A new target holds from then on, and earlier days keep the one they had.

**Not taken:** what is left, divided by the time left. It grows with every slow hour until it means nothing. An hour's target by what is usual at that time would call an empty night normal.

## 3. What holds it up is worked out, not guessed

Commits followed the number of sessions at work closely when it was measured. So the screen names the first of these that is true, and on target it says "Nothing" as soon as somebody works:

| It says | When |
|---|---|
| **Nobody works,** since when | no session at work |
| **Too few agents in the last 60 min,** how many are needed, how many wait or have no work | fewer than the target needs |
| **Each session is slow,** with the load of the Mac and the errors | enough sessions, but each makes fewer than usual |
| **Nothing** | on target |

**The limit:** more sessions went with more commits, but that does not prove that they caused them. Why a session is slow the screen cannot say, since nothing records the wait for a build.

## 4. A program of its own, and a screen of the Phactory Floor

It runs alone in any pane, and the Floor opens it as one of its screens: it lends its pane to `now floor`, and has it back when that ends. Backspace goes one step back, and from the first screen to the Floor. The views have numbers and stand at the head, since the letters lead to the other screens of the Floor. It has no foot there: the row of keys that all those screens share comes from the engine. However many screens are open, there is one count a minute. It is not a second plugin, since that would need a second place, a second set of keys and a second switch.

It reads git and ph's log once a minute. There is no server and no database: Grafana would need both, and by itself it knows no git and no waiting. The gauge and the screen are drawn with the 2D engine, and the reports by a charts library of their own.

## 5. The pace as a strip above the Floor

The Floor shows the pace over the day at its very top. `now strip` writes it as plain pixels and a file with the points and their words, and the Floor draws the box of the pointer itself, since starting a program for each move is too slow. It draws at once from the numbers that are there. If they are older than four minutes it counts and draws again, so a call every five minutes always does.

To start git for each repository was nearly all that a count cost. So what git said is kept in `data/logs.json`, and asked again only where a branch, a tag or the settings have changed. A count takes about one second of a core, and nine where all is new.

Beside the pace stands the day adding up, where the strip is wide enough for both: all commits as a line, those of them on main as the fill, yesterday in grey. The pace says how fast it goes now, and the fill says what is finished. Pushed or not makes no difference, since a push comes only a few times a day.

When a commit came to main is read from the merges in its history. `checks/against_git.py` compares that with git's own list of when the branch moved, and shares no code with the counting. A fast-forward leaves no merge, so its commits count from their own time.

**Not taken:** main by the hour. Work comes to main in batches, so most hours would stand at 0. Nor a commit only once it is pushed, for the same reason.

**Not taken:** two panes. They need two programs that stay, and a window that is high enough for both.

## 6. The cost of a commit is counted in the background

The week and the month show what each commit cost above the commits a day, with a line at the cost to hold. It is 1 number in dollars at list price, since a token read from the cache costs a hundredth of one that is written.

Claude Code's records hold many gigabytes, so `cost.py` reads each only from where it stopped. The report starts it and doesn't wait: it shows what is there, and the open screen draws the new numbers a minute later. The first time takes minutes, and the chart says so.

It counts Copilot's credits too, from the record that each session keeps on this Mac, by quarters of an hour, since GitHub's month begins at 0:00 UTC and a day at your midnight. To ask GitHub would need your login, and its number comes up to 2 hours late.

**Not taken:** all tokens in 1 sum. Nearly all of them are read from the cache, so the cheapest kind would hide the others. Nor counting in each round of `count.py`, since nobody looks at the week all day.

## How it is verified

- **Made-up hours with known commits and sessions** give the right word and the right cause, one for each row of both tables, for a rest and for a changed target.
- **Made-up days add up** to their week and month.
- **An earlier hour** is the same as a count for that very second.
- **Made-up records with known answers** give each day its cost, also where an answer stands in several records or a line is half written.
- **A source that cannot be read** is named, and the word is then "Unknown", never "Stopped".
- **A count that fails** leaves the last good numbers. They are marked as old, with their time and the reason.
- **The keys** are played for real, in a ph of its own.
- **Each key and each move of the pointer** changes something within 100 ms, also when the work behind it takes long. A busy machine makes that longer, so the 100 ms are looked at by hand with `make speed`, and `make slower` judges on GitHub whether a commit is slower than main.
