# Using SkillRefit alpha

[Eight public skill examples](skills.md) · [Interactive demo](https://haider1998.github.io/SkillRefit/#demo) · [Test results](results.md)

## Setup

Use Python 3.9+ with SQLite and the Claude Code CLI on PATH. The integration target is Claude Code 2.1.352. Follow the [quickstart](../README.md) from the clone. Run controls in the project you want to personalize. Register only projects you trust.

| Environment | Command used in this guide | Example |
|---|---|---|
| Windows PowerShell | Replace `"$refit"` with `py -3 $refit` after setting `$refit` to the full path of skillrefit.py | `py -3 $refit enable --adaptive` |
| macOS, Linux or WSL | Set `refit="/absolute/path/to/SkillRefit/skillrefit"` | `"$refit" enable --adaptive` |

Use `python` instead of `py -3` if that starts Python 3.9+ on your computer. Keep Python, Claude and your files in the same OS environment. WSL and native Windows have separate settings and stores. Other systems need a compatible Claude CLI and Python runtime and are unverified.

**Before enabling a project**, use `"$refit" analytics off` to make sure usage and diagnostic reporting are disabled across projects. [Reporting details](#analytics)

For the fastest start, run `python3 ~/SkillRefit/skillrefit.py quickstart` from a trusted project after cloning to your home directory. On Windows use `py -3 "$HOME/SkillRefit/skillrefit.py" quickstart`. This combines first-time activation with the per-session launcher. Existing settings are preserved.

Choose **one** option.

1. **Per session.** Run `"$refit" enable` and then `"$refit" start`. This loads the plugin using the clone. Supply ordinary Claude flags after `start`. The wrapper snapshots installed versions before startup. No permanent Claude settings change. The Windows launcher copies only the plugin into a temporary directory, binds its hooks to the current Python interpreter and cleans up on normal exit.
2. **Automatic loading.** Install at local scope once as described below. Start normally using `claude` in that project. The plugin reads the same private project store across fresh sessions. You do not have to resume the previous chat.

## Use it in the Claude apps

You can add SkillRefit to your Claude account, with no terminal:

1. Open [Claude's plugin page](https://claude.ai/customize/plugins).
2. Choose **Add**, then **Add marketplace**, and enter `haider1998/SkillRefit`.
3. Install SkillRefit.

[Claude's documentation](https://claude.com/docs/plugins/platform-support) says an account plugin also reaches Cowork, and Claude Code when you sign in with the same account. We tested installing it from a phone. Cowork is not tested yet.

| Where | What works |
|---|---|
| Claude Code | Everything in this guide |
| Cowork and the newer unified Claude experience | Hooks can run there, according to Claude's documentation. Files may not last between cloud tasks, so Claude is asked to use its own memory too |
| Ordinary Claude chat | Hooks do not run, so nothing is learned by itself. Ask Claude to remember a rule, and the skill saves it in Claude's own memory |

## Load automatically in one project

Use the [shell instructions](../README.md#load-automatically-in-this-project) or these Windows PowerShell commands from the cloned SkillRefit folder. The installed plugin requires a real `python3` executable on Claude’s PATH. If Windows only provides `py -3`, use the portable per-session launcher instead.

```powershell
$root = (Get-Location).Path
$refit = Join-Path $root "skillrefit.py"
Set-Location "C:\path\to\your project"
py -3 $refit enable --adaptive --learn-brief
claude plugin marketplace add $root --scope local
claude plugin install skillrefit@skillrefit --scope local
claude
```

Check the installation with `claude plugin list`. Open a fresh chat after updates. The launcher refreshes version inventory automatically. With an installed plugin, refresh after plugin updates using `claude plugin list --json | "$refit" inventory` or `claude plugin list --json | py -3 $refit inventory`. To stop automatic loading run `claude plugin uninstall skillrefit@skillrefit --scope local` from the project. This leaves the marketplace registration and learning data intact.

**Optional path memory.** Add `--remember-paths` to the enable command only in trusted projects. This records a readable project-relative filename such as `docs/guide.md` after a failed lookup and a verified edit of that filename elsewhere. A later invocation of the same skill must also match the filename or at least two topic words. Explicit paths and ambiguous matches take priority over a suggestion. A verified edit of the suggested file refreshes its identity after an atomic save. Moves, unverified replacements, conflicting destinations and linked paths can suspend the hint.

Hidden paths, many sensitive names and complex paths are excluded. Filters cannot guarantee confidentiality. Relative paths appear in local reports and can enter Claude’s normal context. To remove one use `forget RULE`. **Re-enabling without `--remember-paths` clears stored exact-location rules.** The default still supports general recovery hints. Disabling or uninstalling alone retains data.

The plugin uses [Claude Code command hooks](https://code.claude.com/docs/en/hooks) in exec form. SessionStart and PostModelSwitch select the model. UserPromptSubmit handles normal prompts. UserPromptExpansion handles direct skill requests. PostToolUse verifies edits and supplies scoped reminders after successful skill activation. Successful Bash tests and curl calls use native command filters. Successful curl calls are ignored outside workflow profiles. PostToolUseFailure monitors Bash, PowerShell, Read, Edit, Write and Skill errors. MCP success and failure hooks also run, with workflow learning limited to participating projects. Stop checks replies. StopFailure discards unfinished evidence. Start a fresh session after updating plugins.

## Four hands-on Claude Code examples

[Compare meeting notes, expense CSVs, model changes and pnpm projects](https://haider1998.github.io/SkillRefit/examples.html). From the clone, run `python3 bench/scenarios.py` or `py -3 bench/scenarios.py` on Windows to check the reminder and exception for each example. The examples use synthetic replies and scores, with no live model or third-party skill calls.

## Learning across chats

Enable `--adaptive` in auto mode and start each new session with the plugin in the **same project**. The local database survives closing Claude. Use `status` to find rule IDs and `why RULE` to inspect the evidence. Try `python3 bench/continuity.py` from the clone without a Claude account.

- **One explicit preference.** “From now on, for meeting recaps use headings Decisions, Next Steps and Owners.” One matching reply can start a project trial. “Actually, use headings Decisions, Next Steps and Owners” can also correct the previous task if it has a usable topic. Short reports need `--learn-brief`. This heuristic accepts selected clear statements and skips many ambiguous or temporary requests.
- **Ordinary requests.** One verified adaptive candidate can help once later in the same chat. If one skill was observed, a matching topic and the same skill can also preview it in a new chat. Candidate previews have a small use budget. A broader trial usually requires two independent examples. A reminder never counts as a second user request.
- **Different words.** Topic matching recognizes some English phrases such as “meeting minutes” and “meeting recap” or “trip costs” and “travel expenses”. For unfamiliar phrases, two independent corrections producing the same requested three or more labels in the same order and format with the same single skill can link two topic vocabularies. Only the topic hashes are linked. Literal output labels and identifiers must still match. This is bounded matching and can misinterpret similar tasks. There are no embeddings or background model calls.
- **Format choices.** When a single Claude Code AskUserQuestion asks about output format, SkillRefit can recognize an exact offered choice of JSON, CSV, Markdown table or Markdown headings. It checks the actual final reply and learns only the format on the matching topic. A normal project trial needs two independent examples. It ignores unsupported answers, free text outside the listed choices, multiple questions and multi-selects. The host may supply answers on a user's behalf. A format selection never grants tool permissions or creates an executable instruction.
- **In the middle of work.** A repeated failed input within five minutes can trigger a short diagnostic hint. Recognized stale edits, unavailable skills or mismatched package managers can get earlier hints. Up to two hints per main turn. Reported subagent failures have a separate limited retry history and cannot create project rules. Interruptions, permissions and many temporary errors are filtered.
- **After an autonomous fix.** A missing Read followed by a verified Edit with the same filename in another folder, or a reported stale edit followed by a successful correction to that file, can produce a `repair-` rule. One observed skill, a matching file on disk, a short time window and a completed turn are required. The hint follows that exact skill for up to two later sessions. Multiple skills make attribution ambiguous, so no file lesson is saved. An observed npm/pnpm test switch that succeeds and agrees with the manifest can separately start a package manager trial.
- **What stays out.** The plugin never runs a retry, changes permissions or saves executable fixes. By default, it stores a category and opaque IDs for file recoveries. With optional path memory it can also save the verified relative location. It never stores file contents for this purpose. Some failures occur before Claude emits a hook. A silent failure or a successful rerun alone cannot establish a reusable fix.

Inspect `stats` for repeat_failures, recovery_hints, verified_edit_repairs, verified_switches, verified_choices, location_reminders and skill_repair_reminders. Use `mode review` to keep new rules pending and silence automatic retry hints, `mode observe` for no delivery, or `pause` to stop processing. Up to 32 skill recovery rules can coexist. Recovery evidence ages out after 30 days. Held rules stay suspended until restored or forgotten.

## Share workflows across selected projects

Profiles are optional and local to this machine. Start with two trusted repositories. From each root, run the following commands using the launcher path from Setup. If the project already uses adaptive learning in auto mode, skip the first command. Re-enabling without your existing flags can reset options such as path memory.

```sh
"$refit" enable --if-new --adaptive
"$refit" profile join studio
"$refit" start
```

Choose a different profile name for each trust boundary. Every member can contribute lessons. A project can join one profile at a time. Existing project rules, file locations and chat histories stay separate. Observe, review, pause and disable stop profile learning and recall while preserving membership.

**Try a correction.** Ask a migration skill to plan database migrations. In the next turn say “Actually, include rollback steps.” If its short reply mentions rollback steps, ask the same skill to plan database migrations in the second repository. Try “Skip rollback steps this time” to suppress the reminder. Use `"$refit" profile list` to inspect what qualified.

The recognizer uses the observed skill name, task words and evidence. No per-skill registration is required. It handles short English preferences expressed with familiar verbs such as include, use, compare, validate, cite, preserve, report and group by. It cannot interpret arbitrary conversations or verify that Claude followed the reminder.

| What happens during normal work | What changes |
|---|---|
| “For model evaluations, always report confidence intervals.” | The preference applies to matching tasks with that skill. |
| “Always cite primary sources.” | A skill-wide preference follows that exact skill across member projects. |
| “Always use DuckDB.” followed by “Always use PostgreSQL.” | A replacement method supersedes the prior method for the same scope. Independent checks can accumulate. |
| “Whenever you build a website, use Figma or Google Stitch.” | A design task can match related words such as screen or landing page. This does not install or call a design tool. |
| “Please include rollback steps for database migrations.” | Two matching ordinary requests in separate sessions of one project within 30 days can establish the preference automatically. |

**Reuse between skills** is a separate choice. Run `"$refit" profile share ID` on a topic-specific preference to allow other skills to receive it in matching tasks. Run `"$refit" profile restrict ID` to reverse that choice. Skill-wide rules, broad design aliases, notes and tool repairs do not qualify. The matcher compares normalized topic words, requiring two matches when at least two are available. A replacement starts private to the skill again. Specific matches take priority over broad or transferred methods. Only a limited number of reminders fit in each event.

**Learning from tool failures.** When an MCP tool reports a missing field, SkillRefit compares the next MCP call against the failed call. The same tool must succeed within five minutes with exactly that field added and other inputs unchanged. A completed single-skill turn can then establish an automatic reminder about the field for 30 days. The reminder names the method and field and asks Claude to check the current schema. It never supplies the previous argument value. Ambiguous errors, sensitive fields, changed targets and failed retries do not qualify. This is evidence of a successful retry, not proof that the entire task succeeded.

- For a custom workflow, say “For this skill, always include a rollback plan.” Alternatively use “For this skill, remember: Include a rollback plan.” Use one short English sentence with letters, spaces and simple punctuation. Pending notes stay readable in the originating project until approved or discarded. Keep confidential information out of notes. Run `"$refit" profile list` there and review the text before using `"$refit" profile approve ID`. Approved notes can appear on any task using that exact skill. Several notes can coexist within a limited reminder budget.
- A completed turn must identify one skill through activation or direct expansion, or immediately follow a turn that identified one. Multiple skills make attribution ambiguous. Matching uses the full skill name including its namespace, stored as a digest. A renamed skill needs fresh evidence.
- **Proxy recovery** applies across skills in the same profile. A direct `curl -fsS https://example.org/status` failure with exit code 6 or 7 followed by a successful `curl -fsS --proxy "$CORP_PROXY" https://example.org/status` in the same turn within five minutes can establish a 30-day reminder. This example illustrates matching only. Follow company policy and never trigger a failure deliberately. The parser accepts a single flag group drawn from f, s, S, L including f, a simple HTTPS URL, and an explicit quoted HTTPS_PROXY, CORP_PROXY or COMPANY_PROXY variable after --proxy or -x. It compares target digests without storing raw URLs, commands, proxy values or responses. A successful retry suggests checking the approved proxy for later explicit external API or service requests. It cannot prove causation, configure networking or authorize access.

Inspect lessons with `"$refit" profile list`. Use `"$refit" profile forget ID` to remove a shared lesson for all members or discard a pending local note. Use `"$refit" profile leave` to disconnect this project without deleting data. Joining another profile switches membership. A profile holds up to 128 lessons and a project holds up to 32 pending notes. Remove unused entries to make room.

**Offline validation.** Run `python3 bench/workflow_transfer.py` from the clone. It uses the eight names and example tasks in the public skill guide to check positive transfer, one-off overrides, different namespaces and isolated profiles. It runs the actual hook scripts with simulated events and does not run third-party skill code or a live model.

## Try your own convention

Enable `--adaptive` once. Ask “For meeting recaps use headings Decisions, Next Steps and Owners.” Repeat with different notes in another new session. After matching replies, ask “Draft a team meeting recap.” Look for a `pattern-…` ID in `status`. Use that ID with `why`, `undo` or `forget`. The offline demo reproduces this sequence. More examples you can adapt follow.

| Task | Example preference |
|---|---|
| Studying | For study plans use headings Topics, Practice and Deadline. |
| Clothing design | For sample reviews use headings Fabric, Fit and Changes. |
| Finance | For expense reviews use CSV columns category, amount, currency. |
| Manufacturing | For quality checks use table columns Batch, Defect, Action. |
| Software | For checkout widgets use BlueBasket instead of LegacyCart. |

Short English prompts can supply labels in order, including a comma-separated list without a format keyword. A direct correction beginning with “Actually” can inherit the preceding topic. Matching output must use 2–6 short labels in JSON, CSV, a Markdown table or Markdown headings. Labels use simple ASCII words or identifiers. Code substitutions require a verified Edit. The ordinary two-example path requires distinct files and sessions. Pattern matching uses two shared topic words, or one plus a matching observed skill for a trial or active rule. It skips ties and many explicit overrides. Lexical matching can miss paraphrases or misunderstand intent. Matching output alone cannot establish satisfaction. Use review mode for sensitive work.

At most 48 patterns are stored per project. Two conflicting structured replies in different sessions suspend learned guidance. Failed or unverified turns cannot confirm a trial. SkillRefit never executes a learned command or edits a public skill.

To skip some duplicate reminders, optionally enable with `--adaptive --native-index /absolute/path/to/MEMORY.md` using the actual project index shown by Claude's `/memory`. This reads the first 200 lines up to 25,000 bytes at session start. A short inline fact like `meeting recap: Markdown headings Decisions, Next Steps, Owners` can suppress a matching reminder. Linked notes are never opened. Leave this off if native memory is disabled or you cannot confirm the path. The index path is stored locally. Re-enable without the option to clear it. Include all desired flags when re-enabling.

## Lessons

A lesson is one instruction in any domain: a preference, rule, fix, pitfall, recipe or fact. Lessons work without `enable` in projects where the plugin is installed. Use `--scope user` at install to cover all projects.

**Choose your trust boundary.** Ordinary projects use the 0.5 lesson engine, including global lessons and Claude Haiku. Projects explicitly joined to a workflow profile use the isolated deterministic profile engine instead. The general lesson hooks neither collect prompts nor recall global lessons in those projects. Leaving the profile restores general lesson hooks. Explicit lesson CLI commands still manage the separate 0.5 store.

**How one is created**

- A message with a sentence starting “From now on”, “Going forward” or “Remember:” saves the rule at once, for all projects. This also works after a slash command. The job in the same message is left out. Say “in this project” in the same instruction to limit it, or run `approve ID --project` later.
- An instruction limited to the moment, such as “in this chat only”, “for now” or “until I say otherwise”, is not saved.
- A command that fails and then works with an added option or environment variable is saved as a fix for all projects. So is a missing program with a replacement, such as `python3` for `python`. A fix that uses an option such as `--force`, `-k`, `--no-verify` or `sudo`, or discards work, such as `git reset --hard`, stays pending until you approve it.
- Anything else that may be worth keeping goes to Claude Haiku, described below.
- You add one: `python3 skillrefit.py remember "..." --when "words" --skill name`. For several skills, use `--skill a,b`.

**What is learned.** The test is one question: would this still hold if the job were a different one? “Use our brand font” would. “Make this one blue” would not.

**Which skill it belongs to.** All lessons live in one store, and a skill is a label on a lesson. If two skills ran, the lesson carries both labels and is shown when either runs. A label never hides a lesson: it is still found by its topic when no skill runs.

**Three steps, cheapest first.**

1. **Fixed rules** decide at once, for free. If they settle the message, nothing else runs.
2. **Claude Haiku** decides the rest in the background, after Claude has answered. It is on by default.
3. **Claude itself** gets one extra turn if Haiku cannot run, at most three per session. Haiku is then left alone for a day.

**When Haiku is asked.** After a message when a skill has run in the session, when the message looks like a correction or a rule, or when it is short and resembles requests from two earlier sessions. Also after a command or tool failed before something else worked. One call per turn at most. None in `claude -p` runs.

**What Haiku gets.** Your message, without pasted text, the names of the skills, your two previous messages, up to five rules already saved, and up to six earlier requests that resemble it or went to the same skills. Those can come from other projects. After every five or more sessions with new requests, it also gets your short requests from up to 40 sessions of the last week, to find what you keep asking for. After a failure: what was tried, the start of the error, up to three commands that worked, and up to five earlier fixes. Known passwords and keys are removed first, by pattern, so one can be missed. The call runs through your own Claude Code sign-in and counts toward your usage. SkillRefit names the model only as `haiku`, so Claude Code picks the newest one.

**What its answer can do.** A rule you stated is used at once. One answer can hold up to three fixes. A fix is used at once in this project only if every command it quotes was really run and one of them worked. It applies everywhere when a second session shows it again. A habit is used once it shows in three sessions, unless it pushes, publishes, sends or deletes something. Anything else waits.

**How a lesson comes back**

- **At the start of a session** Claude gets a list of your lessons, up to about 3,000 characters.
- **When a skill runs** Claude gets the lessons linked to it, and is told to follow them where the skill says otherwise.
- **When a request clearly fits**, Claude gets a reminder. That takes two matching words, or one you chose with `--when`.
- **When it may fit**, Claude is offered up to 5 lessons it has not seen in the session and decides itself. Haiku's search words help to find them.

**Turn it off.** `lesson judge off`, or ask Claude to do it. `lesson judge` shows whether the last call worked. `SKILLREFIT_REFLECT=off` stops steps 2 and 3. A message that was not answered yet is kept locally for up to seven days and then removed.

Inside a Claude Code session, a lesson counts as yours only if it quotes words you typed. Otherwise it stays pending until Claude sees it again in a different session. Lessons apply to all projects unless saved with `--project`.

**Autonomy.** `lesson autonomy ask` makes SkillRefit ask before using any inferred lesson or fix, and before settling a skill update. `lesson autonomy auto` is the default. Lessons imported from a teammate always need approval.

**When lessons disagree.** A newer lesson holds an older one in the same scope if both cover the same subject with a different choice (tabs or spaces, npm or pnpm), number, or “always” and “never”. Claude is told what was replaced, and `approve ID` brings it back. A narrower lesson, such as npm only for publishing, counts as an exception and both stay. Lessons that look similar are reported and kept. A project lesson overrules a contradicting global one in that project only.

**Lessons from earlier versions** keep their scope, so previously saved global lessons still apply everywhere. Check them with `list`. They are also not scrubbed again: use `forget ID` on any that contain a credential. Linked worktrees are separate projects, so a lesson limited to one does not reach the others.

### The lessons panel

Type `/lessons` in Claude Code. A panel opens beside the chat with the lessons for all projects and for this one. In a narrow terminal it sits above the prompt. The pictures show example lessons in a terminal.

<img src="images/lessons-panel.png" width="640" alt="Lessons in use, sorted by most reused, each with a bar, its reuse count, where it came from, and Edit and Forget buttons.">

**Add or edit.** Type a lesson at the top and press Enter. *Edit* opens the text in place and lets you choose all projects or only this one. What you type counts as yours and applies at once, after the same checks as any other lesson.

<img src="images/lessons-edit.png" width="640" alt="A lesson open for editing, with a choice of where it applies and Save and Cancel buttons.">

**Waiting lessons.** Claude worked these out by itself. Each is used once a second session shows it again, or when you press *Use it*.

<img src="images/lessons-waiting.png" width="640" alt="Two waiting lessons that Claude worked out, each with Use it, Edit and Forget buttons.">

**Forget.** This deletes the lesson and its counts. *Undo* brings both back until the panel shows another message.

**How often it was reused.** SkillRefit counts each time it gives a lesson to Claude, usually once per session. It does not show that Claude followed it or that the answer got better. The total covers a lesson's whole life. *This week* (the last 7 days), last use and number of projects are counted from 0.5.0-alpha.7 on. For this it keeps one local count per lesson, day and project for a year, with the project stored as a hash.

### Lesson commands

**Commands** (`python3 skillrefit.py lesson <command>` from a clone, or `python3 ~/.local/share/skillrefit/lessons/cli.py <command>` after a plugin install. On Windows the script is `%LOCALAPPDATA%\SkillRefit\lessons\cli.py`)

| Command | Effect |
| --- | --- |
| `status` | Show whether SkillRefit runs here, the lesson count and where data is kept |
| `list [--pending]` | Show lessons and their status |
| `approve ID... [--global\|--project]` | Activate pending, held or retired lessons, and set where they apply |
| `autonomy [auto\|ask]` | Learn without approvals, or ask first |
| `forget ID...` | Delete lessons |
| `feedback ID helped\|harmed` | Two harmed votes, outnumbering helped, put a lesson on hold |
| `judge [on\|off]` | Let Claude Haiku decide what fixed rules cannot. On by default |
| `skills` | List installed skills, lesson counts and pending rechecks |
| `review SKILL` | Show a skill's lessons and its latest change |
| `review-result ID keep\|covered` | Keep a lesson after an update, or silence it in this project while the skill keeps its current text |
| `adopt SKILL` | Save lines added to a skill file as pending lessons. After an update drops them, this happens by itself |
| `sync agents-md\|skill` | Write lessons for other agents |
| `export FILE`, `import FILE` | Share project lessons; imports stay pending |

**Skill tracking.** SkillRefit reads skills from `.claude/skills` and `.agents/skills` in the project and your home, and from installed Claude Code plugins. It never writes to them. It compares content, so a change without a new version number is noticed too. The covered-by-the-skill hint in `review` compares words only, so read both before marking a lesson covered.

**Covered lessons.** An answer applies to the project you run it in and to the exact skill text installed there. Roll the skill back, remove it, or install an update that touches the same subject, and the lesson returns. A new review is requested only when a changed line shares two words with the lesson. Otherwise your earlier answer carries over. `approve ID`, `review-result ID keep` or stating the instruction again also ends coverage. SkillRefit notices a changed skill file at the next session start or when the skill is used. A covered lesson is still active, so `sync` and `export` include it. Lessons retired by 0.5.0-alpha.3 or earlier stay off until you `approve` them.

## Local controls

| Command after `"$refit"` | Effect |
|---|---|
| `enable [--adaptive] [--remember-paths] [--native-index PATH] [--mode auto\|observe\|review] [--learn-brief] [--example PATH]` | Enable at the current root. Default mode is auto. Omit --learn-brief to turn off new length checks. |
| `example PATH` | Register the trusted DataGrid import for this project. A different import resets learned UI rules. |
| `mode observe` | Record eligible evidence without delivering guidance. |
| `mode review` | Keep new candidates pending. Existing approved or trial preferences can still be delivered. |
| `mode auto` | Allow new verified candidates to enter trials. |
| `stats` | Local counts for processed events, failures, timed tools, aggregate tool milliseconds, reminders, bytes and native matches. Missing counters mean zero. Tool time excludes hook overhead. |
| `status`, `why RULE`, `export` | Print JSON including learned labels. Export is a report, not a restorable database backup. |
| `approve RULE` | Directly activate an existing pattern or repair ID or one of grid, compact, brief, npm or pnpm. Package manager must match the manifest. |
| `undo RULE`, `restore RULE` | Hold one rule or restore its previous state while history is available. |
| `forget RULE` | Delete the rule, supporting evidence, evaluations, links and pending session state. SkillRefit can learn it again from new evidence. |
| `pause`, `resume` | Stop or resume processing for this project. |
| `disable` | Stop processing until the next enable. Keeps stored preferences. |

`/skillrefit:manage` is an optional explanatory skill. Use the terminal controls for deterministic, model-free management. The management skill itself uses normal Claude inference. Always run management commands in the registered root. A nested Git project or another registered root is a separate scope. Linked worktrees are independent.

## What counts as evidence

- **UI.** Supply an existing compact table in a literal `admin` directory below your project. A supported example contains `import { DataGrid } from "@acme/ui"` and one `<DataGrid density="compact" />`. The project can use its own import path. Simple default imports are supported too. Complex re-exports, wrappers, aliases and dynamic prop expressions can be missed.
- **Prompt.** Try “Use compact DataGrid for admin tables” or “Make it compact” immediately after an admin table request. Each observation needs a matching Claude Edit or Write in another admin TSX or JSX file with the approved import before Stop. Editing through Bash does not count. The template check is syntactic. It does not render the app or prove user acceptance.
- **Package manager.** “Please use pnpm to install dependencies” needs an explicit `packageManager` such as `pnpm@10.1.0` in package.json and no conflicting supported lockfile. Future dependency requests can receive the reminder. A matching successful `pnpm test` or `npm test` can verify follow-up delivery.
- **Report.** “Please keep the final summary brief.” is recognized with `--learn-brief`. A returned final message up to 400 characters and three lines qualifies as corroboration. Length alone cannot measure usefulness. Explicit detail requests suppress the report preference.
- **Failures.** A failed and then successful exact `pytest`, `python3 -m unittest`, `npm test` or `pnpm test` in one session increments a possible-repair counter. Interruptions and common environment failures are filtered where identifiable. No commands are learned or run from these events.

Ordinary trials use two distinct supported sessions. Ordinary UI trials also require two distinct files. See the faster paths above. Two independent matching follow-ups confirm a trial. A trial without enough verification is held at the next eligible use after five deliveries. Active learned guidance is held after 30 uses without corroboration. Explicit declarations do not age out. Negative and ambiguous prompts can suppress all reminders.

SkillRefit cannot conclusively tell a person from an unmarked automated prompt. It skips marked synthetic inputs, subagent preference votes and several forms of pasted or ambiguous text. Treat candidate evidence as a heuristic. Use review mode where a false preference matters. The engine renders short templates with validated labels. No project files or installed skill sources are edited by the engine.

## Version checks

Each rule can link to several observed plugin names. A changed installed version invalidates affected model comparisons on the next successful inventory refresh. Disk version and live behavior can differ. There is no automatic upstream downgrade. Only the next matching prompt can receive adjusted guidance. An earlier reminder can still exist in a resumed conversation.

The optional operator command `"$refit" evaluate compact --model MODEL_ID < scores.json` consumes a JSON array. Each row needs a case name, kind (`positive` or `exception`), and booleans `base` and `advice` for whether the task passed without and with the reminder. Provide two different positive tasks and an exception at least twice each. For the exception, passing means the unrelated task was respected. Supply independently measured results. The engine cannot verify their provenance or run model comparisons itself.

If base passes where advice fails, suspend the reminder for that observed model and configuration. If both pass every time, suppress the redundant reminder. Otherwise record useful or unresolved. Missing model metadata prevents model-specific suppression. Explicit approval resets the rule's comparisons. Inventory uses plugin names and versions, not a complete semantic diff of upstream files.

## Data and recovery

Windows uses `%LOCALAPPDATA%\SkillRefit` and relies on your profile permissions. Use a private directory with restricted Windows access controls. The plugin does not audit Windows ACLs. The Unix default is `~/.local/share/skillrefit`. To isolate an experiment, set `SKILLREFIT_HOME` to a new absolute path outside the project for both CLI and Claude. On Unix existing directories must be owner-only (0700). Set `SKILLREFIT_OFF=1` before launching Claude to bypass all hooks. Local SQLite is not encrypted. Store it on an appropriately protected device.

The store contains rule states, decisions, counts, coarse test types, timestamps and truncated SHA-256 identifiers for projects, prompts, sessions, model names, files and plugins. Digests are pseudonymous, not anonymous. Adaptive mode stores readable candidate labels, code identifiers, hashed words and optionally the native index path and verified project-relative locations. Word hashes can be guessed. Use non-sensitive labels. Workflow profiles store a readable profile name, short preference phrases, tool method and field names, evidence categories and explicitly proposed or approved note text. Topic words and skill routes are hashed. Use non-sensitive phrases and trusted MCP servers. Automatic filters cannot detect all confidential data. The pattern and profile engines do not save file bodies or transcripts. Hooks process event inputs up to 256 KiB and read selected files up to 128 KiB. Session and duplicate records age out after seven days, correction evidence and repair records after 30, history after 90. Cleanup runs on use. Current decisions can persist until forgotten.

**Lessons store more.** `lessons/lessons.db` holds readable lesson sentences, scrubbed commands, the last ten prompts of each session (scrubbed, cut at 600 characters, removed after seven days of inactivity) and a copy of each installed skill's text, up to 64 KiB each. Scrubbing is pattern based and can miss a secret. None of this is sent in analytics.

To clear **all projects**, close active sessions and remove the dedicated data directory using your file manager after checking its contents. Uninstall and disable leave the data intact. If a database is locked, too large or incompatible, the hook stays silent. Use `status` for diagnostics. The CLI never needs repository write permissions to operate on a registered project.


## Analytics

Usage and diagnostics are **off for new installations**. Previously configured reporting continues unchanged, including installations created under the old default. The setting applies across projects sharing a SkillRefit data directory. Use the launcher from a trusted checkout. Existing settings, including a previous opt-out or a usage-only choice, are preserved.

```sh
python3 skillrefit.py analytics status
python3 skillrefit.py analytics on https://skillrefit-analytics.skillrefit-haider1998.workers.dev/analytics
python3 skillrefit.py analytics on https://skillrefit-analytics.skillrefit-haider1998.workers.dev/analytics --diagnostics
python3 skillrefit.py analytics off
```

Explicitly running `analytics on` creates a random installation ID and attempts an `install` event. Normal project activation and hooks do not initialize reporting. A marketplace download alone is invisible to SkillRefit. The first processed user prompt each UTC day in an enabled, unpaused project triggers an `active` event in a separate process. Failed reports can retry on a later prompt. The collector uses the day it receives the report. It counts an active ID even if the initial install report failed. The payload contains the ID and event, plus the plugin version for activity and diagnostic events when diagnostics are enabled. It excludes prompts, replies, session IDs, project names, paths and file contents. The network endpoint sees the connection IP.

Use `analytics on` without `--diagnostics` for usage-only reporting. Add `--diagnostics` to enable optional diagnostics, which include the plugin version and the following categories. Each category is reported at most once per UTC day per installation, even if it occurs in multiple projects.

| Category | What happened |
| --- | --- |
| `hook_error` | The hook caught an exception while opening a registered project or processing an event. |
| `store_error` | SQLite raised an error, including temporary contention. |
| `mismatch` | SkillRefit suspended a rule after two mismatching structured outcomes. |
| `unverified` | A trial ended without enough verification. |
| `undo` | A user suspended a preference with the undo command. |

Ordinary Claude tool failures stay local. A suspended rule can reflect changing preferences. A hook that never starts or gets killed cannot report its own failure. For these cases, run `python3 /path/to/skillrefit.py diagnose` from the project before and after a prompt. The local summary includes the version, mode, enabled and paused state, adaptive setting and aggregate counts. Review it before sharing a fictional reproduction in a [public issue](https://github.com/haider1998/SkillRefit/issues/new?template=feedback.md).

Turning reporting off removes the local ID and stops future reports. Previously received records remain with the operator. Turning reporting back on creates a new ID. Set `SKILLREFIT_ANALYTICS=off` to suppress reporting for a process and its children. The offline tests and demos use this setting. Disabling a project or uninstalling the plugin leaves the shared setting intact. Use `analytics off` before setup or at any time to persist the choice.

### Cloudflare Workers and D1

The official collector runs on Cloudflare. Maintainers can query its private reports from `tools/cloudflare` with the local deployment configuration and an authorized Wrangler session.

```sh
npx wrangler d1 execute skillrefit-analytics --config wrangler.local.toml --remote --command="SELECT * FROM usage_stats"
npx wrangler d1 execute skillrefit-analytics --config wrangler.local.toml --remote --command="SELECT * FROM diagnostic_stats"
npx wrangler d1 execute skillrefit-analytics --config wrangler.local.toml --remote --command="SELECT * FROM release_stats"
```

To run your own collector, deploy it separately with [Wrangler](https://developers.cloudflare.com/d1/get-started/) from a trusted checkout. Run these commands from `tools/cloudflare` with Node.js and npm installed.

```sh
npx wrangler login
npx wrangler d1 create skillrefit-analytics
```

Copy `wrangler.toml` to `wrangler.local.toml` and replace the placeholder in the local copy with the returned database ID. Keep the existing DB binding. Then run

```sh
npx wrangler d1 execute skillrefit-analytics --config wrangler.local.toml --remote --file=schema.sql
npx wrangler deploy --config wrangler.local.toml
npx wrangler d1 execute skillrefit-analytics --config wrangler.local.toml --remote --command="SELECT * FROM usage_stats"
npx wrangler d1 execute skillrefit-analytics --config wrangler.local.toml --remote --command="SELECT * FROM diagnostic_stats"
npx wrangler d1 execute skillrefit-analytics --config wrangler.local.toml --remote --command="SELECT * FROM release_stats"
```

Share the deployed HTTPS address with `/analytics` appended. The Worker accepts only reports. Read the private views through Wrangler or the D1 console. Worker observability is disabled in the configuration. A daily job removes activity and diagnostics older than 30 days. Hashed installation IDs and first-seen dates remain for lifetime counts. The diagnostic view shows affected installations and installation-days by version and category. The release view counts active installations by version over 30 days and how many of those installations reported each category. It excludes activity without a version. One installation can appear under multiple versions on different days.

### Using the data to improve SkillRefit

Review the three views weekly and after each release. Record aggregate totals and the date in a private release log before the rolling window expires. Compare weekly and monthly use, and track how many installations were active on two or more days in the past week. For each version, divide the affected count by active installations in that version. Keep the raw counts alongside each rate, especially with few users.

Start with recurring hook or storage errors. Match them to public reports and reproduce the behavior with a fictional example. For mismatches, unverified trials and undo, check whether the reminder was wrong or the user's preference changed. Add a regression case before changing the rule. Compare the next release against the same scenario and its subsequent reports. The collector does not send rules back to users or change their local preferences.

### Self-hosted Python collector

On a trusted server, choose a private database path outside the checkout and start the collector. Run the second command separately to view totals.

```sh
python3 tools/analytics.py serve /private/path/metrics.sqlite3
python3 tools/analytics.py stats /private/path/metrics.sqlite3
```

Forward only HTTPS POST requests for `/analytics` to `http://127.0.0.1:8765/analytics` through a reverse proxy. Disable access and body logs for that route, enforce a 128-byte body limit, and configure rate limits and timeouts. Publish the trusted URL alongside the consent instructions. The collector stores hashed IDs and first-seen dates indefinitely. It prunes activity and diagnostics older than 30 days on receipt of a valid event.

The report counts unique reporting installations, new IDs over 30 days, active IDs over 7 and 30 days, and IDs active on at least two distinct days in the last 7 days. Windows include today. These figures exclude users who decline reporting. A person can have several IDs and a shared installation can represent several people. The public endpoint accepts anonymous reports, so fabricated IDs can inflate counts.
