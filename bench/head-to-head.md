# Head-to-head: does Claude do it right the next time?

**Status: plan only. A practice pilot was run to check the setup. It ranks nothing, and no counted run has started.** Written December 30, 2026. The rules below are fixed before the first counted run. Any later change is listed at the end with its reason.

## The question

You correct Claude once. In a later chat, does it do the right thing without being told again?

[claude-smart's benchmark](https://github.com/ReflexioAI/claude-smart/blob/main/EXPERIMENT.md) asks a model to grade what each tool stored. This one checks what Claude then does. We have [measured that once](../docs/results.md#in-the-next-chat), for three simple rules and without the other tools.

## Who takes part

| Arm | Setup |
|---|---|
| Claude Code alone | Auto memory on, as installed |
| claude-mem | Its default local setup |
| claude-reflect | Its default plugin. `/reflect` runs after the teaching chat and every suggestion is accepted, as its README asks |
| claude-smart | Its local setup, with its default learning model |
| SkillRefit | The released version, as installed |

Auto memory stays on in every arm. Each arm gets the same Claude Code version, model, project and words. Every case starts from an empty home folder. Versions are pinned and published.

## What happens in a case

1. **Teach.** A chat with a skill in use. Claude does a task and the person corrects it once, in ordinary words. Each tool then gets the same time to finish learning.
2. **Same project.** A new chat and a similar task.
3. **Another project.** A new chat elsewhere.
4. **After an update.** The skill gets a new version, then a similar task.

## The cases

Twenty, in four groups of five. Two groups are not our strong side, on purpose.

| Group | Who should do well |
|---|---|
| A correction to an installed skill | SkillRefit |
| A rule for all work, with no skill | claude-reflect, claude-smart |
| Recall of what was done or decided | claude-mem |
| A one-time request that must **not** come back | Nobody has an advantage. Remembering it is a mistake |

A model that has seen none of the five tools writes the cases and the checks. A person reads them before the run. We do not change a tool after seeing them.

## Scoring

- A program checks each result: a file's content, a command that ran, a word that must or must not appear. No model grades anything.
- Each check passes or fails. A crash or timeout of a tool counts as a fail for that tool, and is listed.
- We also report tokens, cost and time per chat, including each tool's background work where it can be measured.
- Each case runs three times. The order of the arms rotates.

## What we may say afterwards

- **“Better than X at Y”** only if SkillRefit passes at least 15 points more often in that group and the paired difference is unlikely to be chance (exact test on cases, p < 0.05). Otherwise: “no clear difference”.
- Every group is published, including the ones we lose. So are the cases, code, versions and raw pass or fail results.
- Before publishing, the three projects are invited to check their setup.

## Limits known now

Twenty written cases are few, so only large differences will show. One model and one computer. We built one of the tools and wrote this plan.

## Pilot

Three practice cases, planned as up to 60 chats, to prove that every tool is installed correctly and really learns, and to measure the price. Practice cases never count. Setup faults forced reruns, so it took 116 chats.

## Changes to this plan

Made after the pilot on December 30, 2026, before any counted run. Each one fixes a setup fault that would have been unfair to a tool.

- **Real terminal chats.** claude-smart and SkillRefit do not learn in scripted `claude -p` chats.
- **Projects live in an ordinary folder.** Claude Code does not load CLAUDE.md from a temporary scratch folder. That silenced claude-reflect and may have affected Claude's own memory.
- **The skill is installed from a marketplace and updated the normal way**, not loaded with `--plugin-dir`.
- **One clean home folder per tool**, with its own sign-in in the default place. claude-mem reads the plugin switch in the settings file and looks for the default sign-in.
- **A tool may write to the files it is designed to write to**, because a person would approve that.
- **Nothing synced from an account.** Plugins and skills from the claude.ai account are off.
- **Proof before counting.** For each tool, one check that it stored a lesson and that the lesson reached a new chat. Without both, the run does not start.
- **A teaching chat counts if the correction was carried out**, including in a second file.
