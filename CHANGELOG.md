# Changelog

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
