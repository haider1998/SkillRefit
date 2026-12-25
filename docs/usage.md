# Using SkillRefit alpha

## Setup

Use macOS or Linux with Python 3.11+ and Claude Code CLI. Run `refit="/absolute/path/to/SkillRefit/skillrefit"` in your shell. Keep the clone available. Use the CLI in the root of the project to personalize. Register only projects you trust.

Choose **one** option.

1. **Per session.** Run `"$refit" enable` and then `"$refit" start`. This loads the plugin using the clone. Supply ordinary Claude flags after `start`. The wrapper snapshots installed versions before startup. No permanent Claude settings change.
2. **Local marketplace.** From the SkillRefit clone run `claude plugin marketplace add "$PWD"` and `claude plugin install skillrefit@skillrefit`. In your project run `"$refit" enable` and start a new normal CLI session. To refresh inventory between sessions use `claude plugin list --json | "$refit" inventory`. To remove the installation use `claude plugin uninstall skillrefit@skillrefit`. The local data store survives uninstall.

The global installation still starts hook processes in other projects, but they emit no reminders or records until enabled. The per-session option minimizes this overhead. Newer commands may differ by host. The plugin uses the common SessionStart, UserPromptSubmit, PostToolUse, PostToolUseFailure and Stop events. Direct slash command names are inferred when visible in prompt text. The alpha does not register UserPromptExpansion or PostModelSwitch. Start a fresh session after changing models or updating plugins.

## Local controls

| Command after `"$refit"` | Effect |
|---|---|
| `enable [--mode auto\|observe\|review] [--learn-brief] [--example PATH]` | Enable at the current root. Default mode is auto. Omit --learn-brief to turn off new length checks. |
| `example PATH` | Register the trusted DataGrid import for this project. A different import resets learned UI rules. |
| `mode observe` | Record eligible evidence without delivering guidance. |
| `mode review` | Keep new candidates pending. Existing approved or trial preferences can still be delivered. |
| `mode auto` | Allow new verified candidates to enter trials. |
| `status`, `why RULE`, `export` | Print sanitized JSON. Export is a report, not a restorable database backup. |
| `approve RULE` | Directly activate one of grid, compact, brief, npm or pnpm. Package manager must match the manifest. |
| `undo RULE`, `restore RULE` | Hold one rule or restore its previous state while history is available. |
| `forget RULE` | Delete the rule, supporting evidence, evaluations, links and pending session state. New evidence may teach it again. |
| `pause`, `resume` | Stop or resume processing for this project. |
| `disable` | Stop processing until the next enable. Keeps stored preferences. |

`/skillrefit:manage` is an optional explanatory skill. Use the terminal controls for deterministic, model-free management. The management skill itself uses normal Claude inference. Always run management commands in the registered root. A nested Git project or another registered root is a separate scope. Linked worktrees are independent.

## What counts as evidence

- **UI.** Supply an existing compact table in a literal `admin` directory below your project. A supported example contains `import { DataGrid } from "@acme/ui"` and one `<DataGrid density="compact" />`. The project can use its own import path. Simple default imports are supported too. Complex re-exports, wrappers, aliases and dynamic prop expressions can be missed.
- **Prompt.** Try “Use compact DataGrid for admin tables” or “Make it compact” immediately after an admin table request. Each observation needs a matching Claude Edit or Write in another admin TSX or JSX file with the approved import before Stop. Editing through Bash does not count. The template check is syntactic. It does not render the app or prove user acceptance.
- **Package manager.** “Please use pnpm to install dependencies” needs an explicit `packageManager` such as `pnpm@10.1.0` in package.json and no conflicting supported lockfile. Future dependency requests can receive the reminder. A matching successful `pnpm test` or `npm test` can verify follow-up delivery.
- **Report.** “Please keep the final summary brief.” is recognized with `--learn-brief`. A returned final message up to 400 characters and three lines qualifies as corroboration. Length alone cannot measure usefulness. Explicit detail requests suppress the report preference.
- **Failures.** A failed and then successful exact `pytest`, `python3 -m unittest`, `npm test` or `pnpm test` in one session increments a possible-repair counter. Interruptions and common environment failures are filtered where identifiable. No commands are learned or run from these events.

Two distinct supported sessions are required for automatic trials. UI evidence also requires two distinct files. Two independent matching follow-ups confirm a trial. A trial without enough verification is held at the next eligible use after five deliveries. Active learned guidance is held after 30 uses without corroboration. Explicit declarations do not age out. Negative and ambiguous prompts can suppress all reminders.

SkillRefit cannot conclusively tell a person from an unmarked automated prompt. It skips marked synthetic inputs, subagent events and several forms of pasted or ambiguous text. Treat candidate evidence as a heuristic. Use review mode where a false preference matters. Only predefined factual templates can enter future context. No project files or installed skill sources are edited by the engine.

## Version checks

Each rule can link to several observed plugin names. A changed installed version invalidates affected model comparisons on the next successful inventory refresh. Disk version and live behavior can differ. There is no automatic upstream downgrade. Only the next matching prompt can receive adjusted guidance. An earlier reminder can still exist in a resumed conversation.

The optional operator command `"$refit" evaluate compact --model MODEL_ID < scores.json` consumes a JSON array. Each row needs a case name, kind (`positive` or `exception`), and booleans `base` and `advice` for whether the task passed without and with the reminder. Provide two different positive tasks and an exception at least twice each. For the exception, passing means the unrelated task was respected. Supply independently measured results. The engine cannot verify their provenance or run model comparisons itself.

If base passes where advice fails, suspend the reminder for that observed model and configuration. If both pass every time, suppress the redundant reminder. Otherwise record useful or unresolved. Missing model metadata prevents model-specific suppression. Explicit approval resets the rule's comparisons. Inventory uses plugin names and versions, not a complete semantic diff of upstream files.

## Data and recovery

The default private directory is `~/.local/share/skillrefit`. To isolate an experiment, set `SKILLREFIT_HOME` to a new absolute path outside the project for both CLI and Claude. Existing directories must be owner-only (0700). Set `SKILLREFIT_OFF=1` before launching Claude to bypass all hooks. Local SQLite is not encrypted. Store it on an appropriately protected device.

The store contains rule states, decisions, counts, coarse test types, timestamps and truncated SHA-256 identifiers for projects, prompts, sessions, model names, files and plugins. Digests are pseudonymous, not anonymous. The engine does not keep raw prompts, file bodies, paths, tool arguments or transcripts. Hooks process event inputs up to 256 KiB and read selected files up to 128 KiB. Session and duplicate records age out after seven days, correction evidence and repair records after 30, history after 90. Cleanup runs on use. Current decisions can persist until forgotten.

To clear **all projects**, close active sessions and remove the dedicated data directory using your file manager after checking its contents. Uninstall and disable leave the data intact. If a database is locked, too large or incompatible, the hook stays silent. Use `status` for diagnostics. The CLI never needs repository write permissions to operate on a registered project.
