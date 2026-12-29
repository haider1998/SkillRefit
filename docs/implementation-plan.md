# SkillRefit implementation plan

[Next release strategy and implementation gates](skillrefit-next.md) · The original MVP backlog follows.

**Start with the hardest uncertainty.** Can the plugin detect enough genuine corrections to help without a second model or repeated user confirmations? Measure that before building a general rule editor or distribution service.

## 1. Alpha status

The [SkillRefit repository](https://github.com/haider1998/SkillRefit) includes a working local alpha. See [usage](usage.md) and [results](results.md) before following this original planning backlog. We combined several proposed modules to reduce startup overhead. Full model comparisons, additional platform support, robust provenance and repeatable timing under load are still open.

## 2. Target layout

This is the proposed layout for the full MVP.

```text
README.md
LICENSE
CONTRIBUTING.md
SECURITY.md
.claude-plugin/marketplace.json
plugins/skillrefit/
  .claude-plugin/plugin.json
  hooks/hooks.json
  skills/manage/SKILL.md
  scripts/hook.py
  scripts/control.py
  skillrefit/
    adapter.py       normalize Claude events and render hook responses
    store.py         transactions, migrations, retention and export
    signals.py       parse bounded evidence and filter duplicates
    decisions.py     pure rules for promotion, suspension and reversal
    scope.py         project, task, exceptions and dependency matching
    checks.py        fixed read-only outcome checks
    inventory.py     version, model and activation state
tests/
  unit/
  fixtures/
  integration/
bench/
  cases/
  runner.py
  score.py
docs/
  architecture.md
  implementation-plan.md
  validation.md
.github/workflows/ci.yml
```

Keep manifests separate from hooks and skills as specified in the [official plugin layout](https://code.claude.com/docs/en/plugins/overview). The user-facing skill explains local management actions. The local control program owns state changes. Never accept raw SQL, shell fragments or executable instructions from a learned rule. Manual controls should work without starting a paid model session.

## 3. Milestones and GitHub issue backlog

Estimates assume one developer on macOS with Python available. They are planning estimates, excluding waiting for real upgrades, external participants and release review. Re-estimate after the first two days.

| Issue | Deliverable | Depends on | Effort | Completion test |
|---|---|---|---:|---|
| 01 | Apache-2.0 project skeleton, synthetic fixtures, CI, plugin manifest | — | 0.5 day | Fresh checkout passes offline tests. No secrets or generated state tracked. |
| 02 | Live capability probe and minimal hook manifest | 01 | 1 day | Exercise a direct slash command, a model-selected skill, a rejected action and a resume. Capture only event types and sanitized IDs. Record actual supported versions. |
| 03 | Project opt-in, SQLite schema, retention and local controls | 01 | 1 day | Concurrent sessions, nested projects, opt-out, deletion and rollback pass. Database lock never blocks a coding turn. |
| 04 | Capture and classify a compact-density correction in observe mode | 02, 03 | 1 day | Repeated independent evidence forms one candidate. A pasted example and a second turn in the same task cannot promote it. |
| 05 | First end-to-end automatic preference and exception | 04 | 1.5 days | A new admin task receives one targeted reminder. A marketing page receives none. Undo and forget work. |
| 06 | Multiple skills, outcome verification and failure recovery | 05 | 2 days | One workflow rule across three skills. A reproducible repair creates a check candidate. Flaky failures, retries and arbitrary commands never become policy. |
| 07 | Upgrade and model compatibility tracking | 05 | 2 days | Simulated releases preserve density, drop verified redundant guidance and handle removed variants. Disk updates and active sessions remain distinct. |
| 08 | Second preference family, reporting and operator controls | 05 | 1 day | Short reports respect explicit detailed requests. A user can see evidence, pause, restore a revision and export without revealing conversation text. |
| 09 | Comparison runner, paired cases, latency and cost instrumentation | 02, 05 | 2 days | Reproducible test matrix, exact outcome definitions, separation of offline and billable runs and a spending stop. |
| 10 | Hardening, packaging and alpha documentation | 06–09 | 2 days | Clean install, update and uninstall rehearsed on supported hosts. Recovery and compatibility limits documented. Publish results only after review. |

**Total estimate — 14 engineering days to an alpha candidate.** The first five days are a separate decision point. They cover issues 01–05. Do not commit to the remaining nine days until the first demonstration is convincing.

### Day-five decision

Show a correction learned on two different tasks, a third task receiving it without manual invocation, a counterexample, and a reversal. Run the same flow with native auto memory enabled alone. Record whether automatic detection worked without the tester labeling every correction. A manual demonstration is useful for debugging but cannot stand in for autonomous learning.

If trustworthy signals cannot be identified, narrow the first release to explicit preferences plus automatic maintenance. If the native setup already achieves the same outcome, prioritize upgrade testing. If neither niche shows incremental value, keep a small public recipe and stop building a larger plugin.

### Local preflight already performed

- The available CLI reported Claude Code 2.1.37. It provides `--plugin-dir`, `plugin validate` and `plugin list --json`. This is older than the documented persistent plugin data and model-switch hook additions. No host was upgraded.
- A temporary dummy plugin passed the local manifest validator even with a fabricated hook event. Validation alone proves neither event support nor runtime delivery. Record an actual event trace on the oldest supported and current stable builds before claiming compatibility.
- On one Apple silicon machine, 50 warm process launches per variant after one initial run parsed a tiny synthetic event and looked up one of 100 synthetic records. Python 3.14 with SQLite measured 35.0 ms median and 39.6 ms p95. Python JSON measured 33.1 and 36.1 ms. Node 24 JSON measured 42.4 and 47.0 ms. Different runtimes and minimal workloads limit the comparison. These are startup probes, not plugin performance. The 50 ms target has little headroom.

## 4. Engineering and distribution

**CI on every change.** Run standard-library unit tests and fixture replays, schema migration and rollback tests, deterministic output checks, and a diagnostic timing report. Use a macOS and Linux matrix with the minimum supported Python and a recent Python. Block merges on data isolation, privacy, reproducibility and known regressions. Treat noisy shared-runner timing as diagnostic until a stable reference is available.

**Explicit live test job.** Use a disposable local project, controlled configuration and synthetic inputs. Execute the [validation protocol](validation.md). Never run paid model tests in response to untrusted pull requests or put secrets into contributed fixture code. Record hardware, host build, model ID, comparison versions, token usage and any missing fields.

**Release track.** First test locally with `claude --plugin-dir ./plugins/skillrefit` once implemented. Then install from a local test marketplace and rehearse an update while the store is populated. Validate the plugin and marketplace separately. Tag the tested commit, document supported hosts, migration, known limitations, uninstall with export, and zero-model-call defaults. Add marketplace installation commands only after they work from a clean environment.

**After release.** Keep a public compatibility table and failure corpus. Invite maintainers to contribute a synthetic task, expected outcome and counterexample for a skill update. Consider an optional model-assisted classifier only after measuring where deterministic coverage falls short. Never silently change users' privacy or spend policy.
