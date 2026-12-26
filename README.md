# SkillRefit · Self-improving AI skills for Claude Code

[Website](https://haider1998.github.io/SkillRefit/) · [Interactive demo](https://haider1998.github.io/SkillRefit/#demo) · [Setup guide](docs/usage.md)

**Stop repeating the same correction.** SkillRefit learns a small set of project preferences from repeated corrections and supplies short reminders when they apply. The public skills you installed stay untouched.

**Experimental alpha** · Python 3.11+ · Local SQLite · No pip install · No extra model calls from the learning engine

## Try it in 30 seconds

```sh
git clone https://github.com/haider1998/SkillRefit.git
cd SkillRefit
python3 bench/demo.py
```

On **Windows** use `py -3 bench/demo.py`. Both demos run offline in disposable projects.

Imagine asking twice, in separate sessions, “For meeting recaps use headings Decisions, Next Steps and Owners.” After two matching replies, try these requests.

| You ask | SkillRefit does |
|---|---|
| Draft our team meeting recap | Suggests your three headings |
| Write this meeting recap as plain text | Respects the exception |
| Write a birthday invitation | Stays silent |

The [interactive short-summary example](https://haider1998.github.io/SkillRefit/#demo) also runs locally with `python3 bench/brief_demo.py`.

## Use it in one project

Use Python 3.11+ and Claude Code CLI. Tested CLI version 2.1.352. Start in the cloned SkillRefit folder.

**Windows PowerShell**

```powershell
$refit = (Resolve-Path .\skillrefit.py).Path
Set-Location "C:\path\to\your project"
py -3 $refit enable --adaptive --learn-brief
py -3 $refit start
```

**macOS, Linux and WSL**

```sh
refit="$PWD/skillrefit"
cd /path/to/your/project
"$refit" enable --adaptive --learn-brief
"$refit" start
```

`start` loads the plugin for one Claude session. Use it each time you want to learn. Check decisions with `"$refit" status` or `py -3 $refit status`. See [setup and privacy](docs/usage.md) for marketplace installation, exceptions and undo.

## What learns automatically?

- **Your own layouts.** With `--adaptive`, repeated requests backed by matching replies can teach headings, CSV or table columns and JSON keys. Try study plans with Topics, Practice and Deadline, or production checks with Batch, Defect and Action.
- **Coding conventions.** Repeated, verified identifier replacements can teach project vocabulary. Existing component and package manager checks remain available.
- **Short summaries.** With `--learn-brief`, two explicit requests and matching short replies can start a trial.

SkillRefit recognizes limited English phrases. It tracks plugins used together and records possible test repairs. It cannot learn arbitrary procedures, guarantee future model behavior or automatically rewrite a skill. Version comparisons use local snapshots and operator-supplied evaluations.

## What stays private?

The engine has no network client, model worker or telemetry. It processes hook data locally and stores typed decisions, counters and opaque identifiers and, in adaptive mode, readable labels and code names outside the repository. It never reads the session transcript. Injected reminders become part of Claude's normal model context and can add tokens. Use `"$refit" pause` to suspend learning and delivery.

[Usage, limitations and data removal](docs/usage.md) · [Test results](docs/results.md) · [Architecture target](docs/architecture.md) · [Comparison protocol](docs/validation.md) · [Contributing](CONTRIBUTING.md) · [Apache 2.0](LICENSE)
