# phactory-metrics

A screen in the terminal that says how your coding agents do **now**: are the last 60 minutes on target, are they faster than the hour before, and what holds them up. A commit counts only if it's on the main branch and that is pushed to GitHub. The sessions at work come from the log of [phactory](https://github.com/axsaucedo/phactory), a terminal multiplexer for agents.

![The screen with made-up numbers: the gauge, a new target, who waits, three hours back, the numbers at the pointer, and the reports for a day, a week and a month](docs/film.webp)

## What you need

- A Mac with an Apple chip, and a terminal that shows pictures, such as Ghostty. In tmux the screen is only stray characters.
- git and Python 3. Xcode's command line tools have both.
- [phantom-engine](https://github.com/axsaucedo/phantom-engine), the 2D engine that draws the screen, built in a folder beside this one. Its program is called `e2d`. Building it needs [Rust](https://rustup.rs).
- For the reports, [phantom-charts](https://github.com/axsaucedo/phantom-charts), built beside it too, in a version that knows the second part of a bar. Without it the screen works, and the reports say what is missing.
- [gh](https://cli.github.com) with a login, to count what is at GitHub. Without it the main branches on your Mac count, and the screen says so.
- phactory, for the sessions. Without it the commits are right, and so is the word below the gauge, such as "On target" or "Behind", and what holds you up is "Unknown".

## Try it

```sh
git clone https://github.com/axsaucedo/phantom-engine
make -C phantom-engine setup build    # once: fetches the engine's parts, and takes some minutes
git clone https://github.com/axsaucedo/phantom-charts
make -C phantom-charts setup build    # for the reports, keys 2 to 4
git clone https://github.com/axsaucedo/phactory-metrics
cd phactory-metrics
make setup             # says what is there and what is missing. Only what it calls needed stops the screen
make demo              # made-up numbers, and all keys work
make run WORK=~/code   # your own: the folder that has your repositories
```

The first count can take half a minute, and then one a minute takes a few seconds. In phactory, give it a pane that comes back by itself after a restart:

```sh
ph new -n now --env METRICS_WORK="$HOME/code" -- /bin/sh "$PWD/now"
```

Then say whose commits count, by a file `data/settings.conf`:

```
github = NAME
apart = saves
```

`github` is your account at GitHub, which `gh auth status` has to know. The first look takes some minutes, and then one every five minutes takes a few seconds. `apart` is optional: repositories whose commits are no work, such as automatic saves.

## The keys

| Key | What it does |
|---|---|
| `t` | sets the commits a day, and hours of rest |
| left, right, Home | an hour back, an hour on, and now |
| Enter | what holds you up and who waits for you, and Enter again goes there |
| `1` `2` `3` `4` | now, and the reports for a day, a week and a month. In a report left and right go to earlier and later ones |
| Backspace | one step back |
| `q` | ends it |

The pointer shows the numbers of what is under it: a moment of the pace, the gauge, a project, a bar of a report. In a terminal that does not tell the moves of the pointer, a click does. `./report.py week` prints a report into the terminal, and `./report.py week > ~/week.txt` writes it as letters into a file. `day` and `month` work too.

In [phactory-floor](https://github.com/axsaucedo/phactory-floor) it is one of the screens: `s` opens it, and Backspace leads back. The pace of the day can also stand at the very top of the Floor as a strip, which `./now strip 1200 100 tmp/pace` draws, 1200 by 100 pixels, into `tmp/pace.rgba`, with the places of its points in `tmp/pace.json`. It counts anew when the numbers are older than four minutes. Run `make install` once, so that the Floor finds it wherever the two folders lie. That puts a small program, `phactory-metrics`, into `~/.local/bin`, and `make uninstall` takes it away.

## What it reads, and what not

Of commits the time, the address and the title. Of sessions only times, states and names, never what was said. With a line `github` it asks GitHub through `gh` for the commits of your account and changes nothing there. The token stays with `gh`. Nothing else leaves your Mac. What was counted stands in `data/`, which git ignores.

Beside the number stand the commits that aren't on the main branch at GitHub yet. Of those only the ones with your own addresses are seen: those of your git settings, and further ones as lines in `data/me`, such as the one that GitHub gives you for merges. [What each number means](docs/METRICS.md) has the rules.

[settings.conf](settings.conf) has the target before you set one, and what one session usually makes in an hour. A `data/settings.conf` with the same lines goes over it. If you carry work over to copies, a line such as `copies = mirrors` names their folder, and what has the same title there counts once. `data/work` can hold the folder of your repositories in place of `WORK`, and `data/names` the name to show for a folder, one pair in a line.

## What is missing

- Why a session is slow. The screen says that it is, with the load of the Mac and the errors, but nothing records the wait for a build.
- Cost, and the tokens of the agents.
- Earlier than six days by the hour, and 37 days in the reports.
- Linux. Only a Mac was tried.

## How it is checked

`make test` runs all of it, with made-up repositories, sessions and days:

- `checks/now.py`: 87 checks of the words, the causes, what git said before, the target, hours of rest and earlier hours.
- `checks/github.py`: 39 checks of the 4 places of a commit, with a GitHub that is made up, and of old days that are counted anew.
- `checks/report.py`: 26 checks. 40 days have to add up to their week and month, and each report is drawn in two sizes.
- `checks/strip.py`: 43 checks of the strip: its size, its points against its own pixels, and when it counts.
- `checks/keys.py`: 29 checks. It plays the keys in a phactory of its own, and needs `ph`.

`make test-all` runs these, the pictures and the speed, up to 4 side by side, and `make lint` runs ruff and shellcheck. Both have to be green before a merge.

`make speed` measures from each key and each move of the pointer to the first change on the screen. More than 100 ms is a fault. `make look` makes pictures in six sizes, for the eye. Its lines that begin with `hint` name texts that stand close together, to look at and not as faults. [Why it is as it is](adrs/metrics.md), and [how others measure](adrs/how-others-measure.md).

## License

Apache 2.0, see [LICENSE](LICENSE) and [NOTICE](NOTICE).
