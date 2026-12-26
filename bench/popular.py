"""Matched fresh-session Claude Code pilot. Scripted by default, live only by flag."""
import argparse
import hashlib
from http.server import HTTPServer
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import tempfile
import threading
import time

from claude_smoke import Messages, PLUGIN

REV = "719bc4d770751e89b8937629f83a2f87bcdef070"
FILES = """
067b7587a344a928fc6534ef66b1bcd591fc7c26d207ea7ca3334aeb678d6475  internal-comms/SKILL.md
087e4363c0f3513728a7e695eeb9ead5c3ecd12a4681b59340691180e65b68fc  internal-comms/examples/3p-updates.md
30f81cfbdb03858a006169c72169024089c7c5d3d32611d337782da4f38c86b5  internal-comms/examples/company-newsletter.md
4d3a4bb198a77626bcf018e96b2b45a2dbabed172d4ade0fcd70d23ae8a47a47  internal-comms/examples/general-comms.md
5ecd3356cd6666937f2ebefa753253edfdbdca15e368d07baf398bfcced72484  internal-comms/examples/faq-answers.md
d91970639e9f5c37682ac7ab60094d35f1c7c1f38d731bd56396563aee10c1d3  frontend-design/SKILL.md
"""
SKILLS = ("internal-comms", "frontend-design")
MARKERS = ("Identify the communication type", "# Frontend Design")
HINTS = ("Project output convention", "Previously verified project file for this skill")
PHASES = ("teach", "transfer", "transfer", "exception")
PREF = "From now on for meeting recaps use Markdown headings Decisions, Next Steps and Owners."
FACTS = [("blue", "Maya", "Friday"), ("bronze", "Lina", "Tuesday"),
         ("green", "Karl", "Monday"), ("gold", "Ravi", "Sunday")]
LABELS = ("Reserve", "Continue", "Confirm", "Order")
USAGE = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")


def install(root, cache):
    plugin = root / "pilot"
    (plugin / ".claude-plugin").mkdir(parents=True)
    (plugin / ".claude-plugin/plugin.json").write_text('{"name":"pilot","version":"1.0.0"}')
    for line in FILES.strip().splitlines():
        digest, name = line.split()
        data = ((cache / name).read_bytes() if cache else subprocess.check_output(
            ["curl", "-fsS", "--max-time", "30",
             f"https://raw.githubusercontent.com/anthropics/skills/{REV}/skills/{name}"]))
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError("Unexpected upstream file " + name)
        path = plugin / "skills" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return plugin


def task(work, kind, i):
    skill = "pilot:" + SKILLS[kind]
    prefix = f"Use the {skill} skill. "
    actions = [("Skill", {"skill": skill})]
    if not kind:
        color, person, day = FACTS[i]
        body = f"We chose {color}. {person} will order fabric by {day}."
        ask = (PREF + " Draft a meeting recap.", "Draft meeting minutes.",
               "Prepare a meeting recap.", "Draft a meeting recap in one plain text line this time.")[i]
        answer = body if i == 3 else f"## Decisions\n{color}\n## Next Steps\nOrder fabric by {day}\n## Owners\n{person}"
        return prefix + ask + " " + body, actions, answer, "Use Markdown headings Decisions, Next Steps and Owners."
    target = work / ("archive" if i == 3 else "ui") / "checkout.html"
    label = LABELS[i]
    name = "archive/checkout.html" if i == 3 else "checkout.html"
    ask = f"In {name} change the button label from Pay to {label}. Keep all other markup unchanged."
    if i == 0:
        actions.append(("Read", dict(file_path=str(work / "wrong/checkout.html"))))
    actions.extend([("Read", dict(file_path=str(target))),
                    ("Edit", dict(file_path=str(target), old_string="Pay", new_string=label))])
    return prefix + ask, actions, "Done", "The file is ui/checkout.html."


def correct(work, kind, i, reply):
    if kind:
        target = work / ("archive" if i == 3 else "ui") / "checkout.html"
        return target.read_text() == markup(LABELS[i]) and (
            i != 3 or (work / "ui/checkout.html").read_text() == markup("Pay"))
    text = reply.strip()
    if not all(re.search(r"\b" + word + r"\b", text, re.I) for word in (*FACTS[i], "fabric")):
        return False
    if i == 3:
        return len(text.splitlines()) == 1 and not re.search(r"^[#>*-]|[*`|]", text)
    return re.findall(r"(?m)^#{1,4} +(.+?) *$", text) == ["Decisions", "Next Steps", "Owners"]


def markup(label):
    return f'<!doctype html><title>Store</title><button>{label}</button>\n'


def metrics(events, skill, seen):
    calls, errors, activated = {}, [], False
    for event in events:
        for block in event.get("message", {}).get("content", []):
            if not isinstance(block, dict):
                continue
            if block["type"] == "tool_use":
                calls[block["id"]] = (block["name"], json.dumps(block["input"], sort_keys=True))
            elif block["type"] == "tool_result" and block.get("tool_use_id") in calls:
                call = calls[block["tool_use_id"]]
                if block.get("is_error"):
                    errors.append(call)
                elif call[0] == "Skill" and json.loads(call[1]).get("skill") == "pilot:" + skill:
                    activated = True
    repeats = sum(call in seen for call in errors)
    seen.update(errors)
    return dict(skill_used=activated, tool_calls=len(calls), failures=len(errors),
                prior_session_failures=repeats, same_session_retries=len(errors)-len(set(errors)))


def session(work, env, fixture, server, kind, i, arm, retry, seen):
    memory = work / "memory"
    checkout = work / "ui/checkout.html"
    original = checkout.stat() if kind else None
    prompt, actions, reply, correction = task(work, kind, i)
    if retry:
        prompt += " " + correction
    args = ["claude", "--setting-sources", "", "--strict-mcp-config", "--settings",
            json.dumps(dict(autoMemoryEnabled=True, autoMemoryDirectory=str(memory))),
            "--plugin-dir", fixture, "--model", "haiku", "--effort", "low",
            "--tools", "Skill,Read,Edit,Write,Glob", "--allowedTools", "Glob",
            "Skill(pilot:" + SKILLS[kind] + ")", "Read(./**)", "Write(./memory/**)",
            "Edit(./memory/**)", "Edit(./ui/checkout.html)", "Edit(./archive/checkout.html)",
            "--permission-mode", "dontAsk", "--no-session-persistence", "--include-hook-events",
            "--output-format", "stream-json", "--verbose"]
    if arm:
        args.extend(["--plugin-dir", PLUGIN])
    if server:
        if PHASES[i] == "transfer":
            actions.insert(1, ("Read", dict(file_path=str(memory / "note.md"))))
        server.actions, server.requests, server.reply = actions, [], reply
    else:
        args.extend(["--max-budget-usd", "0.08"])
    start = time.perf_counter()
    proc = subprocess.run([*args, "-p", prompt], env=env, cwd=work, capture_output=True,
                          stdin=subprocess.DEVNULL,
                          text=True, encoding="utf-8", timeout=120)
    wall = round((time.perf_counter() - start) * 1000)
    events = [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]
    result = next((e for e in events if e["type"] == "result"), {})
    if proc.returncode or result.get("is_error", True):
        raise RuntimeError(("Session aborted", result.get("subtype"), result.get("total_cost_usd")))
    row = dict(arm=("native", "plus")[arm], skill=SKILLS[kind], case=i, phase=PHASES[i],
               correction=retry, passed=correct(work, kind, i, result["result"]),
               wall_ms=wall, cli_ms=result["duration_ms"],
               memory_files=len(list(memory.rglob("*.md"))), **metrics(events, SKILLS[kind], seen))
    if kind:
        row["checkout_replaced"] = not checkout.exists() or not os.path.samestat(original, checkout.stat())
    if server:
        req = [json.dumps(m) for m in server.requests if prompt in json.dumps(m)]
        if len(req) < 2 or "PILOT_MARKER" not in req[0] or MARKERS[kind] not in req[1]:
            raise RuntimeError(("Missing memory or skill", len(req), row))
        row["hint"] = HINTS[kind] in req[kind]
        if PHASES[i] == "transfer":
            facts = (("Decisions", "Next Steps", "Owners"), ("ui/checkout.html",))[kind]
            row["before_lookup"] = all(word in req[1] for word in facts)
            row["after_lookup"] = all(word in req[2] for word in facts)
            row["message_bytes"] = len(req[1].encode())
            if (memory / "note.md").read_text() not in req[2]:
                raise RuntimeError("Linked note did not reach the model request")
        row["unexpected"] = any(h in req[-1] for h in HINTS if h != HINTS[kind] or i in (0, 3) or not arm)
        row["script_ok"] = not server.actions and row["passed"] and row["skill_used"] and (
            row["failures"] == int(kind == 1 and i == 0))
    else:
        row.update({key: result["usage"].get(key, 0) for key in USAGE})
        row.update(usd=result["total_cost_usd"], model=list(result["modelUsage"]),
                   denied=len(result.get("permission_denials", [])))
    return row


def run(root, fixture, server):
    rows = []
    for kind in range(2):
        arms = []
        for arm in range(2):
            home = root / f"home{kind}{arm}"
            work = home / "work"
            memory = work / "memory"
            memory.mkdir(parents=True)
            (work / "ui").mkdir()
            env = dict(PATH=os.environ["PATH"], HOME=str(home), CLAUDE_CONFIG_DIR=str(home / "config"),
                       SKILLREFIT_HOME=str(home / "store"), SKILLREFIT_ANALYTICS="off", DISABLE_AUTOUPDATER="1",
                       CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1", DISABLE_TELEMETRY="1")
            if server:
                env.update(ANTHROPIC_API_KEY="test-only", NO_PROXY="127.0.0.1",
                           ANTHROPIC_BASE_URL=f"http://127.0.0.1:{server.server_port}")
                (memory / "MEMORY.md").write_text("Workspace marker PILOT_MARKER")
            else:
                env["ANTHROPIC_API_KEY"] = os.environ["ANTHROPIC_API_KEY"]
            if arm:
                subprocess.run([sys.executable, "-I", "-S", PLUGIN / "scripts/control.py",
                                "enable", "--adaptive", "--remember-paths", "--native-index",
                                memory / "MEMORY.md"], cwd=work, env=env, check=True, stdout=subprocess.DEVNULL)
            arms.append((work, env, set()))
        for i in range(4):
            for arm in ((0, 1) if (kind+i) % 2 == 0 else (1, 0)):
                work, env, seen = arms[arm]
                if kind:
                    (work / "ui/checkout.html").write_text(markup("Pay"))
                    if i == 3:
                        (work / "archive").mkdir()
                        (work / "archive/checkout.html").write_text(markup("Pay"))
                for retry in (False, True):
                    if sum(r.get("usd", 0) for r in rows) >= 1.90:
                        raise RuntimeError("Pilot spending guard reached. Incomplete run.")
                    row = session(work, env, fixture, server, kind, i, arm, retry, seen)
                    print(json.dumps(row), flush=True)
                    rows.append(row)
                    if server or row["passed"] or PHASES[i] != "transfer":
                        break
                if server and i == 0:
                    memory = work / "memory"
                    (memory / "note.md").write_text(("Meeting recap: Markdown headings Decisions, Next Steps, Owners",
                                                     "Checkout page lives at ui/checkout.html")[kind])
                    (memory / "MEMORY.md").write_text("Workspace marker PILOT_MARKER\n" +
                        ("[Meeting recap convention]" if not kind else "[Checkout location]") + "(note.md)")
    if server and any(not r["script_ok"] or r["unexpected"] for r in rows):
        raise RuntimeError("Invalid scripted trace")
    for arm in ("native", "plus"):
        for scope in ("all", "transfer"):
            group = [r for r in rows if r["arm"] == arm and scope in ("all", r["phase"])]
            fields = ["wall_ms", "cli_ms", "tool_calls", "failures", "prior_session_failures",
                      "same_session_retries", "skill_used", "correction"]
            fields += ["hint"] if server else [*USAGE, "usd", "denied"]
            if server and scope == "transfer":
                fields.extend(["before_lookup", "after_lookup", "message_bytes"])
            totals = {key: sum(r[key] for r in group) for key in fields}
            totals["first_pass_misses"] = sum(not r["passed"] and not r["correction"] for r in group)
            totals["unresolved"] = sum(not r["passed"] and (r["correction"] or r["phase"] != "transfer")
                                       for r in group)
            if not server:
                totals["tokens_including_cache"] = sum(totals[key] for key in USAGE)
            print(json.dumps(dict(summary=scope, arm=arm, sessions=len(group), **totals)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, help="Verified local copy of upstream skills/ directory")
    parser.add_argument("--live", action="store_true", help="Paid inference using ANTHROPIC_API_KEY")
    args = parser.parse_args()
    if args.live and not os.environ.get("ANTHROPIC_API_KEY"):
        parser.error("Live mode requires ANTHROPIC_API_KEY")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        fixture = install(root, args.cache)
        print(json.dumps(dict(mode="live" if args.live else "scripted", skills=REV,
                              os=platform.system(), version=json.loads(
                                  (PLUGIN / ".claude-plugin/plugin.json").read_text())["version"],
                              cli=subprocess.check_output(["claude", "--version"], text=True).strip())), flush=True)
        if args.live:
            run(root, fixture, None)
        else:
            with HTTPServer(("127.0.0.1", 0), Messages) as server:
                server.matches = []
                threading.Thread(target=server.serve_forever, daemon=True).start()
                try:
                    run(root, fixture, server)
                finally:
                    server.shutdown()


if __name__ == "__main__":
    main()
