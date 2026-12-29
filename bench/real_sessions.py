"""Replay real Claude Code sessions through the plugin's own hooks. No model calls unless you add --live.

Every other bench uses cases somebody wrote. These sessions are ordinary work, recorded by Entire's engineers with
their own tool and published by the company in its public repositories. Each project is pinned to one commit, so the
numbers can be repeated.

    python3 bench/real_sessions.py git-sync            download once, replay, print totals
    python3 bench/real_sessions.py git-sync --show     also list what was saved and asked (stays on your screen)
    python3 bench/real_sessions.py git-sync --live     let Claude Haiku answer, through your own Claude account

Claude Code records who sent each message. The plugin's hooks never see that label, so it is an independent answer
key for one question: does the plugin mistake a background agent, a timer or a tool for the person?

The transcripts hold real people's words. They stay in a cache folder outside the repository. Publish totals only.
"""
import argparse
import collections
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "plugins/skillrefit/scripts"))
# The last commit of each project's session branch on December 30, 2026.
PINNED = {"git-sync": "8e24a4e9214edf84e753675e5c3ebe0f60e15264",
          "entire-brain": "ea64fb41befce3a447d677b3222c15ca21ab9c97",
          "external-agents": "55e56652f72d3c99cacce800a9f2afbb57a436f2",
          "forgemark": "0862cdc3000e3f31218087163ec888e4c53ee588",
          "skills": "27b27511bdcc23a096cbbbb7c3bc8c35552e20a9"}
HOOKED = re.compile(r"Skill|Edit|Write|AskUserQuestion|Bash|PowerShell|WebFetch|WebSearch|mcp__.*")  # hooks.json
TAG = re.compile(r"<command-(name|args)>(.*?)</command-\1>", re.S)


def download(project, cache):
    """One final transcript per Claude Code session, and nothing else from the repository."""
    folder = cache / project
    if (folder / "complete").exists():
        return folder
    repo, commit = cache / (project + ".git"), PINNED[project]

    def git(*args, **more):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, **more).stdout

    def blobs(names):
        """Ask for them together: one at a time is one connection each."""
        listed = "\n".join(names).encode() + b"\n"
        git("-c", "fetch.negotiationAlgorithm=noop", "fetch", "-q", "--no-tags", "--no-write-fetch-head",
            "--filter=blob:none", "--stdin", "origin", input=listed)
        out, at = git("cat-file", "--batch", input=listed), 0
        for _ in names:
            end = out.index(b"\n", at)
            size = int(out[at:end].split()[2])
            yield out[end + 1:end + 1 + size]
            at = end + size + 2

    folder.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q", "--bare", str(repo)], check=True)
    for key, value in (("url", f"https://github.com/entireio/{project}"), ("promisor", "true"),
                       ("partialclonefilter", "blob:none")):
        git("config", "remote.origin." + key, value)
    git("fetch", "-q", "--depth", "1", "--filter=blob:none", "origin", commit)
    files = {path: name for _, _, name, path in
             (line.split(None, 3) for line in git("ls-tree", "-r", commit).decode().splitlines())}
    meta = [path for path in files if re.fullmatch(r".+/\d+/metadata\.json", path)]
    last = {}
    for path, body in zip(meta, blobs([files[path] for path in meta])):
        info, log = json.loads(body), files.get(path.replace("metadata.json", "full.jsonl"))
        if info.get("agent") == "Claude Code" and log:
            last[info["session_id"]] = max(last.get(info["session_id"], ("",)), (info["created_at"], log))
    for ident, body in zip(last, blobs([log for _, log in last.values()])):
        (folder / f"{re.sub(r'[^0-9A-Za-z-]', '', ident)}.jsonl").write_bytes(body)
    (folder / "complete").touch()
    return folder


def text_of(content):
    return content if isinstance(content, str) else "\n".join(
        part.get("text", "") for part in content or () if isinstance(part, dict) and part.get("type") == "text")


def sender(entry, text):
    """Claude Code's own record of who sent a message, with the older format's tags as a fallback."""
    kind = (entry.get("origin") or {}).get("kind")
    if kind:
        return "person" if kind == "human" else "machine"
    if text.lstrip().startswith("<task-notification>") or entry.get("promptSource") == "system":
        return "machine"
    return "script" if (entry.get("entrypoint") or "").startswith("sdk") else "person"


def events(path, seen):
    """The hook events Claude Code sends for this transcript, in order, each with who caused it."""
    calls, session = {}, path.stem
    yield {"hook_event_name": "SessionStart", "source": "startup"}, "", None
    for line in path.open(encoding="utf-8", errors="replace"):
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        ident, when, kind = entry.get("uuid"), entry.get("timestamp"), entry.get("type")
        if not ident or ident in seen or entry.get("isSidechain") or not when:
            continue
        seen.add(ident)  # A resumed session repeats the earlier one.
        env = {"when": datetime.fromisoformat(when.replace("Z", "+00:00")).timestamp(),
               "entrypoint": entry.get("entrypoint") or ""}
        if entry.get("subtype") == "compact_boundary":
            yield {"hook_event_name": "SessionStart", "source": "compact"}, "", env
        elif kind == "user" and not entry.get("isCompactSummary"):
            content = entry["message"].get("content")
            for part in content if isinstance(content, list) else ():
                call = calls.pop(part.get("tool_use_id"), None) if part.get("type") == "tool_result" else None
                result = text_of(part.get("content")) if call else ""
                # Rejected calls and failed validation never reach a hook.
                if not call or result.startswith("<tool_use_error>"):
                    continue
                if "user said:" in result and "doesn't want to proceed" in result:
                    yield None, "said while rejecting a tool", env
                elif result.startswith("The user doesn't want"):
                    continue
                elif part.get("is_error"):
                    yield {"hook_event_name": "PostToolUseFailure", **call, "error": result}, "", env
                elif HOOKED.fullmatch(call["tool_name"]):
                    yield {"hook_event_name": "PostToolUse", **call, "tool_response": {}}, "", env
            text = text_of(content)
            who = sender(entry, text)
            command = dict(TAG.findall(text)) if text.startswith("<command-") else {}
            if command:
                if text.startswith("<command-message>"):  # A skill. Built-in commands such as /copy start otherwise.
                    name = command["name"].lstrip("/")
                    yield {"hook_event_name": "UserPromptSubmit",
                           "prompt": f"/{name} {command.get('args', '')}".strip()}, who, env
                    yield {"hook_event_name": "UserPromptExpansion", "command_name": name}, "", env
            elif text and (who == "machine" or not entry.get("isMeta")) and not text.startswith(
                    ("<local-command", "[Request interrupted")):
                yield {"hook_event_name": "UserPromptSubmit", "prompt": text}, who, env
        elif kind == "assistant":
            for part in entry["message"].get("content") or ():
                if isinstance(part, dict) and part.get("type") == "tool_use":
                    call = calls[part["id"]] = {"tool_name": part["name"], "tool_input": part["input"]}
                    if part["name"] == "Skill":
                        yield {"hook_event_name": "PreToolUse", **call}, "", env
            if entry["message"].get("stop_reason") == "end_turn":
                yield {"hook_event_name": "Stop"}, "", env


def key(question):
    import judge
    return hashlib.sha256((judge.SYSTEM + json.dumps(question, sort_keys=True)).encode()).hexdigest()[:24]


def replay(folder, answers=()):
    """All sessions of one project in the order they happened, sharing one lesson store as they would for a person."""
    logs = [path for path in folder.glob("*.jsonl")]
    first = {path: min(re.findall(r'"timestamp":"([^"]+)"', path.read_text(encoding="utf-8", errors="replace")),
                       default="") for path in logs}
    total, notes, seen = collections.Counter(), [], set()
    rules = set(json.loads((ROOT / "bench/real-sessions-labels.json").read_text(encoding="utf-8"))[folder.name])
    stated, caught = set(), {"saved at once": set(), "sent to Haiku": set()}
    with tempfile.TemporaryDirectory() as temp:
        temp = Path(temp).resolve()
        # Lesson IDs contain the project's path, so it has to be the same in every replay.
        work = folder.resolve() / "project"
        (work / ".git").mkdir(parents=True, exist_ok=True)
        os.environ.update(HOME=str(temp), USERPROFILE=str(temp), SKILLREFIT_HOME=str(temp / "data"), CLAUDECODE="",
                          CLAUDE_CONFIG_DIR=str(temp / ".claude"), SKILLREFIT_REFLECT="", SKILLREFIT_JUDGE="on")
        import judge
        import lessons
        who_last, label, clock, real = "", "", [0.0], time.time
        time.time = lambda: clock[0]  # Time limits must see the recorded times, not the replay's speed.
        judge.binary = lambda: sys.executable

        def decide(question):
            total["questions for Haiku"] += 1
            total["characters sent to Haiku"] += len(json.dumps(question, ensure_ascii=False))
            if question["message"] and label in rules:
                caught["sent to Haiku"].add(label)
            if who_last == "machine" and question["message"]:
                total["questions about a machine's words"] += 1
            notes.append(("asked", who_last, question))
            answer = answers[key(question)] if key(question) in answers else None
            if answer is None:
                total["questions without an answer"] += 1
                notes.append(("open", "", question))
            else:
                notes.append(("answer", path.stem, {"question": question, "answer": answer}))
            return answer or {"rule": "", "skills": [], "this_project": False, "fixes": [], "same_as": ""}
        judge.decide = decide

        def saved():
            path = temp / "data/lessons/lessons.db"
            if not path.exists():
                return {}
            db = lessons.connect()
            try:
                return {row["id"]: dict(row) for row in db.execute("SELECT * FROM lessons")}
            finally:
                db.close()

        known = {}
        try:
            for path in sorted(logs, key=lambda item: (first[item], item.name)):
                total["sessions"] += 1
                clock[0] = datetime.fromisoformat(first[path].replace("Z", "+00:00")).timestamp() if first[path] else clock[0]
                for event, who, env in events(path, seen):
                    if env:
                        clock[0] = env["when"]
                        os.environ["CLAUDE_CODE_ENTRYPOINT"] = env["entrypoint"]
                    if event is None:
                        total[who] += 1
                        continue
                    kind = event["hook_event_name"]
                    total["events"] += 1
                    if kind == "UserPromptSubmit":
                        who_last, label = who, hashlib.sha256(event["prompt"].encode()).hexdigest()[:16]
                        stated.update(rules & {label})
                        total["messages from a " + who] += 1
                    if kind == "PostToolUseFailure":
                        total["failed tools"] += 1
                    raw = json.dumps({"session_id": path.stem, "cwd": str(work), **event}).encode()
                    if len(raw) > 262144:
                        total["events over the size limit"] += 1
                    try:
                        out = lessons.hook(raw) or {}
                    except Exception as error:
                        total["crashes"] += 1
                        notes.append(("crash", kind, f"{type(error).__name__}: {error}"))
                        continue
                    context = out.get("hookSpecificOutput", {}).get("additionalContext", "")
                    if context:
                        total["characters added for Claude"] += len(context)
                    if "lessons saved from earlier work" in context:
                        total["reminders"] += 1
                        notes.append(("reminder", kind + " " + str(event.get("prompt", event.get("error", "")))[:160], context))
                    if kind in ("UserPromptSubmit", "PostToolUse", "Stop"):
                        now = saved()
                        for ident in now.keys() - known.keys():
                            cause = who if kind == "UserPromptSubmit" else "recovery" if kind == "PostToolUse" else "Haiku"
                            if kind == "UserPromptSubmit" and label in rules:
                                caught["saved at once"].add(label)
                            total[f"lessons from {cause}, {now[ident]['status']}"] += 1
                            notes.append(("saved", cause + " " + now[ident]["status"], now[ident]["text"]))
                        for ident in now.keys() & known.keys():
                            if now[ident]["status"] != known[ident]["status"] or now[ident]["scope"] != known[ident]["scope"]:
                                notes.append(("changed", f"{known[ident]['status']} to {now[ident]['status']}, "
                                              f"{'all projects' if now[ident]['scope'] == 'global' else 'this project'}",
                                              now[ident]["text"]))
                        known = now
        finally:
            time.time = real
    total["lasting rules people stated"] = len(stated)
    for how, which in caught.items():
        total["lasting rules " + how] = len(which)
    return folder.name, total, notes


def learn_live(folder, cache):
    """Replay, ask Haiku what is still open, and replay again, because an answer can change a later question."""
    import judge
    store = cache / (folder.name + "-answers.json")
    answers = json.loads(store.read_text(encoding="utf-8")) if store.exists() else {}
    for _ in range(6):
        with ProcessPoolExecutor(1) as alone:  # The replay changes the clock and the home folder of its process.
            name, total, notes = alone.submit(replay, folder, answers).result()
        waiting = {key(question): question for what, _, question in notes if what == "open"}
        if not waiting:
            break
        with ThreadPoolExecutor(8) as pool:
            found = {ident: answer for ident, answer in zip(waiting, pool.map(judge.decide, waiting.values())) if answer}
        print(f"{name}: Haiku answered {len(found)} of {len(waiting)} questions", file=sys.stderr)
        answers.update(found)
        store.write_text(json.dumps(answers, ensure_ascii=False), encoding="utf-8")
        if not found:
            break
    return name, total, notes


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("projects", nargs="+", choices=PINNED)
    parser.add_argument("--cache", type=Path, default=Path.home() / ".cache/skillrefit-real-sessions")
    parser.add_argument("--show", action="store_true", help="print the messages behind the totals. Do not publish them")
    parser.add_argument("--live", action="store_true", help="ask Claude Haiku. This uses your Claude account")
    args = parser.parse_args()
    folders = [download(project, args.cache) for project in args.projects]
    with ProcessPoolExecutor(max_workers=3) as pool:
        for name, total, notes in ((learn_live(folder, args.cache) for folder in folders) if args.live
                                   else pool.map(replay, folders)):
            print(f"\n{name}")
            for key, value in sorted(total.items()):
                print(f"  {value:>9,}  {key}")
            for note in notes if args.show else ():
                print("  ", json.dumps(note, ensure_ascii=False))


if __name__ == "__main__":
    main()
