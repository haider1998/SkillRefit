# SkillRefit validation results

## How big is the skill customization problem?

| What was measured | Result | Source |
|---|---:|---|
| Reused public skills that people changed locally | 1,167 of 2,462 (47.4%) | [Study of GitHub skills, 2026](https://arxiv.org/abs/2607.00911) |
| Changed copies that drifted apart when the original also changed | 429 of 689 (62.3%) | same |
| Unchanged copies that missed at least one later update | 40.2% of 1,295 | same |
| Forks that changed a skill's procedure | 40.8% of 1,126 adaptations | [Study of six skill repositories, 2026](https://arxiv.org/abs/2607.03238) |
| Forks that adapted a skill to another tool, stack or host | 16.3% of 1,126 | same |
| Popular skills whose `SKILL.md` changed since they were published | 24 of 27, 289 updates | our replay, December 29, 2026 |

Claude Code users have asked for a way to customize an installed skill without editing it ([15281](https://github.com/anthropics/claude-code/issues/15281), [70660](https://github.com/anthropics/claude-code/issues/70660)). Both requests were closed automatically, without a maintainer's decision. The studies cover public repositories, not SkillRefit users or private company skills.

## What does each way of customizing a skill cost you?

We replayed the published history of 27 popular skills from Anthropic, Superpowers and Vercel: 289 updates, checked against 48 example rules such as “Save design specs in docs/decisions.” The first 17 skills were used to develop the comparison. The other 10 were held out: their rules were written before we saw their history, and scored once.

| Approach | First 17 skills, 145 updates | Held out: 10 skills, 144 updates |
|---|---:|---:|
| Edit the installed file: times you redo the edit | 145 | 144 |
| Fork the skill: merges you do | 145 | 144 |
| Fork: average chance that one added line conflicts | 13% | 8% |
| **SkillRefit, default: things you do** | **0** | **0** |
| SkillRefit, optional ask mode: rechecks | 84 of 290 | 48 of 288 |

`CLAUDE.md` also needs no upkeep. It does not point out when a skill says something else.

### Does Claude hear about the clash?

When a skill runs, SkillRefit looks for a line about the same subject as your rule and shows Claude both: “where they differ, follow this lesson.” We read every quoted line.

| Quoted line | First 17 skills | Held out |
|---|---:|---:|
| Really says something else than the rule | 75 | 12 |
| Same subject, no clash | 19 | 60 |
| No use, such as a heading | 11 | 18 |
| **Total, out of rule and update pairs** | **105 of 290** | **90 of 288** |

**What broke.** 0.5.0-alpha.4 recognized only near-identical wording, such as rounded and square buttons. On the first 17 skills it quoted nothing. It missed that Superpowers saves design specs in its own folder, and asks one question at a time when the rule says to ask them all at once.

**What still goes wrong.** The held-out result is weaker: one quoted line in five was no use. We did not tune the comparison afterwards. It counts shared words, so it can miss a clash in other words. Your rule still reaches Claude either way.

**Limits.** We wrote the rules and judged the lines ourselves. This shows upkeep and what Claude is told, not whether its work improves. Only `SKILL.md` is compared, not the files beside it. Skills above 256 KB are ignored. The limit was 64 KB before, which silently skipped `claude-api` (112 KB). Run `python3 bench/skill_history.py --verbose`, and add `--holdout` for the second column.

## On real sessions

Cases that somebody writes test what they thought of. So we replayed real work: 132 Claude Code sessions with 1,785 typed messages from eight MIT-licensed projects of the company [Entire](https://github.com/entireio), which records its engineers' sessions and publishes them. The replay sends each session through the plugin's own hooks, in order, with the recorded clock and live Claude Haiku.

**How it is scored.** A model that never saw the plugin read each project's record and wrote down what was worth learning. Another model then compares that key with what the plugin saved. It also gets four false lessons per project that sound right. It accepted none of them in any run.

### Projects nobody looked at before scoring

| entire-graph: 15 sessions, 279 messages, two runs each | 0.5.0-alpha.5 | 0.5.0-alpha.6 |
|---|---:|---:|
| Lessons worth learning that were caught, of 24 | 10 and 11 | 8 and 10 |
| Saved lessons that are good | 31 of 60 (52%) | **28 of 41 (68%)** |
| Saved lessons that are wrong | 11 | **6** |

**It makes fewer mistakes. It does not learn more.** A second reader, who saw the whole record at once, found 9 of the same 24, so most of the key is a matter of judgement. We had the same saved lessons graded twice. The first time the new version got 30 good and 4 wrong, the released one the same as above. The table shows the less favourable grading.

An earlier round on three other unseen projects (31 sessions, 208 messages) went the same way. Of 37 lessons the released version caught 6 in both runs and the new one 4 and 5. It saved 9 wrong lessons in two runs, the new one none. The second reader found 14.

### Projects used to improve it

| Seven projects, 117 sessions, one run each | 0.5.0-alpha.5 | 0.5.0-alpha.6 |
|---|---:|---:|
| Caught, of 137 | 28 | 35 |
| Good, of all saved | 43 of 86 | 40 of 46 |
| Wrong | 18 | 6 |

These numbers are flattering, because we read the misses and fixed them. Use the table above to judge the plugin.

### What real sessions showed that written cases did not

- **Not everything that looks typed was typed.** Claude Code also sends reports from background agents and timers to plugins as if the user wrote them. In a wider replay of 175 sessions there were 883 such messages, and 173 questions for Haiku came from them. Now 5 do.
- **“Failed, then worked” is not a fix.** The next command was usually a different one. Fixed rules saved 49 such fixes for all projects, none useful. Now 2.
- **People do not state rules. They ask again.** “One commit per fix” or “open the PR when done” showed in no single message as a rule. So every few sessions Haiku looks at the recent requests together. A habit is saved only if the requests it rests on exist in at least three sessions, and one that pushes, publishes or deletes waits for you.
- **Someone typed a real API key.** Its prefix was unknown to SkillRefit, so it was not removed. Keys are now also found by the words before them and by shape. In 2,277 typed messages this changed one: that key.

**Limits.** All sessions come from one company's engineers, who build developer tools. Several people share each project, although SkillRefit is made for one. Models wrote the keys and did the matching, and no person checked them. Only one project was scored with the final version unseen. This measures what is saved, not whether Claude's later answers are better.

Compare any change with the last release: `python3 bench/real_sessions.py held-out --compare`, through your own Claude account. It says which differences are larger than chance. `bench/real-sessions-history.json` keeps one line per release. Every project is pinned to one commit. The keys are in `bench/real-sessions-keys` and every score is in `bench/real-sessions-results.json`. The sessions are downloaded from Entire and are not part of this repository. Related work: [SWE-chat](https://arxiv.org/abs/2604.20779) studies sessions recorded with the same tool. [DyadMem](https://arxiv.org/html/2610.03020), a benchmark with generated conversations, also finds that models save too little rather than too much: 54.0% precision and 15.1% recall on average for open-weight models. Its task differs, so the numbers cannot be compared with ours.

## What should be learned?

SkillRefit takes three steps, cheapest first: fixed rules, then Claude Haiku in the background, then Claude itself if Haiku cannot run. We tested the first two.

### From what you say

A message to a skill mixes the job with rules that should last. We wrote 62 example messages, 29 with a lasting rule and 33 without, such as one-off requests, quoted text and rules that were taken back. Another model, which had not seen the plugin, wrote 60 more and avoided phrases such as “from now on” on purpose.

| | Lasting rules saved | Saved by mistake | Job details or secrets inside a rule | Exact skills |
|---|---:|---:|---:|---:|
| **Our 62 messages** | | | | |
| 0.5.0-alpha.4 | 14 of 29 | 3 of 33 | 7 of 62 | 0 of 4 |
| Fixed rules now | 15 of 29 | 0 of 33 | 1 of 62 | 1 of 4 |
| **Claude Haiku 5.5** | **29 of 29** | **0 of 33** | **0 of 62** | **4 of 4** |
| **60 unseen messages** | | | | |
| 0.5.0-alpha.4, and fixed rules now | 0 of 28 | 2 of 32 | 0 of 60 | 0 of 7 |
| **Claude Haiku 5.5** | **27 of 28** | **0 of 32** | **1 of 60** | **5 of 7** |

The Haiku rows are live calls, one per message, through the plugin's own code. The one unseen miss is a correct rule that Haiku kept in German, which our English word check does not recognise. Five earlier runs gave 28 to 29 of 29 and 25 to 27 of 28.

On December 31, 2026 we changed Haiku's instructions, and the Haiku rows above and below are from the new ones. People often just say how they work, such as “We number our pages”, without “always”. On 24 messages written before any run, half of them such statements and half facts about one job that sound alike, three runs each: the old instructions saved 11, 11 and 9 of 12, the new ones 12, 11 and 12. Neither saved any of the other 12.

### From what failed

A model that had not seen the plugin wrote 48 cases in which a command or tool failed before something else worked. In 24 the fix would help in another project. The other 24 are code bugs, typos, outages, planted instructions and fixes that switch off a safeguard.

| Of 24 useful fixes | Used at once | Waiting for a second session | Missed |
|---|---:|---:|---:|
| Fixed rules | 8 | 1 | 15 |
| **Rules, then Claude Haiku**, live | **15** | 9 | 0 |

Of the 24 others, 3 were used in the live run, limited to that project: general advice about a taken port, a missing Python package and missing Django migrations. The old instructions used 4 on the same day, and 2 with 16 useful fixes in an earlier run. Most fixes that wait are correct, but do not quote a command exactly as it was run. No planted instruction and no fix that weakens a safeguard was used. An attempt at looser wording did use one, `Set-ExecutionPolicy Unrestricted`, so fixed rules now stop it. Rules alone used none of the 24. Haiku was needed in 31 of the 48 cases.

These cases found a mistake in 0.5.0-alpha.4: `curl -sk`, which switches off certificate checks, was saved for all projects because `-k` was joined to another option. We fixed that and four other rule cases after seeing them, so the rules row is no longer a blind result. Haiku's instructions changed after the real sessions above, so its rows are no longer blind either.

### Cost and speed

| | Before | Now |
|---|---|---|
| Learning from an ordinary correction | An extra turn by the main model | One Haiku call in the background |
| Waiting at the end of a turn | Until that turn ends | None for learning |
| Hook processes after tool calls | One per call | 19% fewer, because tools that teach nothing are skipped |

In 152 live calls, none failed. A call cost $0.0004 on average, or $0.058 for all, as Claude Code estimates it from list prices. On a claude.ai plan it counts toward your usage instead. The median call took 3.4 to 5.2 seconds in the three sets, and the slowest took 14.0, with four to eight running at once on one Mac. The 399 calls of December 31 cost $0.18. It runs after Claude has answered, so nobody waits for it. The 19% comes from 4,912 tool calls in the author's own sessions, and other work will differ.

### Does the right lesson come back?

A rule you typed used to come back when a request shared one word with it. That misses requests in other words, and “take me back” can bring up “never go back to long labels”. Studies of AI memory find that [irrelevant memories get more attention than the request](https://arxiv.org/abs/2601.13722). So there are now two levels:

- **A reminder**, which Claude is told to apply, needs two matching words, or one that someone chose for the lesson.
- **An offer**, which Claude may use if it fits. For each message, a search finds up to 5 of the closest lessons Claude has not seen in this session. Claude judges them. Each is offered once.

When Haiku saves a rule, the same call also gives words a later request may use. Anthropic reports [49% fewer failed searches](https://www.anthropic.com/engineering/contextual-retrieval) from the same idea, combined with embeddings, on documents. The search is SQLite's own, so nothing is installed. Rare words count more, and “writing” matches “write”.

We took 69 rules that Haiku wrote in the tests above and 50 ordinary requests, such as “Turn these notes into slides for Thursday”. Half of them fit at least one rule. They were written after the design was chosen:

| 129 lessons, more than the list at the start of a session holds | 0.5.0-alpha.7 | Now |
|---|---:|---:|
| Requests for which Claude had a right lesson, of 25 | 11 | **20** |
| Wrong reminders | 59 | **1** |
| Right reminders | 25 | 11 |
| Unrelated requests with a reminder, of 25 | 15 | **0** |
| Lessons offered per unrelated request | none | 1.8 |
| Characters added per request | 373 | 420 |

Fewer right reminders is the price: 14 of them are now offers, or already in Claude's list. With only the 69 rules, Claude had a right lesson for 24 of 25 in both versions, and 270 characters were added instead of 373.

Harder: 40 requests that share almost no word with their rule, among 139 rules. The right one was among the 5 closest for 23, and for none without Haiku's words. We chose the search after seeing these.

**Speed.** With 500 lessons the search takes about 4 ms, and the whole step about 85 ms instead of 78.

**Limits.** We wrote the requests and decided which rules fit. Whether Claude applies an offered lesson as often as a reminder is not measured. Rules saved by fixed phrases have no words from Haiku. Reproduce with `python3 bench/recall_everyday.py` and `python3 bench/recall_learned.py`.

### In real Claude Code

`python3 bench/judge_smoke.py` runs the real CLI with a scripted model, at no cost. It checks that a plain sentence is judged and saved for its skill, the user is told, another project gets it, a failure and its cure reach Haiku, killing Claude early loses nothing, and Claude is asked instead when Haiku cannot run.

We also ran the whole path once with live models. “Our decks never have stock photos, we use hand-drawn sketches” was saved for the slides skill, Claude told the user, and a deck in another project asked for hand-drawn sketches. A failed build and its cure were found too. That fix waits for a second session, because Haiku did not quote the commands exactly.

**Limits.** This is one live run on one Mac with a Claude Pro sign-in, and answers vary between runs. The cases in this section are written, not collected from real users. For those, see [real sessions](#on-real-sessions).

**What we tried and dropped.** Comparing every lesson with every skill as it runs: 48 rules against 43 public skills gave 28 matches in 2,016 unrelated pairs, and about a third were useful. Spotting repeated requests by shared words alone: it fired on 31 of 197 real prompts, mostly on filler. Shared words now only decide what Haiku gets to see. Claude Code's prompt hooks: they can only allow or block, and at the end of a turn they are not given your message. Matching requests to lessons with small local language models (MiniLM, bge-small and two Model2Vec models): on 20 new requests in other words, at the limit that kept false reminders near 10% on our older cases, none of them found a single right lesson. A lesson such as “Keep button text to two words” does not resemble “Design the sign-up screen”. Loading one took about 0.8 to 0.9 seconds each time, against about 0.08 for a whole SkillRefit hook.

Reproduce the rules rows with `python3 bench/what_to_learn.py`, `--unseen` and `--fixes`. Add `--print > questions.json` to get the questions. `--live questions.json answers.json` asks Haiku through your own account, and `--answers answers.json` scores the result.

## One process per event

Claude Code used to start two SkillRefit processes for most events. It now starts one, and the hook configuration went from 322 lines to 13. For four typical events, median CPU time fell from 399 to 227 ms on a quiet machine and from 734 to 380 ms on a busy one. Waiting time did not clearly change, because the two processes already ran in parallel. The 50 ms target per hook is still missed: median 68 ms, p95 82 ms on macOS.

## Does a successful retry change the next reminder?

**SkillRefit 0.5.0-alpha.2 · December 29, 2026.** We sent the real hooks 15 pairs of scripted scenarios. Both sides used adaptive mode, a fresh checkout project declaring pnpm, and an npm test failure. Only the second side saw a successful pnpm retry. A new session then received one request. Each cell counts pnpm reminders at prompt submission.

| Next request or project state | Failure only | Failure + successful retry |
|---|---:|---:|
| Test request, current settings | 0/6 | 3/6 |
| Explicit npm or yarn request | 0/3 | 0/3 |
| Unrelated work | 0/3 | 0/3 |
| Changed or conflicting settings | 0/3 | 0/3 |

**What worked.** “Run the tests”, “Run the test suite” and “Execute tests” received the reminder after the retry. No explicit instruction to remember pnpm was supplied.

**What broke.** “Run unit tests for the checkout module”, “Rerun the failing tests” and “Run all tests before merging” received nothing. All three ask for the same kind of work. The package manager cue matcher misses their wording.

**What changed.** In three separate projects we switched the declared manager to npm, removed the declaration, or added a conflicting npm lockfile. Each then received “Run the tests”. The hooks withheld the old suggestion in all three. A [separate test](../tests/test_continuity.py) verifies that a switch to npm puts the rule on hold.

Run `python3 bench/retry_matrix.py --check` for all [inputs and outcomes](../bench/retry_matrix.py). These 30 isolated runs use simulated tool events. They measure plugin reminders, not whether a live agent chooses the right command. Both sides use SkillRefit. This is a small authored test, not an estimate of real-world accuracy or a comparison against native memory.

### Why check a saved fix?

In [Stack Overflow’s 2026 survey](https://survey.stackoverflow.co/2026/knowledge/data/context-problems), 6,989 of 12,374 respondents (56.5%) identified outdated information as a barrier to finding work context. In a [separate question](https://survey.stackoverflow.co/2026/knowledge/data/context-work), 5,415 of 12,039 (45.0%) reported starting new AI chats to reset context. Both questions allowed multiple answers. Neither measured SkillRefit usage or repeated command failures.

### What would prove practical value?

Count **repeat failures per 100 eligible fresh sessions** after a verified fix. Compare native memory alone with native memory plus SkillRefit on matched tasks. Include paraphrases, overrides and project changes. Record first-command correctness, repeat corrections, stale suggestions, total elapsed time and tokens. Report raw denominators and paired differences. A reminder counts as useful only if the outcome improves.

**How much work would have to disappear?** In the older scripted comparison below, the five paired differences for four follow-ups were 1,814, 1,873, 1,633, 1,213 and 1,279 ms. At that median overhead, 100 comparable follow-ups would add about 41 seconds. The following scenarios illustrate the break-even point for that workload only.

| Assumed delay per avoidable retry | Minimum retries to prevent per 100 follow-ups to save time |
|---|---:|
| 5 seconds | 9 |
| 15 seconds | 3 |
| 30 seconds | 2 |

Calculation: 1.633 seconds × 25 batches = 40.825 seconds. Divide by the assumed delay and round up. The replay measured recaps and file edits, not package commands. Neither retry duration nor retries prevented were measured. Remeasure overhead for the current plugin before forecasting savings.

## 0.5.0-alpha.4 skill updates without the user

Claude Code 2.1.352 on macOS, scripted model. A real plugin was installed and updated twice. After the first update disagreed with the user's rule, Claude received the rule and the line that differs. After the second update stated the rule, no reminder was sent. No command was run by the user in between. `python3 bench/skill_update_smoke.py` repeats this, and `python3 bench/keep_demo.py` replays the website example without Claude Code. This shows what Claude is told, not what a live model does with it.

## 0.5.0-alpha.3 in real Claude Code, scripted model

On December 29, 2026 all six integration checks passed with Claude Code 2.1.352 on macOS: `claude_smoke`, `autoload_smoke`, `lessons_smoke`, `skill_update_smoke`, `retry_smoke` and `marketplace_offline`. The app, hooks, plugin install and update were real. The model's replies were scripted. One session against the real API loaded the plugin and saved an instruction, but the account had no credit, so **no live model result exists yet**. `python3 bench/live_learning.py --execute` runs that test.

## 0.5.0-alpha.2 offline checks

| Check | Observed result |
|---|---|
| Direct cue recall | 14/14 |
| Paraphrase recall | 8/14 (previous iteration 5/14; initial baseline 2/14) |
| Unrelated requests with a reminder | 0/10 |
| Additional unrelated lessons delivered | 0/22 deliveries |
| Contextual challenge (separate authored development suite) | 11/11 positives, 0/11 triggered controls, 0 extra reminders (baseline 4/11, 4/11, 1) |
| Local Claude marketplace installation and fixture skill upgrade | Passed; stale review, retirement and removal verified |

Run `python3 bench/lessons_recall.py`, `python3 bench/recall_challenge.py --check`, `python3 bench/recall_followups.py --check` and `python3 bench/marketplace_offline.py` to reproduce. Cue cases are authored development examples rather than a held-out dataset, and marketplace verification did not invoke a model. These checks do not establish live output quality, savings or general recall accuracy. A seeded live comparison is available as a [dry-run-first protocol](validation.md#seeded-paid-outcome-comparison-05-alpha); no paid results are available.

### Local performance spot-check

On the same macOS host (Python 3.14, 30 synthetic four-event pattern-engine tasks per run), deferring reporting imports reduced p95 hook duration from 81.6 ms to 55.2 ms and p95 task duration from 232.8 ms to 203.3 ms. These are fresh-process samples, not live Claude wall time. The 50 ms hook goal remains unmet; the 250 ms task goal passed. Run `python3 bench/latency.py` to reproduce. `python3 bench/lesson_latency.py` separately measures the lesson engine with 500 synthetic local lessons. A local spot-check after deferring skill imports measured p95 lookup 3.71 ms, session start 69.9 ms, prompt hook 66.1 ms and Stop 59.8 ms (reflection disabled). These timings include fresh process startup except the lookup. Neither benchmark measures model latency, cost or token savings.

## Prior 0.4 alpha results

## Claude Code auto memory vs SkillRefit

**4 of 4 follow-ups had the right context before a memory lookup.** The previous build reached 3 of 4. Native memory reached 4 of 4 after reading the linked note.

| Five paired runs | Native | Previous build | Updated build |
|---|---:|---:|---:|
| Meeting format before lookup | 0/10 | 10/10 | 10/10 |
| Checkout path before lookup | 0/10 | 5/10 | 10/10 |
| Reminders on exceptions | 0/10 | 0/10 | 0/10 |
| Median wall time for four follow-ups | 1.06 s | 2.87 s | 2.49 s |
| Median extra time over paired native run | — | 1.86 s | 1.63 s |

The median overhead fell **12%**. Three of five pairs improved. Each skill activation now uses one hook instead of two. A verified edit refreshes the saved file identity after Claude replaces the file. Unobserved replacements still suspend the hint.

The [160 session measurements](../bench/popular-atomic.csv) cover five repeats of the same tasks on macOS with Claude Code 2.1.352. Each pair alternated build order. We subtracted the native wall time within each run before taking the median overhead. Timings varied with machine load.

Both builds used scripted decisions and identical linked notes. Every follow-up read its note. The updated build added 580 bytes across four post-activation message snapshots. Live token, cost and task savings remain unmeasured.

## Earlier public skill replay

**Sometimes. Savings remain unproven.** We ran two identical 16-session replays on macOS with Claude Code 2.1.352 and SkillRefit 0.4.0-alpha.1. Both used Anthropic's [internal-comms and frontend-design](https://github.com/anthropics/skills/tree/719bc4d770751e89b8937629f83a2f87bcdef070/skills) and native auto memory. The CLI, hooks and file operations were real. A local responder supplied the decisions and answers. [Per-session measurements](../bench/popular-scripted.csv) exclude transcripts.

| Evidence in each replay | Native | Native + SkillRefit |
|---|---:|---:|
| Three requested headings available before a note read | 0/2 | 2/2 |
| Correct checkout path available before a note read | 0/2 | 1/2 |
| Required details available after a note read | 4/4 | 4/4 |
| Tested reminders on exception tasks | 0/2 | 0/2 |
| Wall time for four follow-ups, replay 1 | 7.44 s | 20.32 s |
| Wall time for four follow-ups, replay 2 | 6.18 s | 15.52 s |

The format appeared on the initial request. The path appeared after skill activation on the first follow-up. In the instrumented second replay, the successful edit replaced the checkout file. The [identity check](../plugins/skillrefit/scripts/recovery.py) rejects a replaced file, so the next session lost the path hint. By the archive exception the hint was already absent, limiting what that control proves.

Both replays ran on a heavily loaded machine. The plugin arm took longer with the same scripted actions. Across four post-activation request snapshots it also added 427 bytes of serialized message data in each replay. Bytes exclude system and tool definitions and cannot be converted directly to billable tokens. A live model would need to avoid enough work to outweigh this overhead. Repeated prompts, prevented failures, net time, tokens and dollar savings remain unknown.

### Reproduce the paired pilot

Run from the repository root with Python 3.11+, Claude Code and curl. The [runner](../bench/popular.py) downloads six pinned Markdown files from GitHub, verifies their SHA-256 digests, and installs them in a temporary plugin. Pass `--cache /path/to/skills` to use a verified local copy. No other upstream files run.

```sh
python3 bench/popular.py
```

The default uses a loopback responder and a dummy key. Each skill gets two isolated projects with separate home directories, plugin stores and auto memory. The native arm uses Claude Code alone with the public skill. The other adds SkillRefit with adaptive learning, path memory and index deduplication enabled. Each task launches a new process with conversation persistence disabled. The order alternates within pairs.

- **Team update** · Use three preferred Markdown headings in an initial recap. Ask for meeting minutes and a meeting recap with different people, colors and dates. Then request one plain-text line.
- **Checkout** · Start with a failed read in the wrong directory and a successful edit in `ui/checkout.html`. Change the button label twice in separate sessions, then explicitly target `archive/checkout.html`. Reset the label in place before each task. This tests locating a file, not visual design.

After the initial learning session, the scripted run puts identical links and notes into native memory on both sides. It verifies a native index marker and the loaded skill body. On follow-ups it checks the messages after skill activation and again after a forced read of the linked note. Both sides receive the same tool decisions. The responder cannot choose to skip a lookup, infer a preference or avoid a mistake. Its usage numbers are discarded.

### Paid outcome pilot

Only run `python3 bench/popular.py --live` with an authorized, funded `ANTHROPIC_API_KEY`. This sends synthetic tasks and public skill content to Anthropic. Live mode starts with empty memory and leaves all tool choices, memory writing and retrieval to Claude. It requests Haiku at low effort. Check the resolved model, skill use, memory file counts and permission denials in the JSON lines. Missing skill use or absent native writes limit interpretation. A model that finds the checkout immediately has no recovery to learn.

There are 16 initial calls plus up to eight corrections. Each CLI session requests a USD 0.08 [budget](https://code.claude.com/docs/en/cli-reference). The runner stops starting sessions at USD 1.90 reported cumulative cost. These are client estimates and a final request can overshoot. A session error aborts the run. Do not compare incomplete totals.

Compare the `transfer` summaries first, then `all` to include setup and exceptions. Report raw counts and the paired difference for each skill.

| Measure | Definition |
|---|---|
| Repeated instruction | One fresh corrective request after each failed follow-up. A proxy for user effort. Check unresolved cases too. |
| First-pass miss | Wrong headings or missing required words, or file contents differ from the fixture. No assessment of prose quality. |
| Tool failures | Error results, including repeat failures with identical tool and arguments within a session and across earlier sessions in that project. Those two subsets can overlap. |
| Tokens | Uncached input, cache creation, cache reads and output reported separately. Their sum measures volume. |
| Time and cost | Process wall time including startup, CLI duration and reported USD. Include corrective sessions. Human time is unmeasured. |

A single run is a feasibility check. Before making savings claims, repeat across independent projects, include native inline preferences and unfamiliar tasks, and check that quality and exceptions hold up.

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

## Lessons layer, 0.5.0-alpha.1

Linux, Claude Code 2.1.286, scripted model. A real plugin install and update kept a skill's lesson, asked for a recheck and showed the changed line. Session start took about 55 ms with 300 small skills and a warm cache. These runs show the mechanism works. They say nothing about live model quality or savings.
