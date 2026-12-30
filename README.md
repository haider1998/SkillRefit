# SkillRefit · Claude skills that learn from your corrections

**Correct Claude once. Your skills remember.**

SkillRefit is a free, open-source Claude Code plugin for self-improving skills. It learns from your corrections while you work. Your next chat, your next project and the next skill update start with what it has learned.

```sh
claude plugin install skillrefit --marketplace https://haider1998.github.io/SkillRefit/marketplace.json
```

Open a new Claude Code session and work as usual. There is nothing to configure. You need Claude Code 2.1.292+ and Python 3.9+. Add `--scope local` for one project only. [Check, update or remove](#install-check-update-remove)

> **Monday, your shop project.** You say “From now on, start in Figma.” Later `pip install` fails, then works through the company proxy.
>
> **Friday, your blog project, new chat.** You say “Build a pricing page.” Claude already has both: start in Figma, use the company proxy.

`python3 bench/keep_demo.py` runs this example without an account. [Watch the film (3:04)](https://haider1998.github.io/SkillRefit/film.html).

[![You work as usual. SkillRefit keeps your rules in a local SQLite file. When the skill runs again, Claude gets your rule and the skill line that differs. The installed skill is only read.](site/architecture.svg)](docs/architecture.md)

## Why not just Claude Code memory?

**Claude remembers your project. SkillRefit personalizes your skills.** Keep both on.

| | Claude Code memory | SkillRefit |
|---|---|---|
| **Keeps** | Notes about one repository | Your rule, linked to the skill |
| **Loads** | An index at session start | When that skill runs, in any project |
| **After a skill update** | No link to skills described in [the docs](https://code.claude.com/docs/en/memory) | Shows Claude your rule and the skill's line on the same subject |

[Compare with claude-mem, claude-reflect and claude-smart ↗](https://haider1998.github.io/SkillRefit/memory-comparison.html#others)

[**Try the interactive demo ↗**](https://haider1998.github.io/SkillRefit/#demo)  ·  [Skill examples](docs/skills.md)  ·  [Setup options](#use-it-in-one-project)  ·  [Research](https://haider1998.github.io/SkillRefit/research.html)  ·  [Results](docs/results.md)  ·  [Feedback](https://github.com/haider1998/SkillRefit/issues/new?template=feedback.md)  ·  [Privacy](docs/usage.md#data-and-recovery)

<!-- sync:release -->

**0.5.0-alpha.7** · Windows, macOS and Linux · Python 3.9+ · Apache 2.0 · Learns with rules first, then Claude Haiku

<!-- /sync:release -->

[![CI](https://github.com/haider1998/SkillRefit/actions/workflows/ci.yml/badge.svg)](https://github.com/haider1998/SkillRefit/actions/workflows/ci.yml)
[![Listed on ClaudePluginHub](https://www.claudepluginhub.com/badge/haider1998-skillrefit-plugins-skillrefit)](https://www.claudepluginhub.com/plugins/haider1998-skillrefit-plugins-skillrefit)

## Install, check, update, remove

| | In your terminal |
|---|---|
| **Before** | `python3 --version` should print 3.9 or newer |
| **Install** | `claude plugin install skillrefit --marketplace https://haider1998.github.io/SkillRefit/marketplace.json` |
| **Update** | `claude plugin update skillrefit@skillrefit` |
| **Remove** | `claude plugin uninstall skillrefit@skillrefit` (your lessons stay on disk) |

**If the update says “GitHub didn't say whether this is still the same repository”,** you installed with the earlier command, `--marketplace haider1998/SkillRefit`. Claude Code cannot yet [update from repositories in the Git format we use](https://github.com/anthropics/claude-code/issues/117873), so the plugin list moved to our website. Your lessons are safe. Switch once, and later updates work:

```sh
claude plugin marketplace remove skillrefit
claude plugin install skillrefit --marketplace https://haider1998.github.io/SkillRefit/marketplace.json
```

Open a new Claude Code session after installing or updating. The first one says “SkillRefit is on” and that it learns with Claude Haiku. Type `/lessons` to see, edit and add what it learned, with how often each lesson was reused. Type `/skillrefit:manage` to check that it runs. For automatic updates, open `/plugin`, choose **Marketplaces**, then **skillrefit**, and turn on auto-update.

**What Claude Code tells you at install.** “A hook reads every prompt you send” is correct: that is how SkillRefit notices “From now on…”. Fixed rules read them on your computer. When those cannot decide, Claude Haiku reads the message through your own Claude account. Every few sessions it also reads your short requests of the last week. To turn Haiku off, ask Claude to “turn off Haiku in SkillRefit”. The hooks never approve, block or rewrite a tool call. [What is stored](docs/usage.md#data-and-recovery).

**If nothing happens**

- *`python3` is missing.* Claude Code reports a hook error such as `Executable not found in $PATH: "python3"`. On a Mac, run `xcode-select --install`. On Linux, use your package manager. On Windows, `python3 --version` must work in the terminal that starts Claude. If you only have `py`, use the [Windows launcher](#or-load-for-individual-sessions).
- *It was installed in an open session.* Start a new one, or run `/reload-plugins`.
- *`/skillrefit:manage` says lessons are off here.* The project was paused or disabled, or it uses a workflow profile.

## See what it learned

Type `/lessons`. A panel opens beside the chat with every lesson, where it came from and how often it was reused.

<img src="docs/images/lessons-panel.png" width="640" alt="The lessons panel in Claude Code. Four lessons are in use, sorted by most reused. The first, Start website designs in Figma, was reused 14 times, 5 this week, in 3 projects. Each lesson has Edit and Forget buttons.">

Search, add, edit or forget lessons, and undo a mistake. *Reused* means Claude was given the lesson again. It does not prove the answer got better. The lessons in the picture are examples. [More about the panel](docs/usage.md#the-lessons-panel)

## See it work in 30 seconds

[![Two matching replies start a local trial. A meeting recap gets the preferred headings. A plain text request gets no reminder.](site/learning.svg)](https://haider1998.github.io/SkillRefit/#demo)

Run the meeting example using the actual hooks with sample replies. No Claude account, API key or pip packages required (Git and Python 3.9+).

```sh
git clone https://github.com/haider1998/SkillRefit.git
cd SkillRefit
python3 bench/demo.py
```

On Windows, use `py -3 bench/demo.py`. The demo runs in a disposable project and ends by undoing the preference.

**Ready to use it in Claude Code?** [Start in one project](#use-it-in-one-project) with the two-command quickstart. Or explore the interactive [Figma workflow](https://haider1998.github.io/SkillRefit/#demo?figma=0) and [proxy recovery](https://haider1998.github.io/SkillRefit/#demo?proxy=0) scenarios, which use optional shared workflow profiles. Run `python3 bench/site_demo.py` to verify all eighteen replay cases.

**Measured on real work:** we replayed published sessions of a software company, on a project we had not looked at. in two runs, 28 of 41 saved lessons were good and 6 were wrong. The version before saved 31 good and 11 wrong of 60. SkillRefit caught 8 and 10 of 24 lessons worth learning. A second careful reader found 9. [Method and limits](docs/results.md#on-real-sessions)

**Measured offline:** 14/14 direct cues recalled, 8/14 paraphrases recalled (up from 2/14), and 0/10 unrelated prompts triggered a reminder in the authored recall suite. A separate follow-up suite recalled 6/11 with 0/11 triggered controls. These are synthetic tests, not live-model performance or cost savings. [Results and reproduction commands](docs/results.md).

## What is stored

Local SQLite storage is unencrypted. Reminders enter Claude’s context. [Review data retention and controls](docs/usage.md#data-and-recovery).

## Skills that improve through everyday work

SkillRefit saves **lessons**: preferences, rules, fixes, pitfalls, recipes and facts. Lessons can capture knowledge from any domain, including engineering, data, design and operations. Supported corrections and verified recoveries can be learned automatically. It takes three steps, cheapest first: fixed rules, then Claude Haiku in the background, then Claude itself if Haiku cannot run. [Measured results](docs/results.md#what-should-be-learned). Public skills are never edited.

Think about the knowledge developers accumulate during normal work: component conventions, testing strategies, deployment prerequisites, integration constraints, migration safeguards and successful troubleshooting approaches. SkillRefit aims to turn that experience into reusable, scoped knowledge instead of leaving it behind in a chat.

| When | What happens |
|---|---|
| You say “From now on…” or “Remember:” | The rule is saved at once for all projects, without the job in the same message. Say “in this project” to limit it. |
| You change your mind | A newer instruction puts the one it clearly contradicts on hold. |
| You say “in this chat only” or “for now” | Nothing is saved. |
| You state a rule in everyday words, or keep asking for the same thing | Claude Haiku decides in the background whether it should last, and for which skill. |
| A failed command works with another option or program | The fix is saved. If it weakens a safeguard (`--force`, `-k`, `sudo`), you are asked first. |
| Claude finds another way round after a failure | Haiku decides whether it is worth keeping. It is used in this project, and everywhere once a second session shows it again. |
| You prefer to approve | Run `python3 ~/.local/share/skillrefit/lessons/cli.py autonomy ask`. |
| A new session starts | Standing and tool lessons load, followed by an index of the rest. |
| A lesson misleads twice | It is put on hold. |

[Start in one project](#use-it-in-one-project) to see learning in a fresh session.

## Your skills update. Your lessons stay.

**People change almost half the skills they reuse, then lose touch with the original.** In a [2026 study of GitHub skills](https://arxiv.org/abs/2607.00911), 1,167 of 2,462 reused skills (47%) were edited locally. When the original changed too, 429 of 689 (62%) drifted apart instead of taking the update.

We replayed 289 published updates of 27 popular skills from Anthropic, Superpowers and Vercel:

| How you customize | What you have to do |
|---|---|
| Edit the installed file | Redo the edit 289 times |
| Fork and merge | 289 merges |
| **SkillRefit** | **Nothing** |

[Method, held-out results and limits](docs/results.md#what-does-each-way-of-customizing-a-skill-cost-you). This measures upkeep, not better answers from Claude.

Public skills keep improving, and a plugin update replaces the old files. Lessons are stored outside every skill, so replacing installed skill files leaves local lessons intact.

| When a skill changes | What SkillRefit does |
|---|---|
| A new version arrives | Keeps applying your lessons, and tells Claude to follow them where the skill says otherwise. |
| The skill has a line on the same subject | Shows Claude both and says to follow your lesson where they differ. |
| The skill now says the same thing | Stops repeating the lesson. It returns if the skill drops the line. |
| You had edited the skill file by hand | Keeps the lines an update dropped as lessons. |
| The skill is renamed or removed | Keeps the lessons and lists the skill as not installed. |

None of this needs you. To look inside, type `/skillrefit:manage` in Claude Code. From a [clone](#start-in-one-project) you can also run:

```sh
python3 skillrefit.py lesson skills               # installed skills, lessons, what needs review
python3 skillrefit.py lesson review frontend-design
python3 skillrefit.py lesson review-result ID keep   # or: covered
python3 skillrefit.py lesson adopt my-skill       # keep lines you typed into a skill file
```

[Read the practical skill-update guide](https://haider1998.github.io/SkillRefit/skill-updates.html). A hand edit is recoverable only if SkillRefit saw the skill before you edited it. `python3 bench/skill_update_smoke.py` installs and updates a real plugin in Claude Code to check this flow.

## Beyond one tool and one person

**Other agents.** `lesson sync skill` writes your global lessons as a skill in `~/.agents/skills`. `lesson sync agents-md` adds this project's lessons to `AGENTS.md`. Automatic capture works only in Claude Code.

**Teams.** `lesson export .skillrefit/lessons.json` shares this project's lessons. A teammate runs `lesson import` on that file and approves what they want.

**What to know.**

- Haiku runs through your own Claude account and counts toward your usage. `lesson judge off` stops it. If it cannot run, Claude takes an extra turn instead, at most three per session. Projects that opt into an isolated [workflow profile](docs/usage.md#share-workflows-across-selected-projects) use deterministic profile learning without global lesson hooks. Both are skipped in scripted `claude -p` runs. `SKILLREFIT_REFLECT=off` disables both.
- Lessons are stored locally. Your last ten prompts per session are kept, scrubbed and truncated, for up to seven days to check that a lesson quoted as yours is really yours and to notice requests you repeat.
- Secret scrubbing, contradiction and temporary-request checks are pattern based and work in English, so review your lessons now and then.
- Local cue matching can still miss paraphrases (8 of 14 recalled in the authored `bench/lessons_recall.py` cases, up from 2 of 14). Claude also gets a list of your lessons, up to about 3,000 characters. Beyond that, a local search offers Claude up to 5 of the closest for each message. In [our test](docs/results.md#does-the-right-lesson-come-back), Claude had a right lesson for 20 of 25 everyday requests.
- SkillRefit keeps a local copy of each installed skill's text to detect changes.
- `pause` or `disable` in a project silences its lessons. `SKILLREFIT_OFF=1` silences everything.

## What carries over to a new chat?

| In the first session | In a fresh session in the same project |
|---|---|
| “From now on, for meeting recaps use headings Decisions, Next Steps and Owners.” Claude returns those headings. | “Prepare meeting minutes.” can get the reminder after one verified request. |
| You give a less explicit format request while using one skill. The reply matches. | The same skill on a matching topic can preview it. An ordinary request without a skill generally needs a second independent example for project-wide use. |
| A skill looks in the wrong folder. Claude then edits the same filename in the correct folder. | That skill can get a reminder to check the project tree. With optional path memory, it can get the verified relative location. |
| You choose JSON twice for shipment receipts and the output matches. | A fresh receipt request can get a JSON reminder. An explicit CSV request takes priority. |
| One test runner fails. Switching to the package manager declared in the project succeeds. | A later test request can get a package manager reminder. |

Run `python3 bench/continuity.py` for the offline demo. These features use `--adaptive` in automatic mode. [How evidence, paraphrases and failures work](docs/usage.md#learning-across-chats)

## What can I personalize with Claude Code skills?

<!-- sync:skills -->

| Public skill | Practical workflow | What SkillRefit can suggest |
|---|---|---|
| [frontend-design](https://github.com/anthropics/skills/tree/main/skills/frontend-design) | [Review a checkout screen](https://haider1998.github.io/SkillRefit/skills.html#frontend-design) | Layout, Contrast, Open Questions |
| [internal-comms](https://github.com/anthropics/skills/tree/main/skills/internal-comms) | [Turn meeting notes into actions](https://haider1998.github.io/SkillRefit/skills.html#internal-comms) | Decisions, Next Steps, Owners |
| [xlsx](https://github.com/anthropics/skills/tree/main/skills/xlsx) | [Prepare travel expenses for a spreadsheet](https://haider1998.github.io/SkillRefit/skills.html#xlsx) | Date, Vendor, Amount |
| [pptx](https://github.com/anthropics/skills/tree/main/skills/pptx) | [Plan a leadership slide deck](https://haider1998.github.io/SkillRefit/skills.html#pptx) | Problem, Evidence, Ask |
| [pdf](https://github.com/anthropics/skills/tree/main/skills/pdf) | [Extract a supplier invoice from a PDF](https://haider1998.github.io/SkillRefit/skills.html#pdf) | supplierName, currency, totalDue |
| [webapp-testing](https://github.com/anthropics/skills/tree/main/skills/webapp-testing) | [Hand off a browser regression](https://haider1998.github.io/SkillRefit/skills.html#webapp-testing) | Reproduction, Expected, Observed |
| [doc-coauthoring](https://github.com/anthropics/skills/tree/main/skills/doc-coauthoring) | [Review a manufacturing procedure](https://haider1998.github.io/SkillRefit/skills.html#doc-coauthoring) | Change, Reason, Risks |
| [skill-creator](https://github.com/anthropics/skills/tree/main/skills/skill-creator) | [Compare two versions of a skill](https://haider1998.github.io/SkillRefit/skills.html#skill-creator) | Baseline, Result, Regressions |

<!-- /sync:skills -->

The [prompt guide](docs/skills.md) pairs real Anthropic skills with sample tasks. Run `python3 bench/skill_guides.py` to replay the prompts and exceptions locally. This checks SkillRefit’s decisions with synthetic replies. It does not install or run third-party skills.

## Use it in one project

Use Git, Python 3.9+ and Claude Code on your computer. Open a disposable or trusted project in your terminal. No third-party skill is required for the first example.

**Before setup:** usage and diagnostics are off for new installations. Existing reporting settings are preserved. When enabled, reports include a random installation ID and activity. Optional diagnostics add version and diagnostic categories. The collector sees your connection IP. Prompts and project data are excluded from reports. Lessons, skill text and scrubbed recent prompt excerpts are stored locally. Relevant reminders enter Claude’s context. [Data controls and retention](docs/usage.md#analytics)

### Start in one project

From the project you want to personalize, clone SkillRefit once (skip the clone if you already have it at this location).

```sh
git clone https://github.com/haider1998/SkillRefit.git ~/SkillRefit
```

For an existing installation or to explicitly turn off reporting across projects, run this before activation. New installations do not report unless you enable it.

```sh
python3 ~/SkillRefit/skillrefit.py analytics off
```

Start Claude with learning enabled.

```sh
python3 ~/SkillRefit/skillrefit.py quickstart
```

On Windows PowerShell, clone to `"$HOME/SkillRefit"` and replace each `python3 ~/SkillRefit/skillrefit.py` with `py -3 "$HOME/SkillRefit/skillrefit.py"`. Quickstart preserves existing project settings. Run it again in the same project to start a fresh session.

### See the first useful lesson

1. In Claude, ask: “From now on, for meeting recaps use headings Decisions, Next Steps and Owners. Draft a recap. We chose blue. Maya will order fabric by Friday.”
2. After Claude replies using those headings, leave the session and start a fresh one using quickstart in the same project. Ask: “Draft meeting minutes. We chose Friday. Sam will book a room.” Look for the three headings without repeating the convention.
3. Ask for a plain-text recap this time. Explicit exceptions should take priority. If Claude did not reuse the preference, report a fictional example via [feedback](https://github.com/haider1998/SkillRefit/issues/new?template=feedback.md).

Help improve the alpha: [share your first-session result](https://github.com/haider1998/SkillRefit/issues/new?template=first-session.md), including failed setup or missed reuse. Use fictional examples only.

Inspect with `python3 ~/SkillRefit/skillrefit.py status` and `python3 ~/SkillRefit/skillrefit.py lesson list`. Use `pause` to suspend learning and recall in the project, or see [removal and retention](docs/usage.md#data-and-recovery). You can also reproduce the reminder and undo with `python3 ~/SkillRefit/bench/demo.py` without a Claude account. The offline demo uses sample replies, so it does not establish live-model success.

### Load automatically in this project

Run once from the clone in a POSIX shell. Replace the example project path. This uses Claude Code’s local installation scope and requires a real `python3` executable on Claude’s PATH.

```sh
refit_root="$PWD"
cd /path/to/your/project
"$refit_root/skillrefit" enable --adaptive --learn-brief
claude plugin marketplace add "$refit_root" --scope local
claude plugin install skillrefit@skillrefit --scope local
claude
```

Next time, just open `claude` in the same project. Lessons stay in the local store until a relevant prompt or skill calls for them. [Windows instructions, removal and optional path memory](docs/usage.md#load-automatically-in-one-project)

### Or load for individual sessions

Use this option if you prefer to avoid a persistent installation. Choose one loading method per session.

**macOS, Linux and WSL**

```sh
refit="$PWD/skillrefit"
cd /path/to/your/project
"$refit" enable --adaptive --learn-brief
"$refit" start
```

**Windows PowerShell**

```powershell
$refit = (Resolve-Path .\skillrefit.py).Path
Set-Location "C:\path\to\your project"
py -3 $refit enable --adaptive --learn-brief
py -3 $refit start
```

With the per-session option, run `start` each time you want the plugin. To keep new suggestions pending for manual review, add `--mode review` to the enable command.

| After the launcher | What happens |
|---|---|
| `status` | See the preferences learned in this project and their IDs |
| `why RULE` | Inspect the evidence behind a decision |
| `undo RULE` or `restore RULE` | Suspend a preference or bring it back |
| `forget RULE` | Remove the preference and its evidence |
| `stats` or `pause` | Check local counters or suspend the plugin |

Replace `RULE` with an ID from `status`. For example, run `"$refit" why brief` or `py -3 $refit why brief`. See [all commands and marketplace setup](docs/usage.md).

## How does this work with Claude Code memory?

**4 of 4 follow-ups got the right context before a lookup.** Native auto memory reached the same result after reading a linked note.

| Scripted Claude Code test | Native memory | With SkillRefit |
|---|---:|---:|
| Meeting headings before lookup | 0/2 | 2/2 |
| Checkout path before lookup | 0/2 | 2/2 |
| Reminders on exceptions | 0/2 | 0/2 |

Five repeats gave the same counts. [See the timing, test design and raw results →](docs/results.md) · [When to use SkillRefit with native memory](https://haider1998.github.io/SkillRefit/memory-comparison.html)

## How does learning stay under control?

- **Local learning.** The original pattern engine uses Python and SQLite with no model calls; lessons use fixed rules first and [Claude Haiku](docs/usage.md#lessons) through your own account when those cannot decide. [Analytics](docs/usage.md#analytics) can send a random installation ID and activity when enabled, plus plugin version and diagnostic categories if separately enabled. Prompts and project data stay out of reports. Saved lessons do contain your instruction sentences and scrubbed commands, stored locally. Adaptive mode saves readable labels and code identifiers outside the project. Reminders enter normal Claude context and can add tokens.
- **Scoped to your work.** The engine can automatically learn output formats and code identifier preferences from English prompts and matching results. The engine can miss paraphrases. Lessons can hold any short instruction. Neither part trains a model or rewrites a public skill.
- **Reversible as tools change.** Conflicting evidence can suspend a rule. Supply paired scores to skip advice for a model that no longer benefits. [Compare four workflows](https://haider1998.github.io/SkillRefit/examples.html) or run `python3 bench/scenarios.py`.

[Website](https://haider1998.github.io/SkillRefit/) · [Short summaries](https://haider1998.github.io/SkillRefit/short-summaries.html) · [Architecture](docs/architecture.md) · [Validation plan](docs/validation.md) · [Contribute](CONTRIBUTING.md) · [Apache 2.0](LICENSE)
