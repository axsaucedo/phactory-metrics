# What each number means

| Number | How it is counted |
|---|---|
| **Commits** | On all branches of all repositories in your folder, by the time they were made. Each once, also if it stands in several copies: the same second and title is the same commit. Merges count. What lies in a folder that `left_out` in the settings names counts nowhere, and a finished day keeps what it had |
| **On main** | In the strip, the green part of the day: commits written today that are on the main branch here by then, pushed or not, in projects with a repository at GitHub. Of several folders with the same repository the highest counts. Older work that came to main today isn't in it, and the box at the pointer says how much that is. So the green never passes the line |
| **The word** | The last 60 minutes against a 24th of the day's target: On target, Nearly from 80%, Behind, Stopped without a commit. In your hours of rest it is Resting, and the other hours need more |
| **Faster, slower** | Against the 60 minutes before, and the same 60 of yesterday. Under 15% it is "about the same" |
| **Sessions at work** | How many worked at once, on average, by the states in ph's log. The phantom, which leads the others, does not count. A quiet stretch in the log ends no turn, so hours in which the Mac slept in the middle of one are in it, and it is at most so much |
| **Agents at work, now** | All sessions that work at this very moment, without the phantom, as in their average. Those that rest are coordinators and workers without work and without a question to you |
| **Not on main yet** | Today's commits that are not on main by then, by project. Together they are all commits of the strip less those on main. A project without a repository at GitHub has no main that counts, so all of its commits stand there |
| **Wait for you** | Sessions with a question or a request for a permission that came to you, also those that are closed since. What the phantom held back does not count |
| **Cost for each commit** | In the week and the month: what Claude Code used on a day, at Anthropic's list price in dollars, divided by all commits of that day. It isn't what you pay, since a subscription has its own price. Commits by Copilot, Codex and by hand are in it and their cost isn't, so a day with many of them looks cheaper. Subagents, the fast mode and searches in the web are in it, and so is work outside of your folder. Today counts until the last count. A day with under 50 commits has no value, since a few commits with much talk would press all other days to the ground |
| **Cost per commit** | The gauge: the same for today alone, until the last count, which the screen starts every five minutes. Under 50 commits the number stands there without a judgement. Without a sum that holds it says why |
| **Tokens, from cache** | In the box of the pointer, and without Copilot also below the gauge. All tokens that Claude Code used today, in and out, for each commit, and the share of what went in that came from the cache |
| **Copilot, credits a commit** | The credits that Copilot used today, in all its sessions on this Mac with their subagents and summaries, divided by all commits of today until the last count. A credit is a cent. They come from Copilot's own records, of which only times and credits are read |
| **Copilot's month** | The same since the 1st at 0:00 UTC, when GitHub begins anew. What you used on another computer isn't in it. With a line such as `copilot = 7000` in `settings.conf`, the credits that your month has, the share that is used stands beside it. An answer without a number and a record that can't be read are named in the box of the pointer, and the sums are then "at least" so much. What a deleted session had used stays in `data/copilot.json` |
| **Hold** | The dollars that a commit may cost, from `cost` in `settings.conf` |
| **Needed** | The target of an hour divided by what one session usually makes |
| **Work scheduled** | What the accepted work of `ph work` still holds, also past midnight. For each piece its guess without what its session has worked on it already. One without a guess counts as the usual one of its project. One over its guess counts as long as finished pieces that ran over still took, in the middle. The commits are what so many hours of work made in the last 24 hours. Pieces that wait for you are left out |
| **Landed** | What came to `main` or `master`: merges, features and fixes, without papers, tests and chores |
| **Fixes** | Commits whose title begins with `fix` |
| **Somebody worked** | Minutes of the clock with at least one session at work |
| **From a commit to main** | From the time of the commit to the merge that brought it there on the same day. The middle value |
| **A question waited** | From a question or a request for a permission to its answer, whoever gave it. The middle value |
| **Hours of a project** | The hours of its coordinator and of all sessions that it opened. Where nobody is found, the hours are "without a project" |

**Not counted is not zero.** What cannot be read is named, and the word is then "Unknown". If good numbers are there from before, they stay, marked as old with their time and the reason. A day on which commits came and ph saw hardly a session is a gap in the line of the sessions.

**A count of commits says how much moves, not whether it is good.** That is why fixes and the way to main stand beside it.

Each finished day is kept in `data/days`, since history is rewritten and a log does not live for ever. What each day cost is kept in `data/cost.json`, since Claude Code deletes its records after 30 days. The prices stand in `cost.py`. A model without a price is named, and its day has no value until it has one. The same for a record that cannot be read, on all days that are not finished. A count that fails says so on the chart. The reason stands at the head of the report where there is room for it, and always in `data/cost.failed`.
