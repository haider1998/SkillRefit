# How SkillRefit works in Claude Code

![You work as usual. SkillRefit keeps your rules in a local SQLite file. When the skill runs again, Claude gets your rule and the skill line that differs. The installed skill is only read.](../site/architecture.svg)

## Current alpha

1. **Observe.** The [plugin hooks](../plugins/skillrefit/hooks/hooks.json) receive session, prompt and tool events. In a project that declares pnpm, a failed npm test followed by a successful pnpm test can establish a recovery.
2. **Store.** SkillRefit keeps local state outside installed skills. Lessons apply to all projects unless you limit them. [Shared profiles](usage.md#share-workflows-across-selected-projects) let selected projects reuse supported workflows. A lesson that Claude infers is used after a second session shows it again.
3. **Recall.** On a matching test request, the plugin can supply the project’s package manager as context. An explicit npm request suppresses that reminder. Claude chooses the final action. Session-start lessons can also load before a prompt.
4. **Compare.** When a skill runs, SkillRefit reads its current text. It drops a rule the skill already states, and otherwise quotes [the skill's line on the same subject](https://haider1998.github.io/SkillRefit/skill-updates.html) next to your rule. Nothing about this is saved, so a rollback needs no repair.

Run `python3 bench/site_demo.py` to exercise the [interactive examples](https://haider1998.github.io/SkillRefit/#demo?tests=0) against the hooks. These cases test context delivery. See [storage and retention](usage.md#data-and-recovery) before enabling a sensitive project.

---

## Original MVP proposal

**Proposed design • 25 December 2026 • Target release v0.1**

This is the target architecture. See [current behavior](usage.md) and [measured alpha results](results.md) for the shipped subset. The alpha uses one user-owned data root, direct CLI controls and version snapshots. Newer optional hooks, generalized skill attribution and autonomous paired replay are future work.

## Product contract

Once a developer enables automatic preferences for one project, SkillRefit should recognize repeated, verifiable corrections, apply the smallest useful reminder in later tasks and remove its own advice when evidence shows it is harmful or redundant. A developer can always inspect and reverse a decision. The plugin never silently edits a third-party skill, shared rule or Claude configuration.

The first supported user is a developer who repeatedly uses several public skills in one repository. The demonstration uses admin tables in a React project. A second example covers short versus detailed completion reports to test that the engine is independent of React.

**Success in one sentence.** On an unseen task the user repeats fewer corrections, pays little extra, and gets the same preferred behavior after an upgrade.

## 1. Scope

| Deliver in v0.1 | Defer until the experiment succeeds |
|---|---|
| Local Claude Code CLI, one user, multiple isolated projects | Cloud sessions, team synchronization, other coding agents |
| Small, typed preference catalog, explicit settings and repeated corrections | Arbitrary natural-language skill generation and fine-tuning |
| Direct and agent-initiated skill evidence on verified hosts | Universal attribution of every model decision |
| Project-local guidance, version tracking, quarantine and reversal | Direct edits to installed plugins, automatic upstream pull requests |
| Local checks plus optional operator-run comparisons | Unattended model replay, paid API operations, hosted dashboard |
| Observe reproducible failures and repairs | Generating or executing new commands from past conversations |

A single skill can demonstrate a manual retrospective. Autonomous observation requires a plugin with command hooks. Keep one visible management skill. The decision engine and its test cases operate without Claude.

## 2. Runtime

```text
Claude Code events
    │
    ▼
short-lived Python hook ── unsupported, unselected or busy ──▶ exit without context
    │
    ├─ normalize project, session, actor and invocation
    ├─ extract allowed facts in memory, discard raw input
    ├─ look up matching rules and current compatibility
    └─ return zero or one short factual reminder
             │
       per-project SQLite
             │
    bounded work on later events
    ├─ correlate outcomes and deduplicate
    ├─ verify candidates, exceptions and conflicts
    ├─ reconcile versions, suspend or restore advice
    └─ record a reversible decision and its reason
             │
    local CLI and /skillrefit:manage
```

**Choice.** Python 3.9+ with the standard library and SQLite, macOS and Linux first. No pip step, resident worker, embeddings, vector search, network service or account. Confirm the interpreter during setup. Use isolated mode and controlled imports from the installed plugin only. Never import code from the project. Validate the runtime choice with full hook timings before locking it in.

The hot path does indexed lookups and bounded parsing. No shelling out to Claude, package scanning or model calls per prompt. Commit small transactions with a short lock timeout. Skip work rather than delaying the host on database contention. Limit maintenance to a small batch on Stop or the next safe event. Idempotent pending work survives interruption. Expensive inventory checks run separately with a timeout. No background timer.

### Hook contracts

Implement against the [hook reference](https://code.claude.com/docs/en/hooks) and [plugin layout](https://code.claude.com/docs/en/plugins/overview). Probe actual events before declaring support.

| Event | Purpose | Limits |
|---|---|---|
| SessionStart including resume | Resolve project and session, load compatibility snapshot and schedule refresh if stale | No history scan. Keep prior session context separate from newly observed evidence. |
| UserPromptSubmit | Recognize a small catalog of correction patterns, explicit task overrides and applicable task scope | Scheduled jobs and agent messages can also trigger this event. Prompt text alone cannot establish human origin. Skip pasted blocks, code, quotes and ambiguous matches. |
| UserPromptExpansion | Identify a direct prompt-type slash invocation and add scoped facts if needed | Direct invocation can bypass the Skill tool. Exclude our own command. No duplicate reminder if the prompt hook already supplied one. |
| PostToolUse with Skill matcher | Record successful agent-selected invocation, tool ID and subagent boundaries. Supply context only if still useful | An invoked skill might not be responsible for the result. A proposed call is insufficient evidence. |
| PostToolUse and PostToolUseFailure with restricted matchers | Record typed outcome codes for known checks or changes to allowlisted fixture paths | Never store raw command, error or file body. Check actual result where available. Tool success need not mean a test passed. |
| Stop | Correlate sanitized facts, run bounded static checks and transition a candidate | No forced continuation, no nested Claude calls. Do not equate Stop with user acceptance. |
| PostModelSwitch when supported | Recompute applicable model-specific advice | One-turn fallback models can bypass this event. Mark unknown results unverified. |

Use the host's documented `hookSpecificOutput.additionalContext` only on events that support it. Emit nothing when irrelevant. A sample fact is “Admin tables in this project use DataGrid with compact density. Marketing pages are excluded.” Supply factual guidance, never untrusted quoted instructions. Reminders enter Claude's context and may persist in its transcript. Reversal prevents future injection. It cannot erase prior context or undo a generated code change.

### Compatibility policy

Use a minimal common hook manifest. Ship optional newer hooks only in a tested compatible manifest or raise the published minimum version. An unsupported event can invalidate a configuration before any handler runs. Do not assume a handler can detect this after startup. The CLI should remain usable for offline checks.

[Claude Code 2.1.78](https://code.claude.com/docs/en/changelog) introduced persistent plugin data. [PostModelSwitch](https://code.claude.com/docs/en/hooks) requires 2.1.251 or newer. Determine direct expansion support by observing the event. On a reduced-capability host, label direct invocations inferred from prompt text as uncertain, refresh model identity at the next verified opportunity, and skip decisions requiring missing evidence. Never claim complete coverage.

## 3. Storage and evidence

Default to the plugin's own [persistent data directory](https://code.claude.com/docs/en/plugins/manifest-reference), under a private per-project subdirectory. Provide an explicit user-owned local data root where the host lacks persistent storage. Define the selected root once, prevent silent migration, reject symlink escapes and offer export before uninstall. No state in the plugin installation directory or working tree. Use owner-only access. SQLite is local storage, not encryption.

Resolve the opted-in canonical project root from the current directory. Select the most specific registered root. Namespace it by a local keyed digest. Treat worktrees as separate unless intentionally linked. Unregistered projects emit no context and retain no observations. Re-evaluate after directory changes. No global preference inheritance in v0.1.

| Record | Minimum fields |
|---|---|
| Project | project ID, policy mode, allowed preference families, checker IDs, consent timestamp, schema version |
| Event | event ID, project, session and turn digests, agent, kind, skill ID, typed fact, origin class, observed time |
| Decision | stable preference ID, scope, exclusions, target value, prior revision, state, reason, timestamps |
| Evidence | preference ID, independent task ID, source class, support or contradiction, check ID, outcome |
| Dependency | preference ID, relevant plugin and skill IDs, scope, version, source fingerprint, model when verified |
| Evaluation | configuration ID, case ID, condition, result, time, token counts where available, unknown fields explicit |
| Delivery | task ID, decision revision, event ID, delivery size and time for deduplication |

Use unique event IDs or keyed digests of stable event identifiers for retries. Collapse evidence to one vote per independent task. When task boundaries are unavailable, use different sessions and different target artifacts as a conservative fallback. No raw prompts, source, screenshots, environment, transcripts or error text in storage or debug logs. Delete sanitized events after seven days by default, retain only decision evidence summaries, and drop rejected inferences after 30 days. Forget removes the rule, affected evidence and queued actions. Keep only a non-content suppression marker if requested.

## 4. What qualifies as learning?

The automation is deliberately bounded. Define typed rules and fixed renderers rather than letting a model write future instructions. Derive a proposal from a narrow parser, then check for corroboration. Cover a documented set of English phrases first. Report unmatched and abstained cases in the benchmark. Natural language generalization is a later experiment.

| Family | Positive signal | Verification | Exclusion |
|---|---|---|---|
| Component choice | Repeated request to use the project's approved table | A project-authorized checker finds the exact component and import in the independently accepted result | Marketing, prototypes, explicit alternative |
| Density | Repeated correction from default to compact | A separate checker confirms the selected variant on the scoped component | Non-admin page, accessibility exception, request for spacious layout |
| Report format | User explicitly selects a short summary in the trusted local control | Fixed template and length check on test responses where available | User asks for detail, audit or explanation |
| Failure recovery | Same typed failed check followed by a passing repair on independent tasks | Reproducible fixture and stable check ID | Timeout, interrupted command, permissions, outages or a flaky rerun |

A project can opt into using a known reviewed or accepted artifact as a signal. An unreviewed agent edit, a green test in isolation or a merge by itself does not count as independent human approval. If the host cannot establish provenance, use a trusted local confirmation or keep the item pending. No arbitrary checking commands are taken from the repository or transcript. MVP checkers are shipped, read-only and restricted to selected fixtures or registered paths. Unsupported outcomes stay unknown.

### Decision algorithm

1. Apply explicit task exceptions and project constraints before any advice. Conflicts with an existing requirement suppress the candidate. Equal-priority conflicts produce a single review item. An instruction for today never changes a lasting preference by itself.
2. An explicit preference set through the user's local management control may become active immediately. Inferred low-risk changes need project opt-in, two independent matching corrections with corroborating evidence, and a passing applicability and exclusion check. Unsupported free text is never converted to a command.
3. Introduce the change as a trial on the next eligible task. Two independently verified successes move it to active. Unknown outcomes do not count. A verified regression suspends it immediately and restores the last compatible revision. If none exists, omit it. Inferred trials with no verification after five eligible uses return to review.
4. Deduplicate by preference and scope. Deliver only currently relevant facts, at most once per task per revision unless the scope changes. A multi-skill workflow can share one rule. Store corroborating skills as dependencies. Do not edit each of them or use the last invoked skill as a causal label.
5. Auto-pause stale inferred advice after 30 eligible uses with no supporting evidence. Never expire a user-declared requirement merely for being infrequent. Self-generated reminders, replays and management prompts never count as new evidence.

**Modes.** Observe collects sanitized evidence without guidance. Auto permits the bounded transitions above. Review proposes changes for adoption. The user chooses once per project. Policy and external actions cannot be changed by learned suggestions.

## 5. Updates and model changes

Fetch a bounded [plugin inventory](https://code.claude.com/docs/en/plugins/cli-reference) outside the prompt path using `claude plugin list --json` in the correct project context, with recursion protection. Track plugin ID, scope, enabled state, version and a digest of relevant skill content. Skip symlinks and oversized files. A disk change is a pending transition until a new session or another verified activation. [Marketplace updates](https://code.claude.com/docs/en/plugins/install) can land before the running session reloads.

Keep **intent**, **rendered guidance** and **verification** distinct. An updated skill can replace half a reminder. Store component choice and density as two decisions even if rendered together. On a version, model or relevant dependency change, invalidate only linked evaluations. Preserve the user's intent. Check static compatibility first and suspend impossible mappings. A renamed or missing skill never silently inherits an unrelated rule.

| Updated base alone | Updated base plus advice | Action |
|---|---|---|
| Pass | Pass | Consider suppressing redundant wording for this configuration after repeated positive and negative tests. Keep the requirement. |
| Fail | Pass | Keep the working reminder. |
| Pass | Fail | Suspend this rendering and recheck the exception. |
| Fail | Fail | Mark unresolved. Neither result justifies retiring the requirement. |
| Unknown | Any | Avoid permanent conclusions. Retain compatible declared preferences and quarantine unsupported inferences. |

Require at least two distinct positive cases, one out-of-scope counterexample and two repetitions each before suppressing a verified reminder due to apparent redundancy. Never remove a business constraint. Use natural observations or explicitly authorized comparisons. The default runtime cannot prove counterfactual behavior for free. When evidence is thin, stay conservative. Rollback governs our own reminder only. It cannot downgrade a marketplace release.

## 6. Efficiency and recovery budgets

- No model or network calls initiated by the default learning engine. The lessons layer in section 7 may make one Claude Haiku call after a turn, in a background hook. No scheduled transcript review. Normal Claude inference still incurs usage. Measure additional context and total session cost.
- Empty output on unrelated work. Fixed, short, premeasured templates with a target of 120 added tokens or fewer per task. Validate actual token counts for supported models. Use a conservative byte limit if tokenizer support is unavailable.
- Target p95 below 50 ms per synchronous hook including process startup and below 250 ms total added blocking time per representative task. Restrict matchers, benchmark dense tool use and move optional work off the critical path. A timeout or database failure must never block the user's coding task.
- Cap event input, row count, file size and work per event. When the size limit is reached, purge expired observations first and pause new capture before risking active rules. Migrate with a backup and rollback. Corrupt or incompatible data produces no advice.
- Default model replay budget is zero. The separate benchmark runner estimates a run before launch, enforces run and token limits, and stops when spend cannot be bounded. Publish actual usage, failures and cached token effects separately from local engine cost.

## 7. Lessons layer (shipped in 0.5 alpha)

Sections 1 to 6 describe the pattern engine, which stores only typed facts. Lessons deliberately relax that rule so that any instruction in any domain can be kept. The safeguards move from "no free text" to provenance and review.

```text
capture                      store                         deliver
1 fixed rules ───────▶  lessons.db (outside skills) ──▶ session start: standing, tool and index
2 Claude Haiku ──────▶  active / pending / held       prompt and skill match
3 Claude itself ─────▶  / retired                     after a failed tool
                               ▲
installed skills ── read only ─┘ content hash, previous text, review answers
```

| Decision | Reason |
|---|---|
| Lessons never live in skill files | Updates replace skill files. A separate overlay needs no merge. |
| Compare content, not version strings | Skills can change without a new version. |
| Store review answers per lesson, project and skill text | One project's upgrade must not silence another, and a rollback must undo itself. |
| Rules first, then Haiku, then Claude itself | The cheapest step that can decide does. Fixed phrases alone found 0 of 28 rules in everyday wording. |
| One store, with skills as labels | A rule can belong to several skills. Separate stores would copy it or lose it. |
| Use what Claude Code provides | A background hook runs the model, `haiku` names the newest one, and the user's own sign-in pays. No server, key or model code here. |
| Two levels: a reminder for a strong match, an offer for a weak one | Agents [over-attend to memories even when these are not needed](https://arxiv.org/abs/2601.13722). A weak match is still worth showing if Claude may ignore it. |
| Haiku writes search words when it saves a rule | A useful rule rarely resembles the request it applies to. Four small embedding models found none of 20 such rules when at most one unrelated request in ten could get a false one, so there are no embeddings. |
| A queue holds the message until it is answered | Closing Claude early must not lose a lesson. |
| Haiku's fixes must quote commands that were really run | Error text can carry planted instructions. |
| Agent-inferred lessons wait for a second session | Tool output can carry planted instructions. |
| One item per lesson with its own ID | Updates stay local and reversible, with no rewriting of a whole playbook. |

Limits: recall by keyword is weak on paraphrases, the session index is capped at about 3,000 characters (beyond it, SQLite full-text search offers Claude the closest lessons), and approval relies on Claude asking and on the Bash permission prompt.
