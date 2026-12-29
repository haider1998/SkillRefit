# Changelog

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
