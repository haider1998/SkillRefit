# Where SkillRefit goes next

**Goal.** The way you customize AI skills should survive the next chat, the next skill update and the next model, with almost no effort from you.

## The original idea, checked against December 2026

| Part of the idea | Already available elsewhere | SkillRefit today | Still open |
|---|---|---|---|
| Learn from corrections during normal work | [Claude Code auto memory](https://code.claude.com/docs/en/memory), [Codex memories](https://developers.openai.com/codex/memories), [claude-reflect](https://github.com/BayramAnnakov/claude-reflect) | Explicit instructions save at once. Ordinary corrections trigger one reflection. | Proof that a live model writes useful lessons |
| Handle several skills in one job | Rarely addressed | One store. A lesson can be linked to several skills and is shown when any of them runs | Proof on real use with several skills |
| Keep customizations when a public skill updates | Rarely addressed. Most tools edit the skill file, which an update replaces | Lessons live outside skills. An update is compared with them and clashes go to Claude | Recheck automatically by replaying an example |
| Learn from failures | Partly in auto memory and [claude-mem](https://github.com/thedotmack/claude-mem) | A verified fix is saved, unless it weakens a safeguard | Wider coverage than package managers, paths and options |
| Drop advice a newer model no longer needs | Not found in the tools reviewed | Manual scores in the pattern engine only | Automatic with and without comparison |
| Low cost | Varies | No model calls except reflection, at most three turns a session, and an optional background check that is off by default | Measured tokens and time per correction avoided |

Remembering is becoming a built-in feature. **Knowing whether a customization still works is not.** That is where this project should compete.

## Position

> Claude remembers your project. SkillRefit personalizes your skills.

Do not compete on remembering. Memory tools store what you said. [SkillOpt-Sleep](https://microsoft.github.io/SkillOpt/docs/sleep/) improves a skill against held-out tasks. SkillRefit should protect a person's own rules while skills and models change underneath them.

## Order of work

1. **Prove the basic promise.** `bench/live_learning.py` corrects Claude once, opens a fresh session and compares native memory with native memory plus SkillRefit.
2. **Lesson with an example.** Store a small, scrubbed example and a check next to each lesson.
3. **Update check.** The text comparison is done and needs nobody. Next, replay the examples to catch what words miss.
4. **Model check.** When the model changes, run each example with and without its lesson. Suggest retiring lessons that make no difference.
5. **Enforce what can be enforced.** Offer to turn “never push to main” into a blocking hook, since memory is only advice.
6. **Other agents.** Run the same checks in Codex and Copilot once they work in Claude Code.

One engine, not two: fold the pattern engine into lessons before step 2.

## Gates

| Gate | Continue if | Otherwise |
|---|---|---|
| Live learning, at least 30 paired cases | SkillRefit follows clearly more corrections than native memory, with no more wrong reminders | Stop building capture. Keep steps 2 to 4 on top of native memory |
| Pilot with 10 people over four weeks | 5 or more still use it in week four | Interview the people who left before adding features |
| Update check on 10 real skill updates | It finds at least one broken or redundant rule that the person agrees with | Treat the problem as too rare for a product |

## Open source

Stay Apache 2.0. A tool that reads prompts and runs hooks has to be inspectable to be trusted, and people adopt developer tools by trying them alone first. If the pilot succeeds, the part a company might pay for is shared: team rule sets, approval history and scheduled checks across many repositories. Nothing an individual uses should move behind a payment.

Measure people who stay, not stars.
