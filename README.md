# Phactory Metrics

A screen in the terminal that says how your coding agents do **now**: are the last 60 minutes on target, are they faster than the hour before, and what holds them up. It counts commits from git, and the sessions at work from the log of [phactory](https://github.com/axsaucedo/phactory), a terminal multiplexer for agents.

![The screen with made-up numbers: a gauge with 99 of 125 commits and the word Behind, the pace over the day, the sessions, who waits, and what landed](docs/now.png)

## Start it

You need a Mac with an Apple chip, a terminal that shows pictures such as Ghostty, git, Python 3, and the 2D engine `e2d` from [phantom-engine](https://github.com/axsaucedo/phantom-engine). Build the engine in a folder beside this one, as its front page says. Then, in this folder:

```sh
./now docs/demo.json     # made-up numbers, to look at it
METRICS_WORK=~/code ./now   # your own: the folder that has your repositories
```

The first count takes up to half a minute, and later ones a few seconds, once a minute. In phactory, give it a pane that comes back by itself after a restart:

```sh
ph new -n now -- /bin/sh "$PWD/now"
```

Without phactory the commits and the word are right, and what holds them up is "Unknown".

## The keys

| Key | What it does |
|---|---|
| `t` | sets the commits a day, and hours of rest |
| left, right, Home | an hour back, an hour on, and now |
| Enter | who waits for you, and Enter again goes there |
| `d` `w` `m` | the report for a day, a week, a month. Left and right go to earlier ones, Escape goes back |
| `q` | ends it |

The reports are drawn by `charts`, a program of its own that is not public yet. It is looked for in `$CHARTS`, on the `PATH` and in a folder `terminal-charts` beside this one. Without it the screen works and the reports say what is missing. `./report.py week` prints one as letters.

## What it reads

Of commits the time, the address and the title. Of sessions only times, states and names, never what was said. Nothing leaves your Mac, and there is no server. What it counted stands in `data/`, which git ignores.

Only commits with your own addresses count: those of your git settings, and further ones as lines in `data/me`, such as the one that GitHub gives you for merges. More in [what each number means](docs/METRICS.md).

## Set it

- [settings.conf](settings.conf): the target before you set one with `t`, and what one session usually makes in an hour.
- `data/work`: the folder with your repositories, in place of `METRICS_WORK`.
- `data/names`: a folder and the name to show for it, one pair in a line.

## Work on it

```sh
checks/now.py      # the words, the causes, the target, earlier hours: with made-up repositories
checks/report.py   # the reports: 40 made-up days have to add up
checks/keys.py     # plays the keys in a phactory of its own
checks/clean.py    # no path, address or project of this Mac in what git has
```

`count.py` counts, `now.js` draws, `report.py` makes the reports. [The decisions](.github/adrs/001-factory-metrics/adrs/proposed-adrs.md) say why it is as it is, [how others measure](.github/adrs/001-factory-metrics/research/how-others-measure.md) has the sources, and [STATUS.md](STATUS.md) says where it stands.
