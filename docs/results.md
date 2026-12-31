# SkillRefit results

What we tested, what came out, and what we still do not know. Every number links to its method and can be checked by running a script. Numbers from versions before 0.5.0-alpha.5 are in [earlier results](results-history.md).

## At a glance

| Question | Result | Tested on |
|---|---|---|
| [Corrected once, does Claude get it right in the next chat?](#in-the-next-chat) | **15 of 15**, against 4 of 15 without SkillRefit | 3 simple rules we wrote, 5 times each, Claude Haiku |
| [Does Claude have the right lesson when it needs one?](#does-the-right-lesson-come-back) | **20 of 25** requests. It was 11 | 50 everyday requests we wrote, 129 lessons |
| [Does it stay quiet otherwise?](#does-the-right-lesson-come-back) | **0 of 25** unrelated requests got a reminder. It was 15 | the same |
| [Does it notice a rule said in everyday words?](#from-what-you-say) | **27 of 28** saved, and 0 of 32 one-off requests | 60 messages by a model that had not seen the plugin |
| [Do your rules survive skill updates?](#what-does-each-way-of-customizing-a-skill-cost-you) | **0** rules to redo in 289 updates | published history of 27 popular skills |
| [Does it keep fixes worth keeping?](#from-what-failed) | **15 of 24** used at once, 9 held for a second session. 3 of 24 others used by mistake | 48 failures written by a model |
| [What does it learn from real work?](#on-real-sessions) | **8 and 10 of 24** lessons caught. Of 41 saved, 28 good and 6 wrong | published sessions of one company, two runs, 0.5.0-alpha.6 |
| [How long does it take?](#cost-and-speed) | about **60 ms** per message, 85 ms with 500 lessons | one Mac |
| Does larger, real work get better? | **Not measured yet** | |
| Is it better than claude-mem, claude-reflect or claude-smart? | **Not known yet.** We have [a plan](../bench/head-to-head.md), and only practice runs so far | |

**How to read this.** Most tests use written cases, not real users. We wrote some of them and built the plugin. “It was” means 0.5.0-alpha.7.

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

## In the next chat

One task, one correction in ordinary words, then a new chat with a similar task and no reminder. December 31, 2026, Claude Code 2.1.352, Claude Haiku. Claude's own memory was on in both arms.

| Rule | Claude Code alone | With SkillRefit |
|---|---|---|
| Recaps under Decisions and Owners | 0 of 5 | 5 of 5 |
| Money in lakhs | 0 of 5 | 5 of 5 |
| Branch names as `feat/TICKET-description` | 4 of 5 | 5 of 5 |
| **All** | **4 of 15** | **15 of 15** |

Alone, Claude saved nothing after any of the 15 corrections. The 4 branch names are a common convention. In a separate check, asking it to “remember” the rule worked without SkillRefit.

**Limits.** Three simple rules that we wrote, one small model, one computer. The chats were scripted (`claude -p`), where SkillRefit does not normally learn, so the test asks Claude to save the lesson itself and turns the background Haiku step off. A program checks each reply for the rule, not for general quality. A run of three chats took about 11 seconds instead of 6.5. All 90 chats cost $0.07 at list prices. This says nothing about larger work or other memory tools.

[All 30 replies](../bench/live-learning-results.json). Reproduce with `python3 bench/live_learning.py --execute --repeats 5`.

## On real sessions

Cases that somebody writes test what they thought of. So we replayed real work: 132 Claude Code sessions with 1,785 typed messages from eight MIT-licensed projects of the company [Entire](https://github.com/entireio), which records its engineers' sessions and publishes them. The replay sends each session through the plugin's own hooks, in order, with the recorded clock and live Claude Haiku. It ran on 0.5.0-alpha.6. Haiku's instructions and the matching changed on December 31, 2026, and the sessions have not been replayed since.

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

**Time per hook.** SkillRefit starts one process per event. On one Mac a message takes a median of 58 ms, 40 of them for Python to start. With 500 lessons it is about 85 ms. Our 50 ms target is still missed. Merging two processes into one cut CPU time for four typical events from 399 to 227 ms.

### Does the right lesson come back?

A rule you typed used to come back when a request shared one word with it. That misses requests in other words, and “take me back” can bring up “never go back to long labels”. A 2026 study found that chat agents with a memory [use it too much, even when it is not needed](https://arxiv.org/abs/2601.13722). So there are now two levels:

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
