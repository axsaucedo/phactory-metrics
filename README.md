# phantom-metrics

A screen in the terminal that says how your coding agents do **now**: are the last 60 minutes on target, are they faster than the hour before, and what holds them up. It counts commits from git, and the sessions at work from the log of [phantom-factory](https://github.com/axsaucedo/phantom-factory), a terminal multiplexer for agents.

![The screen with made-up numbers: the gauge, a new target, who waits, three hours back, the numbers at the pointer, and the reports for a day, a week and a month](docs/film.webp)

## What you need

- A Mac with an Apple chip, and a terminal that shows pictures, such as Ghostty. In tmux the screen is only stray characters.
- git and Python 3. Xcode's command line tools have both.
- [phantom-engine](https://github.com/axsaucedo/phantom-engine), the 2D engine that draws the screen, built in a folder beside this one. Its program is called `e2d`. Building it needs [Rust](https://rustup.rs).
- For the reports, [phantom-charts](https://github.com/axsaucedo/phantom-charts), built beside it too. Without it the screen works, and the reports say what is missing.
- phantom-factory, the program `ph`, for the sessions. Without it the commits are right, and so is the word below the gauge, such as "On target" or "Behind", and what holds you up is "Unknown".

## Try it

```sh
git clone https://github.com/axsaucedo/phantom-engine
make -C phantom-engine setup build    # once: fetches the engine's parts, and takes some minutes
git clone https://github.com/axsaucedo/phantom-charts
make -C phantom-charts setup build    # for the reports, keys 2 to 4
git clone https://github.com/axsaucedo/phantom-metrics
cd phantom-metrics
make setup             # says what is there and what is missing. Only what it calls needed stops the screen
make demo              # made-up numbers, and all keys work
make run WORK=~/code   # your own: the folder that has your repositories
```

The first count can take half a minute, and then one a minute takes a few seconds. In ph, give it a pane that comes back by itself after a restart:

```sh
ph new -n now --env METRICS_WORK="$HOME/code" -- /bin/sh "$PWD/now"
```

## The keys

| Key | What it does |
|---|---|
| `t` | sets the commits a day, and hours of rest |
| left, right, Home | an hour back, an hour on, and now |
| Enter | what holds you up and who waits for you, and Enter again goes there |
| `1` `2` `3` `4` | now, and the reports for a day, a week and a month. In a report left and right go to earlier and later ones |
| Backspace | one step back |
| `q` | ends it |

The pointer shows the numbers of what is under it: a moment of the two charts, a gauge, a project, a bar of a report. In a terminal that does not tell the moves of the pointer, a click does. `./report.py week` prints a report into the terminal, and `./report.py week > ~/week.txt` writes it as letters into a file. `day` and `month` work too.

In [phantom-floor](https://github.com/axsaucedo/phantom-floor) it is one of the screens: `s` opens it, and Backspace leads back. The pace of the day can also stand at the very top of the Floor as a strip, which `./now strip 1200 100 tmp/pace` draws, 1200 by 100 pixels, into `tmp/pace.rgba`, with the places of its points in `tmp/pace.json`. It counts anew when the numbers are older than four minutes. Run `make install` once, so that the Floor finds it wherever the two folders lie. That puts a small program, `phantom-metrics`, into `~/.local/bin`, and `make uninstall` takes it away.

## Signs that something holds the work up

`./signs.py` looks once and tells the session `phantom` of ph when runs wait though the Mac has room, too many of them wait or for too long, the processor is full, no piece was finished in 3 hours, a session stands at a question, or Copilot is idle. It asks no model and says nothing without a sign. The start of the file has the limits. Of a hold-up you hear too, by a notification of the Mac: when runs wait too long, or when the guard of [phtop](https://github.com/axsaucedo/phtop) holds them back for want of memory. It comes again every 10 minutes while you can do something, such as close a browser when macOS says that memory is critical and 30% or less is available, and once when it's over. It needs `terminal-notifier`. `./signs.py show` prints what it sees and tells nobody, and `./signs.py rests 8` keeps it quiet about an idle Copilot for 8 hours, as the hours of rest set with `t` do. For that sign the settings need a line `credits = COMMAND`, and the command prints `left` and a number.

To look every 5 minutes: `ph auto add signs --when '*/5 * * * *' --cmd "$PWD/signs.py"`.

## What it reads, and what not

Of commits the time, the address and the title. Of sessions only times, states and names, never what was said. Nothing leaves your Mac. What was counted stands in `data/`, which git ignores.

Only commits with your own addresses count: those of your git settings, and further ones as lines in `data/me`, such as the one that GitHub gives you for merges. [What each number means](docs/METRICS.md) has the rules.

[settings.conf](settings.conf) has the target before you set one, and what one session usually makes in an hour. A `data/settings.conf` with the same lines goes over it. If some of your work also lies in other folders as copies, for example in `mirrors` and `archive`, the line `copies = mirrors archive` names them, and a commit with the same title there counts once. A line such as `left_out = attic` names a folder with old work that no longer counts. `data/work` can hold the folder of your repositories in place of `WORK`, and `data/names` the name to show for a folder, one pair in a line.

## What is missing

- Why a session is slow. The screen says that it is, with the load of the Mac and the errors, but nothing records the wait for a build.
- The cost of Codex and all others, and Copilot's in the week and the month. The screen has Copilot's credits beside Claude's cost.
- Earlier than six days by the hour, and 37 days in the reports.
- Linux. Only a Mac was tried.

## How it is checked

`make test` runs all of it in under a minute, with made-up repositories, sessions and days:

- `checks/now.py`: 109 checks of the words, the causes, what git said before, the target, hours of rest and earlier hours.
- `checks/cost.py`: 65 checks. Made-up records with known answers have to give each day its cost, also where one is copied, cut, deleted or cannot be read, and the reports have to show it without waiting for the count.
- `checks/report.py`: 28 checks. 40 days have to add up to their week and month, and each report is drawn in two sizes.
- `checks/strip.py`: 68 checks of the strip: its size, its points and its fill against its own pixels, and when it counts. 11 are of the whole screen: its head in 20 widths, its charts and gauges in 6, and old numbers.
- `checks/signs.py`: 64 checks. It makes up each sign of `signs.py` and looks what is told, and that nothing is told without one.
- `checks/against_git.py`: 28 checks. The day adding up against plain git and git's own list of when main moved. With `--real` it compares your own last 7 days.
- `checks/keys.py`: 29 checks. It plays the keys in a ph of its own.

`make test-all` runs these and the pictures, up to 4 side by side, and `make lint` runs ruff and shellcheck. Both have to be green before a merge. After a change of `now.js` or `count.py` also `make slower` on GitHub.

`make speed` measures from each key and each move of the pointer to the first change on the screen. More than 100 ms is a fault on a Mac with nothing else to do. `make slower OLD=origin/main NEW=HEAD` tells whether one commit is slower than another, beyond chance: both play on the same machine in turns, for half an hour, so it is made for GitHub's Macs. It doesn't judge the 100 ms of a step that both have. `make look` makes pictures in seven sizes, for the eye. Its lines that begin with `hint` name texts that stand close together, to look at and not as faults. [Why it is as it is](adrs/metrics.md), and [how others measure](adrs/how-others-measure.md).

## License

Apache 2.0, see [LICENSE](LICENSE) and [NOTICE](NOTICE).
