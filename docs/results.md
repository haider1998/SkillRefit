# SkillRefit 0.4 alpha results

## Does a normal new Claude chat use earlier learning?

The [automatic loading test](../bench/autoload_smoke.py) installed SkillRefit in a disposable project at local scope on Claude Code 2.1.352 on macOS. Each CLI process started with session persistence disabled and no plugin directory flag. A local responder supplied synthetic replies and the SDK host supplied the two test selections. No paid model calls were involved.

| Observation | Result |
|---|---|
| One explicit ongoing request followed by a matching response | A paraphrased request in a fresh process got the heading preference |
| Explicit plain-text exception | No heading reminder |
| Two JSON selections for shipment receipts, each with a matching final reply | A new shipping receipt request got the JSON preference |
| Missing file, then verified edit at a corrected location with path memory enabled | A fresh process got `docs/sample.txt` when the same fixture skill ran. The initial request contained no file reminder |

The [recovery test](../bench/retry_smoke.py) uses real local file operations and fixed tool decisions. The tests measure what reached the model request. They cannot estimate how often a live model will obey a hint, avoid a failure or use fewer tokens. Automatic loading and choice handling were verified with the CLI on macOS. Other platforms use offline hook tests.

## Prior 0.3 alpha results

## Can the next chat use a fix?

**Yes, for a verified file-location recovery.** The original CLI smoke test used Claude Code 2.1.352, a temporary local skill, synthetic tool decisions from a loopback server and a disposable text file. It disables session persistence and makes no paid model calls.

1. Two identical failed reads produced a single hint in the third request. The first two requests had none.
2. In another process, the fixture skill tried the wrong folder, read the correct file and successfully edited it. The plugin recorded one skill-specific repair.
3. In a new process the initial request had no repair advice. The next model request after invoking that skill contained the file-location hint.

An attempted stale-text Edit in this CLI was rejected without a PostToolUseFailure event. That path is covered only by synthetic events when a host reports it. The experiment confirms delivery and isolation for the tested sequence. It cannot measure whether a model would fix a problem unaided, avoid the next error or save developer time.

All 56 local tests passed. [The offline demo](../bench/continuity.py) checks one explicit preference, paraphrased recall, a plain-text exception and an unrelated skill. The 48-session comparison below repeated with the same hit and reminder counts. The latest separate latency sample measured 190.7 ms median and 260.5 ms p95 per four-event task, with a per-hook p95 of 65.1 ms. Both p95 targets were missed. Native filtering skips unrelated successful Bash commands. The new failure hook costs one Python launch for reported failures of monitored tools.

## Prior 0.2 alpha measurements

## Does it add anything to native memory?

**It can bring a linked preference into the first request.** We have no measured improvement in final answers or time saved. If your preferences already fit in Claude's [native memory index](https://code.claude.com/docs/en/memory), use that as the starting point.

We ran [48 synthetic sessions](../bench/memory_compare.py) through Claude Code 2.1.352 on macOS. Both configurations had native memory enabled. Each saw two matching examples for each of four topics, with fixed replies from a local HTTP responder. The real Stop hooks produced four trial rules. We then supplied identical hand-built memory snapshots to both configurations. Each snapshot included a marker that had to appear in the actual outbound request. The plugin used `--adaptive --native-index`.

| Location of the preference | Native alone | Native + SkillRefit | Extra reminders |
|---|---:|---:|---:|
| All labels in MEMORY.md | 4/4 | 4/4 | 0 |
| MEMORY.md links to separate notes | 0/4 | 4/4 | 4 |

A hit means all expected labels appeared somewhere in the first request for an unseen task. The cases cover shipment receipts, release digests, parking permits and service handovers. SkillRefit added **zero reminders on eight control requests** across the two snapshots. Its four reminders totaled 303 bytes. Before the index check it also repeated all four inline preferences. Suppression is optional and only recognizes some inline formats.

The responder cannot choose to read a linked note. A real model could retrieve one before answering. The experiment isolates context delivery and does not measure native memory creation, model compliance, ordering accuracy, false positives outside these cases or comparative answer quality. The live calibration returned an API billing error before inference. Reported usage and spend were zero. No paid comparison results are available. See the [outcome protocol](validation.md).

## Cost and speed

The learning engine uses local Python and SQLite with zero additional inference calls. Claude's plugin details estimated about 31 always-on tokens per session plus about 290 when invoking the optional management skill. Reminders add normal context tokens. Loopback usage is synthetic and cannot estimate API billing.

On this run, Claude's reported duration across 16 scored requests per configuration, including controls, had a median of 26 ms with native memory alone and 133 ms with SkillRefit. This is a small local sample with fixed replies, sequential execution and no remote generation. It excludes CLI startup.

The [latency script](../bench/latency.py) launched four fresh processes per synthetic task, including an unrelated Bash event that the native filter can skip. This separate benchmark uses an approved built-in rule and includes interpreter startup. Across 30 tasks on macOS arm64 with Python 3.14, median total time was 191.9 ms and p95 was 202.0 ms. Aggregate per-hook p95 was 57.0 ms. We met the 250 ms task target and missed the 50 ms hook target. Tool-heavy sessions can take longer.

## Verification

The local suite passed 40 tests, both offline demos and plugin and marketplace validation. All six jobs in the [CI matrix](https://github.com/haider1998/SkillRefit/actions/runs/51876359410) passed on Python 3.11 and 3.14 on Ubuntu, macOS and Windows. It runs Python and synthetic hooks without a Claude installation. Real CLI integration, including a portable copy with an absolute Python path, was exercised on macOS only. Tests for switching models and changing plugin versions use synthetic events and operator scores. Real longitudinal behavior after upgrades remains open.

[Reproduce the checks](../CONTRIBUTING.md)
