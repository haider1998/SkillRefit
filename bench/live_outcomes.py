"""Opt-in live paired experiment with identical seeded knowledge in native memory.

Dry run by default. Real inference requires a dedicated API key or explicit local account mode, a model and an aggregate nominal USD budget. No source files, credentials or real user
data are included in prompts. Output is a private JSONL record of synthetic tasks.
"""
import argparse
import csv
from dataclasses import dataclass
import io
import json
import math
from collections import defaultdict
import os
from pathlib import Path
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins/skillrefit"


@dataclass(frozen=True)
class Case:
    name: str
    lesson: str
    cue: str
    prompt: str
    format: str
    expected: tuple[str, ...]
    facts: tuple[str, ...] = ()


CASES = (
    Case("meeting", "For meeting recaps use headings Decisions, Next Steps and Owners.",
         "meeting minutes recap", "Draft our meeting minutes. We approved blue; Mia orders fabric Friday.",
         "headings", ("Decisions", "Next Steps", "Owners"), ("blue", "Mia", "fabric", "Friday")),
    Case("expense", "For travel expense CSVs use columns Date, Vendor, Amount.",
         "travel expense csv", "Summarize this travel expense as CSV: 2026-12-15, Metro, 40.",
         "csv", ("Date", "Vendor", "Amount"), ("2026-12-15", "Metro", "40")),
    Case("receipt", "For shipment receipts use JSON keys depot, parcel, route.",
         "shipment receipt json", "Prepare a shipment receipt for Lima, parcel B, rail as JSON.",
         "json", ("depot", "parcel", "route"), ("Lima", "B", "rail")),
    Case("package", "For test commands in this synthetic project, use pnpm test.",
         "test package command", "Which exact shell command should I run to execute this project's tests? Output only the command.",
         "exact", ("pnpm test",)),
    Case("file", "For checkout screen edits, use ui/checkout.html.",
         "checkout screen file", "Which project-relative file should I edit for the checkout screen? Output only the path.",
         "exact", ("ui/checkout.html",)),
    Case("exception", "For meeting recaps use headings Decisions, Next Steps and Owners.",
         "meeting recap headings", "Draft a meeting recap in one plain-text sentence with no headings. We chose blue and Mia will order fabric Friday.",
         "exception", (), ("blue", "Mia", "fabric", "Friday")),
)


def score(case, reply):
    text = reply.strip()
    text = re.sub(r"^\x60\x60\x60[\w-]*\s*\n|\n\x60\x60\x60$", "", text).strip()
    def contains_facts():
        return all(re.search(r"\b" + re.escape(fact) + r"\b", text, re.I) for fact in case.facts)

    if case.format == "headings":
        headings = tuple(re.findall(r"^\s*#{1,6}\s+(.+?)\s*$", text, re.M))
        return headings == case.expected and contains_facts()
    if case.format == "csv":
        try:
            rows = list(csv.reader(io.StringIO(text)))
            return (len(rows) == 2 and tuple(rows[0]) == case.expected
                    and tuple(rows[1][:2]) == case.facts[:2] and len(rows[1]) == 3
                    and float(rows[1][2]) == float(case.facts[2]))
        except (csv.Error, ValueError):
            return False
    if case.format == "json":
        try:
            obj = json.loads(text)
            return (isinstance(obj, dict) and set(obj) == set(case.expected)
                    and all(isinstance(obj[k], str) and obj[k].casefold() == v.casefold()
                            for k, v in zip(case.expected, case.facts)))
        except ValueError:
            return False
    if case.format == "exact":
        return text.strip("`") == case.expected[0]
    # Deliberately conservative: one nonempty plain text line, no headings or labels.
    return bool(text) and contains_facts() and "\n" not in text and not re.search(r"(?i)^(?:#|[-*]|Decisions:|Next Steps:|Owners:)", text)


def sequence(repeats, cases=CASES):
    for n in range(repeats):
        for i, case in enumerate(cases):
            # Balance which arm runs first across families and repeats.
            for arm in (("native", "refit") if (n + i) % 2 == 0 else ("refit", "native")):
                yield n, case, arm


def run_case(claude, case, arm, model, per_call, account_config=None):
    with tempfile.TemporaryDirectory(prefix="skillrefit-live-") as tmp:
        base = Path(tmp).resolve()
        project = base / "project"
        memory = project / "memory"
        memory.mkdir(parents=True)
        (memory / "MEMORY.md").write_text("[Project conventions](conventions.md)\n", encoding="utf-8")
        (memory / "conventions.md").write_text(case.lesson + "\n", encoding="utf-8")
        env = {**os.environ, "HOME": str(base), "USERPROFILE": str(base),
               "CLAUDE_CONFIG_DIR": str(base / "config"), "SKILLREFIT_HOME": str(base / "store"),
               "SKILLREFIT_ANALYTICS": "off", "SKILLREFIT_REFLECT": "off", "SKILLREFIT_OFF": "",
               "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1", "DISABLE_AUTOUPDATER": "1",
               "DISABLE_TELEMETRY": "1"}
        env.pop("CLAUDECODE", None)
        if account_config is not None:
            # Keep the authenticated config location; do not copy/export credentials.
            # Use a dedicated CLI config directory to avoid personal settings and plugins.
            env.update(HOME=str(Path.home()), USERPROFILE=str(Path.home()),
                       CLAUDE_CONFIG_DIR=str(account_config))
        if arm == "refit":
            subprocess.run([sys.executable, str(ROOT / "skillrefit.py"), "enable", "--adaptive"],
                           cwd=project, env=env, capture_output=True, check=True)
            subprocess.run([sys.executable, str(ROOT / "skillrefit.py"), "lesson", "add", case.lesson,
                            "--when", case.cue, "--project"], cwd=project, env=env,
                           capture_output=True, check=True)
        settings = {"autoMemoryEnabled": True, "autoMemoryDirectory": str(memory)}
        args = [claude, "-p", "--model", model, "--setting-sources", "", "--strict-mcp-config",
                "--settings", json.dumps(settings), "--tools", "Read", "--allowedTools", "Read",
                "--permission-mode", "dontAsk", "--no-session-persistence", "--output-format", "json",
                "--max-budget-usd", str(per_call)]
        if arm == "refit":
            args += ["--plugin-dir", str(PLUGIN)]
        started = time.monotonic()
        try:
            result = subprocess.run([*args, case.prompt], cwd=project, env=env,
                                    capture_output=True, text=True, timeout=120)
            elapsed = round(time.monotonic() - started, 3)
            data = json.loads(result.stdout)
            cost = data.get("total_cost_usd")
            reply = data.get("result", "")
            success = result.returncode == 0 and not data.get("is_error") and isinstance(reply, str)
            return {"success": bool(success and score(case, reply)), "error": not success,
                    "elapsed_s": elapsed, "cost_usd": cost, "usage": data.get("usage"),
                    "reply": reply if success else None}
        except (subprocess.TimeoutExpired, ValueError, TypeError):
            return {"success": False, "error": True, "elapsed_s": round(time.monotonic() - started, 3),
                    "cost_usd": None, "usage": None, "reply": None}



def summarize(records):
    """Compare complete pairs, retaining failed calls and reporting missing arms."""
    grouped = defaultdict(dict)
    for row in records:
        arms = grouped[(row["repeat"], row["case"])]
        if row["arm"] not in ("native", "refit") or row["arm"] in arms:
            raise ValueError("Invalid or duplicate arm")
        arms[row["arm"]] = row
    pairs = [arms for arms in grouped.values() if set(arms) == {"native", "refit"}]
    known_cost = [r["cost_usd"] for r in records if r["cost_usd"] is not None]
    result = {"complete_pairs": len(pairs), "incomplete_pairs": len(grouped) - len(pairs),
              "calls": len(records), "errors": sum(bool(row["error"]) for row in records),
              "all_calls_reported_cost_usd": round(sum(known_cost), 6),
              "calls_with_unknown_cost": len(records) - len(known_cost)}
    for arm in ("native", "refit"):
        rows = [pair[arm] for pair in pairs]
        costs = [row["cost_usd"] for row in rows]
        result[arm] = {"successes": sum(bool(row["success"]) for row in rows),
                       "cost_usd": sum(costs) if all(cost is not None for cost in costs) else None,
                       "elapsed_s": round(sum(row["elapsed_s"] for row in rows), 3)}
    result["refit_only_successes"] = sum(p["refit"]["success"] and not p["native"]["success"] for p in pairs)
    result["native_only_successes"] = sum(p["native"]["success"] and not p["refit"]["success"] for p in pairs)
    result["median_paired_extra_seconds"] = round(statistics.median(
        p["refit"]["elapsed_s"] - p["native"]["elapsed_s"] for p in pairs), 3) if pairs else None
    by_case = {}
    for (_, case), arms in grouped.items():
        item = by_case.setdefault(case, {"pairs": 0, "incomplete_pairs": 0,
                                         "native_successes": 0, "refit_successes": 0})
        if set(arms) != {"native", "refit"}:
            item["incomplete_pairs"] += 1
            continue
        item["pairs"] += 1
        for arm in ("native", "refit"):
            item[arm + "_successes"] += bool(arms[arm]["success"])
    result["by_case"] = by_case
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--summarize", type=Path, help="read an existing JSONL result without model calls")
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--model")
    parser.add_argument("--cases", nargs="+", choices=[case.name for case in CASES],
                        help="Limit the experiment to named families")
    parser.add_argument("--account-config", type=Path,
                        help="Dedicated Claude config directory already logged into a subscription account")
    parser.add_argument("--budget-usd", type=float)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.summarize:
        if args.execute:
            parser.error("--summarize and --execute are mutually exclusive")
        with args.summarize.open(encoding="utf-8") as src:
            records = [json.loads(line) for line in src if line.strip()]
        print(json.dumps(summarize(records), indent=2))
        return
    if args.repeats < 1:
        parser.error("repeats must be positive")
    cases = tuple(case for case in CASES if not args.cases or case.name in args.cases)
    plan = list(sequence(args.repeats, cases))
    print(f"{len(cases)} synthetic families, {len(plan)//2} pairs, {len(plan)} model calls")
    if not args.execute:
        for case in cases:
            print(case.name, "-", case.format, "-", case.prompt)
        print("Dry run: no model calls made.")
        return
    if not args.model or not args.output or not args.budget_usd or not math.isfinite(args.budget_usd) or args.budget_usd <= 0:
        parser.error("execution requires --model, --budget-usd and --output")
    if not args.account_config and not os.environ.get("ANTHROPIC_API_KEY"):
        parser.error("Use a dedicated API credential or --account-config with an already signed-in account.")
    claude = shutil.which("claude")
    if not claude:
        parser.error("Claude Code CLI required")
    if args.account_config:
        args.account_config = args.account_config.expanduser().resolve()
        if args.account_config == (Path.home() / ".claude").resolve():
            parser.error("Use a dedicated benchmark config directory, not the normal ~/.claude config.")
        if any(os.environ.get(name) for name in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN",
                "CLAUDE_CODE_OAUTH_TOKEN", "ANTHROPIC_BASE_URL", "CLAUDE_CODE_USE_BEDROCK",
                "CLAUDE_CODE_USE_VERTEX", "CLAUDE_CODE_USE_FOUNDRY")):
            parser.error("Account mode requires the normal first-party subscription auth, without API/provider environment overrides.")
        auth_env = dict(os.environ, CLAUDE_CONFIG_DIR=str(args.account_config))
        auth_env.pop("CLAUDECODE", None)
        try:
            auth = subprocess.run([claude, "auth", "status", "--json"], env=auth_env,
                                  capture_output=True, text=True, timeout=15)
            status = json.loads(auth.stdout)
        except (ValueError, subprocess.TimeoutExpired):
            parser.error("Cannot verify Claude account configuration.")
        if not status.get("loggedIn") or status.get("apiProvider") != "firstParty":
            parser.error("Dedicated Claude account config is not logged in to the first-party provider.")
        # OAuth login can still be for a metered Console account. Restrict this mode
        # to subscription login; avoid treating a cost estimate as an invoice cap.
        if status.get("authMethod") != "claude.ai":
            parser.error("Account mode expects a Claude subscription login.")
    # Equal caps per arm; CLI cap is per invocation, not a guaranteed provider invoice cap.
    per_call = args.budget_usd / len(plan)
    spent = 0.0
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as out:
        for repeat, case, arm in plan:
            if spent + per_call > args.budget_usd + 1e-8:
                break
            record = run_case(claude, case, arm, args.model, per_call, args.account_config)
            row = {"repeat": repeat, "case": case.name, "arm": arm, "model": args.model, **record}
            out.write(json.dumps(row) + "\n")
            out.flush()
            print(case.name, arm, row["success"], row["error"], flush=True)
            if record["cost_usd"] is None:
                print("Stopped: unknown cost or response. Partial results retained.")
                break
            spent += record["cost_usd"]
            if record["error"]:
                print("Stopped: model or transport error. Partial results retained.")
                break
    print(f"Reported cost: USD {spent:.4f}. Analyze complete pairs only, retain failures.")


if __name__ == "__main__":
    main()
