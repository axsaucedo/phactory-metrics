# What each number means

| Number | How it is counted |
|---|---|
| **Commits** | A commit counts only if it's on the main branch and that is pushed to GitHub. Each once, also if it stands in several repositories: the same second and title is the same commit. Merges count. The day and the hour are those in which it was written, so a push later on fills up an hour that is over |
| **On main, not pushed** | On `main` or `master` of a repository in your folder, and not on the main branch at GitHub |
| **On a side branch** | Pushed: on another branch at GitHub, and on no main branch. Not pushed: on a branch here alone |
| **Apart** | The commits of the repositories in the line `apart` of the settings, such as automatic saves. They are in no other number |
| **GitHub's own number** | What your page at GitHub says of today. It also has a commit once for each repository that holds it, what stands apart, and pull requests, issues, reviews and new repositories. The pointer on "Today so far" says how many of each |
| **The word** | The last 60 minutes against a 24th of the day's target: On target, Nearly from 80%, Behind, Stopped without a commit. In your hours of rest it is Resting, and the other hours need more |
| **Faster, slower** | Against the 60 minutes before, and the same 60 of yesterday. Under 15% it is "about the same" |
| **Sessions at work** | How many worked at once, on average, by the states in ph's log. The phantom, which leads the others, does not count. A quiet stretch in the log ends no turn, so hours in which the Mac slept in the middle of one are in it, and it is at most so much |
| **Wait for you** | Sessions with a question or a request for a permission that came to you, also those that are closed since. What the phantom held back does not count |
| **Needed** | The target of an hour divided by what one session usually makes |
| **Work scheduled** | What the accepted work of `ph work` still holds, also past midnight. For each piece its guess without what its session has worked on it already. One without a guess counts as the usual one of its project. One over its guess counts as long as finished pieces that ran over still took, in the middle. The commits are what so many hours of work made in the last 24 hours. Pieces that wait for you are left out |
| **Landed** | What came to `main` or `master` here, pushed or not: merges, features and fixes, without papers, tests and chores |
| **Fixes** | Commits whose title begins with `fix` |
| **Somebody worked** | Minutes of the clock with at least one session at work |
| **From a commit to main** | From the time of the commit to the merge that brought it there on the same day, in the repositories here. The middle value |
| **A question waited** | From a question or a request for a permission to its answer, whoever gave it. The middle value |
| **Hours of a project** | The hours of its coordinator and of all sessions that it opened. Where nobody is found, the hours are "without a project" |

**Not counted is not zero.** What cannot be read is named, and the word is then "Unknown". If good numbers are there from before, they stay, marked as old with their time and the reason. A day on which commits came and ph saw hardly a session is a gap in the line of the sessions.

**A count of commits says how much moves, not whether it is good.** That is why fixes and the way to main stand beside it.

## The 4 places of a commit

Each commit has one place, the first of these that fits: on main and pushed, on main and not pushed, on a side branch and pushed, on a side branch and not pushed. All numbers and curves take the first, and the 3 others stand beside it.

- **Whose commits:** those that GitHub credits to the account in the line `github` of the settings. What another account of yours pushed is "not pushed" here.
- **Which repositories:** your own, and those of others in which the account has commits on the main branch in the last 45 days. A fork doesn't count, as at GitHub. Side branches are read where the account is an administrator.
- **How often:** every 5 minutes at most, and those of others that are new once an hour. If GitHub can't be read, the last numbers stay, and after 15 minutes the screen says from when they are. Each repository is read by itself: as long as one is missing, the screen says that the number isn't complete yet.
- **What was once on the main branch at GitHub stays counted,** also when a history is replaced there.
- **Without the line `github`** the main branches on this Mac are the main number, and the gauge says so.

## The days

Each finished day is kept in `data/days`, since history is rewritten and a log does not live for ever. For 8 days it follows what comes to a main branch later, at GitHub or here.

A day that is counted anew, because the form of its file has changed, keeps its hours of sessions as they were, and every commit, wait and way to main. The files from before GitHub counted lie untouched in `data/days-before-github`.
