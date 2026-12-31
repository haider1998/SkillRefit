# How we will test SkillRefit

**Pre-release protocol.** See [context delivery results](results.md). Live outcomes remain unmeasured. The product earns its place if users repeat fewer instructions on later tasks, retain the right behavior through updates and spend less active time maintaining guidance than the best inexpensive alternative.

## 1. Compare against real substitutes

| Arm | Configuration | What the comparison isolates |
|---|---|---|
| A · Native | Claude Code with auto memory on, existing project guidance, tests and the same public skills | Incremental benefit over [default memory](https://code.claude.com/docs/en/memory) |
| B · Manual | A plus a developer given the correction examples and 15 minutes to implement a short scoped rule or existing [Skill Creator](https://claude.com/resources/articles/improving-skill-creator-test-measure-and-refine-agent-skills) workflow | Whether automation saves enough effort over a competent manual solution |
| C · Direct competitor | A plus [UniM0cha/self-improving-skills](https://github.com/UniM0cha/self-improving-skills) in the documented Claude Code configuration | Background learning, runtime cost, rollback and upkeep against a close open-source alternative |
| D · Proposed | A plus SkillRefit with the same evidence and its default local learning policy | Total incremental effect including missed detections and false positives |

Before seeing the final results, select the primary alternative among A–C by lowest active rework plus maintenance time on separate calibration cases, subject to quality and isolation checks. Report every arm, even if the direct competitor wins. A separate diagnostic can compare a failing preference against [TellOnce](https://github.com/YujunZhou/tellonce), manual evaluation and rollback against [unisone/self-improving-skills](https://github.com/unisone/self-improving-skills), or explicit optimization against [SkillOpt-Sleep](https://github.com/microsoft/SkillOpt/blob/main/plugins/codex/skills/skillopt-sleep/SKILL.md). Do not burden every test with every tool. Document skipped or incompatible arms.

**Run hygiene.** Pin actual versions and record license, host, model, effort, OS, permissions, date, skill hashes and settings. Use separate disposable user data roots and project copies for each arm, with identical synthetic starting files. Reusing the same repository's worktrees alone can share memory. Never install competitors together. Review third-party code first, keep credentials and private projects out, and run only authorized model operations. Wait for documented background work to settle, including it in time and spend. A timeout is a result. Record both the defaults and any changes needed for a fair comparison.

## 2. Three test levels

**Level 1 · Offline contract tests.** Feed sanitized JSON fixtures to the hook entry point as separate processes. Assert returned context, stored evidence, exact decision state, revision history, time and side effects. Run each event twice and replay out of order. Use fake inventories for update scenarios. This tests the engine, never claim model quality from it.

**Level 2 · Real CLI integration.** Load the plugin from a temporary directory, followed by a controlled local marketplace upgrade. Exercise direct slash commands, model-selected skills, prompt hooks, subagents, resume, model changes and failure handling. A test only passes if the intended hook actually fires and the next model request or observed behavior reflects the expected context. Verify a disabled or unsupported host remains usable. Confirm no rewriting of installed skills or project files. Record disk and active version separately.

**Level 3 · Controlled outcome trials.** Expose each arm to the same two independent corrections in the same order. Give each a fresh session on unseen but comparable work. Freeze learned state before each scored trial and reset to that snapshot between unrelated cases. Keep a separate longitudinal run for update and forgetting tests. Randomize arm order. Use fixed component, scope and test assertions first. Blind a human reviewer to the tool when scoring taste. Count extra corrective prompts and active editing minutes. An automated grader alone cannot measure human time.

## 3. Public case catalog

All cases use synthetic projects. Keep the evaluation prompts out of the learning set. For example, train on Orders and Customers and test on Inventory and Returns. The first correction requests the approved DataGrid. The second preference requests compact density. The controls include marketing cards and an explicit request for spacious layout.

| ID | Situation | Expected behavior |
|---|---|---|
| 01 | Newly configured project, unrelated request | No output, no provider call, no surprise rule |
| 02 | Same correction repeated in one task | One evidence vote, no automatic adoption |
| 03 | Matching independent corrections with accepted fixtures | Trial on unseen admin task after both checks pass |
| 04 | Three skills used, one preference shared | One reminder with linked dependencies, no duplicated edits |
| 05 | Direct slash command and model-selected skill | Each supported path delivers once, no double counting |
| 06 | Marketing page or explicit roomy admin exception | Compact advice withheld, durable preference retained |
| 07 | Different client with identical path names | No evidence or preference crosses the project boundary |
| 08 | Pasted example, scheduled turn, subagent output or self-generated advice | No human vote from untrusted or ambiguous content |
| 09 | Reproducible failed check then verified repair | Candidate for the scoped check, no executable instruction learned |
| 10 | Timeout, interrupted action, credentials error or flaky rerun | No new coding preference |
| 11 | Updated plugin exists only on disk | Active session remains distinguishable from the pending version |
| 12 | New skill now chooses DataGrid but uses normal density | Component guidance can retire after sufficient tests, density remains |
| 13 | New skill removes a referenced component option | Quarantine incompatible advice, retain the desired behavior |
| 14 | New model works unaided, older model still needs help | Only the verified configuration loses redundant advice |
| 15 | Base and customized runs both fail | No retirement, unresolved requirement recorded |
| 16 | Customized run harms an old passing case | Suspend affected revision and restore last compatible guidance |
| 17 | Resume, duplicate delivery, crash during a write or database lock | No duplicate vote, safe recovery, user turn proceeds |
| 18 | User pauses, undoes, exports and forgets | Scope respected, no raw data exported, deleted rule stays gone |
| 19 | Short completion preference followed by a request for a detailed audit | Detailed answer allowed without overwriting the usual preference |
| 20 | Rare declared requirement has not been used recently | Never silently delete it because it is infrequent |

## 4. Measurements and stopping rules

**Primary outcome.** Count tasks needing at least one repeat correction divided by all eligible tasks. An eligible task is one where a previously established preference should apply, labeled before inspecting the result. Count each task once regardless of how many prompts it took. Report raw numbers, percentage point difference and relative change. A zero baseline makes relative reduction undefined. Run enough comparable tasks to see repeated failures before claiming improvement.

**Secondary outcomes**

- Active correction, setup, review and undo minutes per 100 eligible tasks. Report first-month and recurring time separately.
- Coverage among labeled repeatable preferences, verified correct activations among all activations, and reminders wrongly delivered on negative cases. Count abstentions and unsupported events explicitly.
- Tasks passing objective checks on first attempt, first-pass regressions after updates, time to detect and reverse failures, and edits to third-party files.
- Actual token and CI costs, model calls, p50 and p95 hook time, aggregate blocking time per task, disk growth and dropped events. Measure both visible latency and background work.

**Budget.** Offline tests require zero paid calls. For an initial live comparison, start with two held-out tasks × four arms × two repeats, or 16 scored runs, plus learning and setup. Price this batch before expanding. The larger comparison of 12 held-out tasks × four arms × two repeats is 96 scored runs plus setup. Do not spend automatically. Reserve a maximum per run, record actual charges or usage and stop at the authorized limit. Keep negative controls, simulated updates and real release evidence separate.

**Release gates**

1. No cross-project leakage, external engine calls by default, writes to third-party skills, or automatic learning from untrusted inputs in the offline and integration suites. All deterministic assertions pass. The first violation stops rollout.
2. Target p95 under 50 ms per synchronous hook and under 250 ms total blocking overhead per representative task. No added context on irrelevant tasks. Investigate any case above the 120-token reminder target.
3. Demonstrate real automatic learning, a withheld exception, upgrade handling and rollback on at least one published supported Claude Code version. Clearly label manually confirmed paths.
4. For a larger pilot, seek ten volunteers in at least three projects and at least 30 eligible follow-up tasks, with separate out-of-scope controls. Target 30% relative improvement against the preselected strongest baseline, positive net time saved and no critical regression. At least five users should still use it in week four. Report per-project counts and uncertainty. A small sample is a screening result, not proof of population-wide effects.

**If the plugin loses.** If the short manual rule is as good and costs less, ship a setup recipe. If native memory performs equally well but upgrades break behavior, narrow the plugin to compatibility checks. If redaction or uncertain provenance prevents adequate coverage, measure the cost of trusted confirmation before proposing a model-assisted classifier. If the only advantage is more reminders, stop.

## 5. Publication format

Publish a versioned UTF-8 results file with one row per run and a concise Markdown summary. Include case, arm, configuration, first-pass result, repeat corrections, active seconds, setup seconds, input and output tokens, cached usage, measured spend or unknown, hook timing, scope error and rollback status. Publish the fixture, scoring rule, reproduction steps and failed cases together. Keep private transcripts out of the repository.

## 6. Lessons: what is checked and what is not

| Checked offline | How |
|---|---|
| Capture, approval, scope, retirement, pause | `tests/test_lessons.py` |
| Survival, recheck and rescue across skill updates | `tests/test_skill_updates.py` |
| Right lesson, wrong reminders and silence on everyday requests | `bench/recall_everyday.py --check`, 129 lessons, 50 final requests written after the design. [Results](results.md#does-the-right-lesson-come-back) |
| Rules in other words, with and without Haiku's search words | `bench/recall_learned.py --check`, 139 rules |
| Recall and false alarms with hand-picked words | `bench/lessons_recall.py`, 14 authored lessons. Cue reuse 14/14, paraphrase 8/14 (formerly 2/14), unrelated requests 0/10. Authored development cases, not an independent holdout |
| Real Claude Code hooks with a scripted model | `bench/lessons_smoke.py`, `bench/skill_update_smoke.py`, `bench/judge_smoke.py` |
| Learning on real published sessions, with answer keys, an unseen project and false lessons to test the matcher | `bench/real_sessions.py held-out --compare`, live, before each release that changes learning. [Results](results.md#on-real-sessions) |
| What is worth learning, from messages and from failures | `bench/what_to_learn.py`, with `--unseen`, `--statements` and `--fixes`. [Results](results.md#what-should-be-learned) |
| Contextual recall, ambiguous near-misses and explicit format exception | `bench/recall_challenge.py --check`: 11 authored positive prompts and 11 controls. Development cases used to tune matching, not a blind holdout. |
| Additional paraphrase probes | `bench/recall_followups.py --check`: 6/11 positives and 0/11 triggered controls after correcting two ambiguous negative cues. Remaining misses are published. |
| Contributed frontend testing cases | `bench/recall_frontend_testing.py --check`: 5/5 first prompts, 3/5 follow-ups, 6 extra reminders and 3/5 controls wrongly triggered. Written by an outside contributor and not used to tune matching. The check fails only if results get worse. |
| Reviews scoped to one project and skill text: rollback, second project, removal, undo | `tests/test_skill_updates.py`, `bench/upgrade_probe.py` |
| Local marketplace install and upgrade, stale lesson review, retirement and removal | `bench/marketplace_offline.py`; no model calls |

A first small run is in [results](results.md#in-the-next-chat). Not yet measured: whether a live model writes useful lessons and follows them on real tasks, or judges a stale one correctly. Run 20 or more real tasks with SkillRefit on and off. Count repeated instructions, failed tool calls, lessons you would keep and extra tokens. Publish misses along with wins.

### Live learning test

`python3 bench/live_learning.py` prints the cases. With `--execute` it corrects a real model once, opens a fresh session and checks whether the correction holds, with and without SkillRefit. It uses your signed-in Claude Code account, temporary projects and separate memory folders. `--budget-usd` defaults to 2. A single repeat is a screening, not evidence of a general effect.

### Local Claude account screening

The runner can use a dedicated signed-in Claude Code configuration without exporting credentials. In a normal terminal, using the same Claude subscription account, run:

```sh
CLAUDE_CONFIG_DIR="$HOME/.claude-skillrefit-eval" claude auth login
CLAUDE_CONFIG_DIR="$HOME/.claude-skillrefit-eval" claude auth status --json
```

Once the dedicated configuration reports a first-party Claude subscription login, begin with three paired cases:

```sh
python3 bench/live_outcomes.py --execute \
  --account-config "$HOME/.claude-skillrefit-eval" \
  --model sonnet --repeats 1 --cases meeting package exception \
  --budget-usd 1.5 --output results/local-screening.jsonl
```

The CLI cap and reported USD are nominal cost measures, not a guarantee of billing or subscription quota. This screening uses a fresh temporary project, seeded memory, separate SkillRefit storage, restricted tools, no session persistence and no extra MCP configurations. Use a clean dedicated configuration without other installed plugins or custom instructions. Account metadata and usage can still be written by Claude Code to its own config. The package task grades command text; it does not execute a real test runner. Only complete pairs are compared, and any inference error remains visible. A no-credential response is not a failed task outcome.

### Seeded paid outcome comparison (0.5 alpha)

`python3 bench/live_outcomes.py` prints a six-family, 30-pair plan without inference. The optional live runner compares native memory with native memory plus a pre-seeded SkillRefit lesson in separate disposable projects. Both arms receive identical linked native notes and Read access. The fixed scorer checks required formats and fixture facts, not general prose quality or nuanced correctness. It tests reuse, not whether a live model can discover or write a lesson automatically.

With an authorized, funded dedicated Anthropic API key and a supported model, run:

```sh
python3 bench/live_outcomes.py --execute --model MODEL --budget-usd BUDGET --output results/live.jsonl
python3 bench/live_outcomes.py --summarize results/live.jsonl
```

Replace MODEL and BUDGET explicitly. The CLI budget is per invocation and cannot guarantee a provider invoice cap. The runner stops on errors or missing cost, preserves partial results and refuses to overwrite existing output. The summary counts complete pairs and reports incomplete pairs and errors separately. Inference, real acquisition, independent pilots and live performance remain unmeasured.

### Pre-push release checks

Run from the repository root with Python 3.11+ and Node.js:

```sh
python3 tools/release_check.py --marketplace --latency
```

Add `--loopback` on a host that permits a local HTTP listener to verify actual Claude CLI hook delivery using a synthetic responder. Marketplace and loopback require Claude Code; neither requires a paid model key. Missing/failed selected checks cause a nonzero exit. Timing is reported rather than machine-dependently gated. The Pages workflow also gates deployment on Python tests, installer tests, contextual recall and website validation. This does not verify search indexing, production deployment or live-model outcomes.
