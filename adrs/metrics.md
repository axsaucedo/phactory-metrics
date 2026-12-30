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

The pace over the day has the most room, since it shows where the hour stands. The gauge is narrow, and what holds it up is one line. All numbers behind it come at the pointer, and with Enter. The arrows show the same screen for an earlier hour. `2`, `3` and `4` are the reports for a day, a week and a month.

**Not taken:** a page of many numbers without an order. It shows everything and says nothing.

## 2. You set the target

`t` asks for the commits of a day, and for hours of rest. An hour's target is the day's, divided by the hours that count. Nights count, since agents do not sleep. In a rest the screen says "Resting" and does not judge. Half an hour after it, only half an hour's target is needed. A new target holds from then on, and earlier days keep the one they had.

**Not taken:** what is left, divided by the time left. It grows with every slow hour until it means nothing. An hour's target by what is usual at that time would call an empty night normal.

## 3. What holds it up is worked out, not guessed

Commits followed the number of sessions at work closely when it was measured. So the screen names the first of these that is true, and on target it says "Nothing" as soon as somebody works:

| It says | When |
|---|---|
| **Nobody works,** since when | no session at work |
| **Too few sessions at work,** how many are needed, how many wait or have no work | fewer than the target needs |
| **Each session is slow,** with the load of the Mac and the errors | enough sessions, but each makes fewer than usual |
| **Nothing** | on target |

**The limit:** more sessions went with more commits, but that does not prove that they caused them. Why a session is slow the screen cannot say, since nothing records the wait for a build.

## 4. A program of its own, and a screen of the Phactory Floor

It runs alone in any pane, and the Floor opens it as one of its screens: it lends its pane to `now floor`, and has it back when that ends. Backspace goes one step back, and from the first screen to the Floor. The views have numbers and stand at the head, since the letters lead to the other screens of the Floor. It has no foot there: the row of keys that all those screens share comes from the engine. However many screens are open, there is one count a minute. It is not a second plugin, since that would need a second place, a second set of keys and a second switch.

It reads git and ph's log once a minute. There is no server and no database: Grafana would need both, and by itself it knows no git and no waiting. The gauge and the screen are drawn with the 2D engine, and the reports by a charts library of their own.

## 5. The pace as a strip above the Floor

The Floor shows the pace over the day at its very top. `now strip` writes it as plain pixels and a file with the points and their words, and the Floor draws the box of the pointer itself, since starting a program for each move is too slow. It draws at once from the numbers that are there. If they are older than four minutes it counts and draws again, so a call every five minutes always does.

To start git for each repository was nearly all that a count cost. So what git said is kept in `data/logs.json`, and asked again only where a branch, a tag or the settings have changed. A count takes about one second of a core, and nine where all is new.

**Not taken:** two panes. They need two programs that stay, and a window that is high enough for both.

## 6. The main number is what is on the main branch at GitHub

The aim is commits on main. A commit counts only if it's on the main branch and that is pushed to GitHub. The target, the pace, the projects and the reports all take this one number, and beside it stands what isn't there yet: on main and not pushed, and on side branches, pushed or not. The first of the 4 that fits counts, and each commit once.

GitHub's own number of a day is another one. It counts a commit in each repository that holds it, and pull requests, and the automatic saves of notes. So those saves stand apart, and the pointer says what lies between the two numbers.

`github.py` asks GitHub beside the count, so that a slow network never holds up the screen. The list of the repositories by their last push says where something has changed, and only those are read. A hash isn't enough to know a commit again, since histories get rewritten: the second and the title are. What was once there stays known in `data/github.json`.

A finished day has the place of each commit and a short sign for its title. So it can follow GitHub for 8 days without git, and no title is kept in it.

**Not taken:** the branches `origin/main` that git has fetched. They're as old as the last fetch, and what somebody merged at GitHub is missing.

## How it is verified

- **A made-up GitHub** answers the checks: `checks/gh.py` stands in for `gh`, and no check reaches the network. A commit goes from a side branch to main, a history is replaced, and GitHub says nothing.
- **Old days** that are counted anew are compared with what was there: nothing may be missing.
- **Made-up hours with known commits and sessions** give the right word and the right cause, one for each row of both tables, for a rest and for a changed target.
- **Made-up days add up** to their week and month.
- **An earlier hour** is the same as a count for that very second.
- **A source that cannot be read** is named, and the word is then "Unknown", never "Stopped".
- **A count that fails** leaves the last good numbers. They are marked as old, with their time and the reason.
- **The keys** are played for real, in a ph of its own.
- **Each key and each move of the pointer** changes something within 100 ms, also when the work behind it takes long.
