# Working in phactory-metrics

A screen in the terminal that says how coding agents do now, and the reports behind it. `count.py` counts, `cost.py` counts what Claude Code and Copilot used, `now.js` draws, `report.py` makes the reports.

- **Keep it simple.** The simplest thing that works. Python's own library and one script for the engine, no server and no database.
- **Read first.** [adrs/metrics.md](../adrs/metrics.md) says why it is as it is, and [docs/METRICS.md](../docs/METRICS.md) what each number means.
- **Not counted is not zero.** What cannot be read is named. Never show a guess as a number.
- **Of sessions only times, states and names,** never what was said.
- **Only made-up data in the repository:** in checks, pictures and texts. What was counted stands in `data/`, which git ignores. `checks/clean.py` looks for paths, addresses and projects of your own Mac: run it before a commit.
- **An open screen loads `now.js` anew when it changes.** So raise `FORM` in `count.py` and `now.js` together when what is written changes its form, and `DAY_FORM` for the files of the days.
- **Counting runs once a minute, all day.** Measure what a change costs, with many repositories in mind.
- **Never weaken, skip or delete a check to make it pass.** After a change of the look, `make look`, and then look at each picture.
- **Never touch the ph that is in use.** `checks/keys.py` starts one of its own and ends it by its process id.
- **Commit eagerly, in small steps,** with a conventional subject and a body that says why and how it was checked.
- **Writing.** Short plain sentences, present tense, no em-dashes, straight quotes, no hard-wrapped Markdown.

Run everything through `make`: `setup` says what is missing, then `demo`, `run`, `test`, `look`, `film`.

`.github/copilot-instructions.md` is the one real file. `AGENTS.md` and `CLAUDE.md` are symlinks to it.
