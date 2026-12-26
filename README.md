# SkillRefit · Self-improving AI skills for Claude Code

[Website](https://haider1998.github.io/SkillRefit/) · [Interactive demo](https://haider1998.github.io/SkillRefit/#demo) · [Setup guide](docs/usage.md)

**Stop repeating the same correction.** SkillRefit learns a small set of project preferences from repeated corrections and supplies short reminders when they apply. The public skills you installed stay untouched.

**Experimental alpha** · Python 3.11+ · Local SQLite · No pip install · No extra model calls from the learning engine

## Try it in 30 seconds

```sh
git clone https://github.com/haider1998/SkillRefit.git
cd SkillRefit
python3 bench/brief_demo.py
```

Ask twice for a short final summary in separate sessions. After two matching replies, a routine task gets a reminder to keep the report brief. Ask for a detailed explanation and the reminder stays out. The demo runs the real hooks against synthetic events in a temporary project. It needs no Claude account.

For the separate admin table example, run `python3 bench/demo.py`.

| What happens | What SkillRefit does |
|---|---|
| You ask for a compact DataGrid on Orders and Customers | Checks the resulting components against a trusted example |
| You ask for a new admin inventory table | Supplies one reminder for both preferences |
| You build a marketing page | Adds nothing |
| You undo compact density | Keeps the DataGrid preference |

## Use it in one project

From the cloned SkillRefit folder, save the absolute path to the local command. Then switch to the project you want to personalize.

```sh
refit="$PWD/skillrefit"
cd /path/to/your/project
"$refit" enable --learn-brief
"$refit" start
```

`start` takes a plugin version snapshot and launches Claude Code with the plugin for that session. You can also [install from a marketplace](docs/usage.md). Choose one loading method per session.

For a first test that works even on older hosts, run `"$refit" approve brief` in the project before starting. Ask for a routine change, then ask for a detailed explanation. Only the routine request should get the short-report reminder. Inspect with `"$refit" status` and reverse with `"$refit" undo brief`.

## What learns automatically?

- **Admin tables.** Register one trusted example using `"$refit" example src/admin/Orders.tsx`. Matching corrections and edits in two other files and separate sessions can start a trial.
- **npm or pnpm.** Repeated requests must match the project's explicit package manager and compatible lockfiles.
- **Short final reports.** With `--learn-brief`, two explicit requests and matching short replies can start a trial on hosts that provide the final reply to Stop hooks. Otherwise use `approve brief`.

SkillRefit recognizes limited English phrases. It tracks plugins used together and records possible test repairs. It cannot learn arbitrary procedures, guarantee future model behavior or automatically rewrite a skill. Version comparisons use local snapshots and operator-supplied evaluations.

## What stays private?

The engine has no network client, model worker or telemetry. It processes hook data locally and stores typed decisions, counters and opaque identifiers outside the repository. It never reads the session transcript. Injected reminders become part of Claude's normal model context and can add tokens. Use `"$refit" pause` to suspend learning and delivery.

[Usage, limitations and data removal](docs/usage.md) · [Test results](docs/results.md) · [Architecture target](docs/architecture.md) · [Comparison protocol](docs/validation.md) · [Contributing](CONTRIBUTING.md) · [Apache 2.0](LICENSE)
