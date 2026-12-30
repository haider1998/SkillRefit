# SkillRefit — Self-learning AI skills for Claude Code

**Correct Claude once. Your skills remember.** SkillRefit learns how you work while you work, and gives your rules back in new chats, new projects and after skill updates. Skill files stay untouched, and there is nothing to approve or maintain.

[Interactive demo](https://haider1998.github.io/SkillRefit/#demo) · [Source and full documentation](https://github.com/haider1998/SkillRefit) · [Validation results](https://github.com/haider1998/SkillRefit/blob/main/docs/results.md)

## Installation

You need Claude Code 2.1.292 or newer and `python3` 3.9 or newer.

```sh
claude plugin install skillrefit --marketplace https://haider1998.github.io/SkillRefit/marketplace.json
```

Open a new Claude Code session and work as usual. The first one says “SkillRefit is on”. Type `/lessons` to see, edit and add what it learned, and `/skillrefit:manage` to check that it runs. Add `--scope local` for one project only. [Update, remove and fix problems](https://github.com/haider1998/SkillRefit#install-check-update-remove).

This covers lessons and skill updates. The optional pattern engine needs more setup. To try it without installing, use the launcher from a clone. It activates adaptive learning and preserves existing project settings:

```sh
git clone https://github.com/haider1998/SkillRefit.git ~/SkillRefit
python3 ~/SkillRefit/skillrefit.py quickstart
```

On Windows PowerShell, clone to `"$HOME/SkillRefit"` and use `py -3 "$HOME/SkillRefit/skillrefit.py" quickstart`. Follow the [project-local marketplace setup](https://github.com/haider1998/SkillRefit#load-automatically-in-this-project) to enable the adaptive engine and configure Claude's Python executable. Do not load both the marketplace installation and the launcher in the same session.

## Usage

Say “From now on, …” once. It is saved for every project, and Claude confirms it in one line. The steps below use the optional pattern engine, so enable that first.

1. During normal work, ask Claude to use three headings for a meeting recap: Decisions, Next Steps and Owners. Confirm the result uses them.
2. Start a fresh Claude session in the same project and ask for another meeting recap without repeating the convention. SkillRefit can supply the relevant reminder.
3. Ask for plain text instead. A direct exception takes priority over a learned format.

SkillRefit can also capture supported corrections and successful recoveries, such as switching from a failed test command to the package manager declared by the project. It does not guarantee that every preference or paraphrase will be captured or recalled.

Use `/lessons` to manage your lessons in a panel, `/skillrefit:manage` to check that it runs, and the `remember` skill to save a lesson by asking. From a clone you can also run `python3 ~/SkillRefit/skillrefit.py status`, `lesson list` or `pause` from the project. [Full command reference and removal instructions](https://github.com/haider1998/SkillRefit/blob/main/docs/usage.md).

## Demo and visuals

![Demo illustration: matching replies create a local trial, a fresh recap gets the preference and an unrelated request gets no reminder](https://haider1998.github.io/SkillRefit/learning.svg)

Try a reproducible replay against the actual hooks without a Claude account or API key:

```sh
git clone https://github.com/haider1998/SkillRefit.git
cd SkillRefit
python3 bench/demo.py
```

The demo uses sample replies in a disposable project and undoes the learned convention at the end. It is not a live-model benchmark. Explore [additional coding and design workflow replays](https://haider1998.github.io/SkillRefit/#demo).

## Local data, hooks and safety

- Usage and diagnostics reporting are off for new installations; existing settings are preserved. To explicitly disable reporting, run `python3 ~/SkillRefit/skillrefit.py analytics off` before setup.
- Hooks never approve, block or rewrite a tool call. They run local Python scripts in response to Claude lifecycle and tool events. They observe supported Bash, file-edit and other events to capture verified workflow experience; inspect the [hook manifest](https://github.com/haider1998/SkillRefit/blob/main/plugins/skillrefit/hooks/hooks.json) before installation.
- Lessons, installed skill text and scrubbed recent prompts are stored locally. Relevant reminders enter the normal Claude context. Scrubbing is pattern-based; review stored lessons and avoid using sensitive real data in examples.
- When fixed rules cannot decide what to learn, your message and what failed before something worked go to Claude Haiku through your own Claude account. Every few sessions, so do your short requests of the last week, to notice what you keep asking for. To stop this, ask Claude to “turn off Haiku in SkillRefit”, or run `lesson judge off` from a clone. If Haiku cannot run, Claude may take an extra turn. `SKILLREFIT_REFLECT=off` disables both; `SKILLREFIT_OFF=1` disables SkillRefit hooks. Lessons that Claude infers itself are used once a second session shows them again. Fixes that weaken a safeguard need your approval.
- SkillRefit is an alpha project. Offline tests do not establish live-model accuracy, token savings or production security. [Privacy, retention and recovery](https://github.com/haider1998/SkillRefit/blob/main/docs/usage.md#data-and-recovery).

## Feedback and license

Apache-2.0. [Report a first-session result](https://github.com/haider1998/SkillRefit/issues/new?template=first-session.md) using fictional examples only. Contributions and independent recall cases are welcome.
