# Changelog

## Unreleased

### Improved

- Far fewer wrong reminders. One shared word no longer makes one. It takes two, or a word chosen for the lesson. In 50 everyday requests with 129 lessons, wrong reminders fell from 59 to 1, and no unrelated request got one. In exchange, right reminders fell from 25 to 11. The others are now offered quietly or already in Claude's list. [Results and limits](docs/results.md#does-the-right-lesson-come-back)
- The right lesson is found in other words. Haiku adds a few search words when it saves a rule, in the same call. If you have more lessons than Claude's list holds, a local search offers the closest for each message. Claude had a right lesson for 20 of 25 requests, up from 11. Nothing new to install.
- Your lesson beats the skill. When a skill runs, Claude is told to follow your lesson where the two differ.
- Haiku notices more rules said as plain statements, such as “We number our pages”: 35 of 36 in three runs, up from 31, with no wrong saves.
- `/skillrefit:manage` says when Haiku is not asked, for example in `claude -p` runs.
- The [results](docs/results.md) start with a one-page summary. Tests of older versions moved to [their own page](docs/results-history.md).

### Fixed

- The website and the summary for AI tools showed older numbers in three places. They now match the results.
- Updates work again. Claude Code could install SkillRefit from GitHub but never update it, because it [cannot yet refresh repositories in the Git format we use](https://github.com/anthropics/claude-code/issues/117873). The plugin list is now on our website. If you installed before this change, [switch once with two commands](README.md#install-check-update-remove). Your lessons stay. The note in alpha.5 that only older copies were affected was wrong.

## 0.5.0-alpha.7

### Added

- Type `/lessons` to see everything SkillRefit learned in a panel beside the chat. Search, add, edit, approve or forget lessons there, and undo a mistake. It works in the terminal, the desktop app's Code tab and VS Code, and runs nothing in the background.
- Each lesson shows how often it was reused, when last, and in how many projects. Days are counted from this version on. Reused means Claude was given the lesson again, not that the answer got better.

### Improved

- *Less salt* is retold in 3:04, down from 3:51, with two measured results and their limits on screen. The tall version shows its captions in the picture, and the cut to share is 1:07.

## 0.5.0-alpha.6

### Added

- A request you keep repeating is noticed. When a short message looks like requests from two earlier sessions, Haiku sees them together and decides whether there is a rule in it. People rarely state a rule. They ask again.
- Every few sessions Haiku looks at your recent requests together and names what you keep asking for. A habit needs three sessions. One that pushes, publishes or deletes waits for your approval.
- `bench/real_sessions.py` replays real Claude Code sessions, published by the company Entire, through the plugin and scores what it learned. `--compare` shows whether a change is better or worse than the last release. [Results and limits](docs/results.md#on-real-sessions)

### Fixed

- A typed key from a service SkillRefit does not know, such as “here's the API key. xy_…”, is now removed before anything is stored or sent.
- Odd input, such as thousands of joined words, could stall a hook for seconds.
- Reports from background agents, timers and other sessions are no longer taken for your words, and pasted text is left out. Claude Code sends all of these to plugins as if you had typed them.
- After a failed command, the next one that worked is saved as its fix only if it is the same command with an option added. Before, unrelated commands were saved for all projects. On real sessions, 49 such fixes became 2.
- Commands that discard work, such as `git reset --hard`, are never saved without your approval.
- A lesson about a failed command no longer appears because your message contains a word such as “failed”.
- Haiku sees the rules already saved, so it writes fewer duplicates.
- When several things fail in one turn, each can be learned. Before, Haiku had room for one fix.
- Commands that lower a system protection, such as `Set-ExecutionPolicy Unrestricted`, are never used without your approval.

## 0.5.0-alpha.5

### Easier to install

- Claude Code no longer warns at install that SkillRefit “may approve or rewrite” skill calls. Skill lessons now arrive through `PostToolUse`, which cannot do either.
- The first session after a fresh install says that SkillRefit is on and that it learns with Claude Haiku. It is shown once. People who update from alpha.4 are told about Haiku once.
- `/skillrefit:manage` shows whether SkillRefit runs and what it learned. Before, it reported `"enabled": false` after a normal install, because it only looked at the optional pattern engine. `lesson status` prints the same check.
- Python 3.9 is enough, so the `python3` from Apple's developer tools works. Before, the docs asked for 3.11.
- README has one place to check, update and remove the plugin, and to fix a missing `python3`.
- Known problem: updating from an older copy can fail with “GitHub didn't say whether this is still the same repository”. [Two commands fix it](README.md#install-check-update-remove), and your lessons stay.

### Added

- Claude Haiku decides in the background what fixed rules cannot: rules in everyday words, and another way round after a failure. It is on by default, uses your own Claude account, and you are told once. `lesson judge off` stops it. Tested with 152 live calls. [Results and limits](docs/results.md#what-should-be-learned)
- A missing program with a replacement, such as `python3` for `python`, is learned at once.
- One lesson can belong to several skills: `--skill pptx,brand`. When several skills ran, a rule you state is linked to each of them.
- A rule typed after a slash command, such as `/design From now on…`, is saved.

### Improved

- Learning no longer holds up the end of a turn, and usually takes no extra turn by the main model. Tools that teach nothing no longer start a hook.
- Only the rule is saved, not the job in the same message. “From now on start every page in Figma. Build a pricing page for Acme” used to be saved whole, for every project.
- A rule you take back in the same message, or that contains a password or key, is not saved. For a password or key, Claude tells you.
- In a cloud session, whose disk may be temporary, Claude is asked to keep the lesson in its own memory too.
- A narrated film, *Less salt* (3:51), replaces the short workflow video on the homepage. A great cook who forgets “less salt” every night shows why your corrections get lost, with published numbers, and what changes when they are kept. There is also a 91-second cut to share.
- Claude is shown the skill's closest line on the same subject as your rule, even when the wording differs. In a replay of 145 real updates, alpha.4 quoted nothing. It now quotes a line in 105 of 290 cases, 75 of them real clashes. [Held-out results](docs/results.md#does-claude-hear-about-the-clash) are weaker.
- In `ask` mode, an update asks for a recheck only when a changed line shares two words with the lesson: 84 of 290, down from 250. Answers carry over unrelated updates.
- One hook process per event instead of two, with about 45% less CPU time. The hook configuration is 13 lines, down from 322.
- `bench/skill_history.py` replays the published history of popular skills. No account or model calls.

### Fixed

- A retry such as `curl -sk`, which switches off certificate checks, is no longer saved without your approval. The option was missed when joined to another one.
- The end-of-turn reflection showed a literal `{ask}` instead of telling Claude how to save a lesson it worked out itself.
- A retry that worked through a company proxy is now learned from `pip`, `npm`, `docker`, `uv` and similar tools. Before, only `curl`, `wget` and `git` worked, because the proxy address was mistaken for the destination.
- Skills between 64 KB and 256 KB, such as `claude-api`, are now tracked. They were silently ignored.
- Marking a lesson `covered` now silences it only in the current project, and only while the skill keeps that text. Before, it turned the lesson off in every project, and rolling the skill back did not bring it back.
- `keep` in one project no longer raises a false "was updated" notice in a project still on the older skill text.
- Removing a skill ends its coverage. Lessons on hold are never brought back by a rollback.

### Changed

- `review-result` must be run in the project that uses the skill. `list` has a new `here` field (`covered` or `recheck`), and `skills` counts covered lessons.
- Lessons retired by earlier versions stay off, because the project they were retired for was not recorded. `review SKILL` lists them and `approve ID` restores them.

## 0.5.0-alpha.4

### Changed

- Lessons apply to all projects by default. Say “in this project” or use `approve ID --project` to limit one. Existing lessons keep their scope.
- No approvals in normal use. A fix that was seen to work is used right away, and an inferred lesson once a second session shows it again. Fixes that weaken a safeguard, and lessons imported from a teammate, still wait for you. `lesson autonomy ask` brings approvals back.
- Skill updates settle themselves. If the new text states your rule, SkillRefit stops repeating it. If it clearly disagrees, Claude is told which line and to follow your rule. If a later version drops the line, the rule returns.
- Lines you typed into a skill file keep working after an update drops them.
- README and website lead with what Claude Code memory does not do. `bench/keep_demo.py` runs the example.

## 0.5.0-alpha.3

### Added

- Everyday corrections such as “you keep forgetting…”, “we don't use…” or “use … please” after earlier work now trigger a reflection. The limit of three per session is unchanged.
- When several skills run in one session, reflection lists them, and an instruction is no longer credited to only one of them.
- `bench/live_learning.py` tests the whole promise with a real model: correct once, open a fresh session, compare with native memory. No live results are published yet.
- [Roadmap](docs/skillrefit-next.md) with the gates for continuing.

### Changed

- Instructions saved from a chat now stay in the current project. Say “in all projects” or use `approve ID --global` to apply them everywhere. Existing global lessons are unchanged.

### Fixed

- A newer instruction puts the lesson it clearly contradicts on hold instead of delivering both. Project lessons overrule contradicting global ones.
- Changing a number or swapping a choice (“pnpm, not npm” to “npm, not pnpm”) is no longer dropped as a duplicate. Repeating a held instruction reactivates it.
- Requests limited to the current chat or task are no longer saved.
- Credentials written as sentences (“the password is …”) are scrubbed, including from the stored search words. Names such as `skill-creator-plugin` are no longer mistaken for keys.

## 0.5.0-alpha.2 (release candidate)

### Improved

- Self-learning recall recognizes additional guarded domain concepts and normalized abbreviations, while suppressing several ambiguous cues and explicit heading exceptions.
- New installations start with usage reporting and diagnostics off. Existing reporting choices are preserved; use `analytics status` or `analytics off` to inspect or change them.
- Prompt evidence is isolated by project, session and agent. Expired evidence cannot authorize a lesson. Unrelated skills with the same short name no longer match an ambiguous installed identity.
- Default hooks avoid importing reporting networking machinery when reporting is disabled or uninitialized. Lesson lookups avoid redundant scans and unnecessary reflection work.
- Simplified onboarding, added a native-memory comparison page and preserved advanced setup choices.

### Validation

- Reproducible offline quality checks, a budget-gated seeded live comparison (dry run by default), and a pre-push release runner.
- Marketplace and plugin manifests, website metadata and README version updated together.
- Pages deployment now runs regression, installer, contextual recall and documentation checks before publishing.

### Known limitations

- Recall is heuristic. Authored tests are not an independent holdout; additional probes still miss some paraphrases.
- Local hook p95 remains above the 50 ms target despite improvements. Timings are machine dependent.
- No live-model savings or output quality improvement is claimed; paid evaluation and independent user validation are deferred. Run the loopback integration gate on a host with local socket permissions before publishing.
