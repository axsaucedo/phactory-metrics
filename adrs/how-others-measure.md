# How others measure software work and agents

Read on the web in December 2026, not tried. The claims and numbers are those of the authors, and several sell what they describe.

## Measures of delivery

- **[DORA](https://dora.dev/guides/dora-metrics/)**, the best known. Five numbers. Speed: the time from a commit to production, how often one deploys, how fast one recovers. Stability: the share of deployments that fail, and that are repairs. It warns against making a number the goal, against one number alone, and against mixing unlike projects. **We take:** the time from a commit to main, and a number for quality beside each for speed.
- **[Apache DevLake](https://devlake.apache.org/docs/Plugins/webhook)**, open source. Collects from many tools and shows the numbers in Grafana. What it does not know is pushed to it: a deployment needs an id, a start, an end and its commits. **We take:** one simple line for anything from outside. **Not:** a server and a database.
- **[LinearB](https://linearb.io/resources/software-factory)**. Counts what was merged less what had to be reworked, and takes the total time apart into stages, since a gain in one is eaten by the queue of the next. **We take:** the stages.

## Measures of agents

- **[Claude Code itself](https://code.claude.com/docs/en/monitoring-usage)** can send sessions, commits, active time, lines, tokens and cost through OpenTelemetry. A ready [Grafana dashboard](https://grafana.com/grafana/dashboards/25255-claude-code-metrics-prometheus/) has large numbers at the top, then lines over time, then activity by hour. **We take:** that order. **Not:** the telemetry. It needs a collector, a database and a change of your settings, and it sees only Claude, where git and ph see all.
- **[Dash0](https://www.dash0.com/docs/dash0/ai-sdlc/insights/measure-productivity)**. Shows how merged changes flow through coding, waiting for review, review and waiting for the merge, and names the worst jam: "Fix the jam, not the average." **We take:** the middle value and the slow tail, and later the jam.
- **[Warp](https://www.warp.dev/articles/metrics-that-prove-ai-coding-agents-are-working)**. Five numbers read together: work that shipped without a person rewriting it, cost for each merged change, defects, how often a person steps in, time from the start of a task. Always against an earlier period. **We take:** each number stands beside an earlier day.
- **[Augment](https://www.augmentcode.com/guides/software-factory-metrics)**. Treats all agents and reviewers as one production unit. Cites a study in which autonomous agents raised commits by 180% and releases by 30%. **We take:** releases beside commits.
- **[Swarmia](https://help.swarmia.com/measure-the-productivity-impact-of-ai-tools/ai-agent-metrics)**. The share of agents' pull requests that merge, their size, and how much a person had to add.
- **[PostHog](https://posthog.com/blog/10k-prs-a-month)**. A team that wrote down its volume, with the share of reverts and of fixes beside it, read from the titles of the changes. It says itself that this shows safety and not quality. **We take:** the share of fixes, which our commit titles already say.
- **[Cursor](https://cursor.com/blog/self-driving-codebases)**. Peaked at about 1,000 commits an hour. The limits it found were locks, the check before every commit, and the disk while hundreds of agents compiled. **We take:** sessions at work and commits on the same hours, so that one sees when more sessions no longer bring more.
- **[GitHub](https://github.github.com/gh-aw/blog/2026-05-26-agent-of-the-day/)** has an agent write a daily report on what its agents shipped, and keeps the numbers to see a decline over weeks. **We take:** each finished day is kept.

## Views in the terminal and on the Mac

- **[agentsview](https://github.com/wesm/agentsview)**. Activity as a heat map, sessions at once, velocity. Reads the transcripts, which we leave alone.
- **[gittop](https://dev.to/ticktockbent/htop-for-your-git-history-53oj)**. The history of one repository in seven tabs, with charts in braille characters and blocks where those do not show. **We take:** that a chart has a plain fallback.
- **[Gas Town](https://github.com/steveyegge/gastown)**. A live feed of what its agents do, with a view of only the stuck ones.

## How a dashboard is made

- **[Grafana's advice](https://grafana.com/docs/grafana/latest/dashboards/build-dashboards/best-practices/)**. Follow a method, and let the order of the rows follow the flow. Colour has a meaning. From each number one gets to the detail.
- **[Prometheus' textfile collector](https://github.com/prometheus/node_exporter#textfile-collector)**. Any script writes a small text file into a folder, and its number is on the dashboard. **We take:** exactly that for metrics of your own.

## How others fill a wall

- **[Geckoboard's teardown](https://www.geckoboard.com/blog/data-visualization-for-tv-dashboards-a-teardown)**. A gauge works for one number with a range and a target. Several of them are noise, since angles are harder to compare than lengths. **We take:** one gauge, and bars for all else.
- **[Klipfolio's advice for large screens](https://www.klipfolio.com/articles/best-practices-large-screen-wallboard-tv-dashboard)**. Keep the gauge small, or it crowds out the rest. Larger letters, equal heights, read in three seconds. **We take:** the gauge has a quarter of a column, and the letters grow with the pane.
- **[Dataplicity: for whom is the wall](https://docs.dataplicity.com/workflows/design-the-wallboard-for-who-walks-past-it)**. What does not change the next act of the one who looks is cut. **We take:** who waits for you comes before all lists.
