[![SkillRefit for Claude Code — Stop repeating yourself. Local learning and reversible preferences.](site/skillrefit.svg)](https://haider1998.github.io/SkillRefit/)

# SkillRefit · Self-improving AI skills for Claude Code

**SkillRefit learns as you work.** It picks up project preferences and verified fixes from your everyday chats. A fresh chat can use what worked in the last one, even when Claude fixed a mistake on its own. Your installed skills stay untouched.

[**Try the interactive demo ↗**](https://haider1998.github.io/SkillRefit/#demo)  ·  [Skill examples](docs/skills.md)  ·  [Installation](#use-it-in-one-project)  ·  [Benchmarks](docs/results.md)  ·  [Feedback](https://github.com/haider1998/SkillRefit/issues/new?template=feedback.md)  ·  [Privacy](docs/usage.md#data-and-recovery)

<!-- sync:release -->

**0.4.0-alpha.2** · Windows, macOS and Linux · Python 3.11+ · Apache 2.0 · No extra learning calls

<!-- /sync:release -->

## See it work in 30 seconds

Your team uses the same three headings in two meeting recaps. SkillRefit picks up the pattern and reminds Claude next time.

![Two matching replies start a local trial. A meeting recap gets the preferred headings. A plain text request gets no reminder.](site/learning.svg)

Run the actual hooks with sample replies. No Claude account, API key or pip packages required.

```sh
git clone https://github.com/haider1998/SkillRefit.git
cd SkillRefit
python3 bench/demo.py
```

On Windows, use `py -3 bench/demo.py`. The demo runs in a disposable project and ends by undoing the preference.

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

Start in the cloned SkillRefit folder with Python 3.11+ and the Claude Code CLI installed. Choose a project you trust.

**Analytics is on by default.** SkillRefit reports activation, daily use and diagnostic categories to the project’s Cloudflare collector. To disable reporting across projects before setup, run `python3 skillrefit.py analytics off` from the clone. [What gets sent](docs/usage.md#analytics)

### Start in one command

From a trusted project, run the command below after cloning SkillRefit to your home directory. It starts Claude with automatic learning enabled for a new project. Repeat it to reuse existing settings.

```sh
python3 ~/SkillRefit/skillrefit.py quickstart
```

On Windows PowerShell, use `py -3 "$HOME/SkillRefit/skillrefit.py" quickstart`. To load SkillRefit whenever you run plain `claude`, use the local installation below.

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

Five repeats gave the same counts. [See the timing, test design and raw results →](docs/results.md)

## How does learning stay under control?

- **Local learning.** The learning engine uses Python and SQLite with no model calls. [Analytics](docs/usage.md#analytics) sends a random installation ID, activity, plugin version and diagnostic categories by default. Prompts and project data stay out of reports. Adaptive mode saves readable labels and code identifiers outside the project. Reminders enter normal Claude context and can add tokens.
- **Scoped to your work.** English prompts and matching results can teach output formats and code identifier preferences. The engine can miss paraphrases. It cannot learn arbitrary procedures, train a model or rewrite a public skill.
- **Reversible as tools change.** Conflicting evidence can suspend a rule. Supply paired scores to skip advice for a model that no longer benefits. [Compare four workflows](https://haider1998.github.io/SkillRefit/examples.html) or run `python3 bench/scenarios.py`.

[Website](https://haider1998.github.io/SkillRefit/) · [Short summaries](https://haider1998.github.io/SkillRefit/short-summaries.html) · [Architecture target](docs/architecture.md) · [Validation plan](docs/validation.md) · [Contribute](CONTRIBUTING.md) · [Apache 2.0](LICENSE)
