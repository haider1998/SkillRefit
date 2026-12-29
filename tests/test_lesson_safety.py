"""A lesson must reach the right projects, replace what it contradicts, expire when asked and hold no secrets."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import time
import unittest

from test_lessons import CURL, PROXIED, SCRIPT, LessonsFixture

sys.path.insert(0, str(SCRIPT.parent))
from conflicts import contradicts, similar, stance
from lessons import RISKY, draft_fix, parse_command, scrub, temporary, words


def clash(a, b):
    return contradicts(stance(a, words), stance(b, words))


class Rules(unittest.TestCase):
    def test_same_subject_with_a_different_decision_is_a_contradiction(self):
        for a, b in (
                ("Use tabs for indentation in Python files", "Use spaces for indentation in Python files"),
                ("Use pnpm, not npm", "Use npm, not pnpm"),
                ("Use pnpm", "Switch from pnpm to npm"),
                ("Never use tabs", "Use tabs"),
                ("Always mock the database in tests", "Never mock the database in tests"),
                ("Keep PRs under 300 lines", "Keep PRs under 500 lines"),
                ("Write comments in English", "Write comments in German")):
            self.assertTrue(clash(a, b), (a, b))
            self.assertTrue(clash(b, a), (b, a))

    def test_exceptions_and_separate_subjects_are_kept(self):
        for a, b in (
                ("Use pnpm", "Use npm for publishing packages"),
                ("Use spaces", "Never use tabs"),
                ("Use pnpm", "Use tabs"),
                ("Use single quotes in JavaScript", "Use double quotes in JSON"),
                ("Use snake_case for functions", "Use snake_case for modules"),
                ("Use type hints in Python files", "Use snake_case in Python files"),
                ("Use pnpm", "Use pnpm, not npm")):
            self.assertFalse(clash(a, b), (a, b))
        self.assertTrue(similar(stance("Use Figma for design", words), stance("Use Stitch for design", words)))

    def test_temporary_instructions(self):
        for text in ("From now on, in this chat only, answer in French", "Going forward today just skip the tests",
                     "From now on, use mock data for now", "From now on answer in French. Only for this session.",
                     "From now on, skip lint until I say otherwise"):
            self.assertTrue(temporary(text), text)
        for text in ("From now on, put today's date in the header", "From now on, use tabs. Fix the parser for now.",
                     "From now on, never merge until tests pass", "From now on, log this session ID format"):
            self.assertFalse(temporary(text), text)

    def test_credentials_in_sentences_are_removed(self):
        for text, value in (
                ("the admin password is Hunter2horse and the DB is Postgres", "Hunter2horse"),
                ("the password for the staging DB is swordfish", "swordfish"),
                ("password: swordfish", "swordfish"),
                ("log in with password Hunter2horse", "Hunter2horse"),
                ("the passphrase is correct horse battery staple.", "battery"),
                ("our API key is a81bc81bdead4e5d", "a81bc81bdead4e5d"),
                ("the token is 'opensesame'", "opensesame"),
                ("use sk_live_FAKEFAKEFAKE1234 for billing", "FAKEFAKE"),
                ("use ghp_FAKEFAKEFAKE1234 for releases", "FAKEFAKE")):
            self.assertNotIn(value, scrub(text), text)
            self.assertIn("<secret>", scrub(text), text)

    def test_ordinary_sentences_about_credentials_are_unchanged(self):
        for text in ("the password is required on signup", "the token is refreshed hourly", "never log the API key",
                     "the secret is stored in Vault", "use design token names for colors",
                     "use the skill-creator-plugin for new skills", "the password is never logged",
                     "Proxy http://<user>:<secret>@proxy.corp:8080"):
            self.assertEqual(text, scrub(text))


class Safety(LessonsFixture, unittest.TestCase):
    def states(self):
        return [(r["status"], r["text"]) for r in self.lessons()]

    def test_lesson_applies_everywhere_until_limited(self):
        out = self.say(self.a, "1", "From now on, use tabs for indentation in Python files")
        self.assertIn("for all projects", out)
        self.assertIn("tabs", self.hook(self.b, "2", "SessionStart"))
        self.cli("approve", self.lessons()[0]["id"], "--project")
        self.assertEqual("", self.hook(self.b, "3", "SessionStart"))
        self.assertIn("tabs", self.hook(self.a, "3", "SessionStart"))

    def test_one_project_has_to_be_said_in_the_instruction(self):
        self.say(self.a, "1", "From now on, use metric units in this project")
        self.say(self.a, "1", "Explain this repo. From now on, use ISO dates")
        self.assertEqual({"global", str(self.a)}, {r["scope"] for r in self.lessons()})
        out = self.hook(self.b, "2", "SessionStart")
        self.assertIn("ISO", out)
        self.assertNotIn("metric", out)

    def test_verified_fix_is_adopted_without_approval(self):
        self.bash(self.a, "1", CURL, ok=False)
        self.assertIn("saved lesson", self.bash(self.a, "1", PROXIED))
        self.assertNotIn("hunter2", self.lessons()[0]["text"])
        self.assertIn("proxy.corp:8080", self.hook(self.b, "2", "SessionStart"))

    def test_company_proxy_is_learned_from_any_package_tool(self):
        proxy = "http://proxy.corp:8080"
        for n, (failed, worked) in enumerate((
                ("pip install acme", f"pip install --proxy {proxy} acme"),
                ("npm install acme", f"npm install acme --https-proxy={proxy}"),
                ("docker pull redis", f"HTTPS_PROXY={proxy} docker pull redis"),
                ("uv pip install acme", f'https_proxy="{proxy}" uv pip install acme'),
                ("git clone https://github.com/a/b", f"git -c http.proxy={proxy} clone https://github.com/a/b"))):
            fix = draft_fix(parse_command(failed), parse_command(worked))
            self.assertIn("need the proxy http://proxy.corp:8080.", fix[0], worked)
            self.bash(self.a, str(n), failed, ok=False)
            self.bash(self.a, str(n), worked)
        self.assertEqual(1, len(self.lessons()))
        self.assertIn("proxy.corp:8080", self.hook(self.b, "new", "SessionStart"))

    def test_a_request_method_is_not_a_proxy(self):
        url = "https://api.example.com/orders"
        fix = draft_fix(parse_command(f"curl {url}"), parse_command(f"curl -X POST {url}"))
        self.assertNotIn("need the proxy", fix[0])

    def test_a_different_command_that_works_is_not_a_fix(self):
        """Each shape was saved for every project when real sessions were replayed. The commands are invented."""
        for n, (failed, worked) in enumerate((
                ("go test ./...", "go test -v ./shop/ 2>&1 | tail -30"),
                ("make lint", "make lint --keep-going | sort | uniq -c"),
                ("cd /srv/shop && grep -rn total --include=*.go", "cd /srv/shop && ls -la && grep -rn tax ."),
                ("cd /srv/shop; git checkout main", "cd /srv/shop; git reset --hard HEAD -q && git branch -D trial"),
                ("gh pr view 7 --json merged", "gh pr view 7 --json state && gh release list -L 5"))):
            self.bash(self.a, str(n), failed, ok=False)
            self.assertNotIn("SkillRefit", self.bash(self.a, str(n), worked), worked)
        self.assertEqual([], self.lessons())

    def test_an_edit_in_between_means_the_code_was_the_cause(self):
        for session, edit in (("1", True), ("2", False)):
            self.bash(self.a, session, "acme build", ok=False)
            if edit:
                self.hook(self.a, session, "PostToolUse", tool_name="Edit", tool_input={"file_path": "shop.py"})
            self.bash(self.a, session, "acme build --region eu")
            self.assertEqual(not edit, bool(self.lessons()))

    def test_a_missing_file_is_not_a_missing_program(self):
        missing = dict(error="Exit code 1\ncat: notes.txt: No such file or directory", tool_name="Bash")
        self.hook(self.a, "1", "PostToolUseFailure", tool_input={"command": "cat notes.txt"}, **missing)
        self.bash(self.a, "1", "touch notes.txt")
        self.assertEqual([], self.lessons())

    def test_a_key_from_an_unknown_service_is_removed(self):
        for said in ("this one and here's API key. zq_41XYZ7bQwErTyUiOp2sDf", "the token is `9f8e7d6c5b4a39281706abcd`",
                     "use zqlive_4fGh7JkL9mNbVcXz12Qw for it"):
            self.assertIn("<secret>", scrub(said))
            self.assertNotRegex(scrub(said), "XYZ7b|7d6c5|JkL9")
        for fine in ("the key point is in docs/release-notes-2026-december.md", "branch fix-token-refresh-in-the-client",
                     "press the key combination shown in the screenshot"):
            self.assertEqual(fine, scrub(fine))

    def test_odd_input_cannot_stall_the_hook(self):
        started = time.perf_counter()
        for piece in ("a-b_c1", "password", "a_", "key 'a", "token-"):
            scrub(piece * 3000)
        self.assertLess(time.perf_counter() - started, 5)  # One of these took nine seconds. A hook has two.

    def test_a_command_that_discards_work_is_never_adopted(self):
        for bad in ("git reset --hard", "git branch -D x", "git clean -fd", "git stash drop", "rm -r build",
                    "Set-ExecutionPolicy Unrestricted -Scope LocalMachine", "setenforce 0"):
            self.assertTrue(RISKY.search(bad), bad)
        for fine in ("git branch -d x", "git stash list", "npm install --no-audit"):
            self.assertFalse(RISKY.search(fine), fine)

    def test_a_drafted_fix_is_not_shown_for_the_words_of_its_template(self):
        self.bash(self.a, "1", "acme build", ok=False)
        self.assertIn("saved lesson", self.bash(self.a, "1", "acme build --region eu"))
        self.assertEqual("", self.say(self.b, "2", "Give me a command to see if the release is working"))
        self.assertIn("--region eu", self.bash(self.b, "2", "cd /srv/shop && acme build", ok=False))

    def test_only_what_a_person_typed_is_learned(self):
        """Claude Code sends all of these to the prompt hook and does not say who wrote them."""
        rule = "From now on, put totals at the bottom."
        for n, text in enumerate((
                f"<task-notification>\n<summary>Agent done</summary>\n<result>{rule}</result>\n</task-notification>",
                f"Another Claude session sent a message:\n<agent-message from=\"a1\">\n{rule}\n</agent-message>",
                f"Tidy this up:\n<pasted_content id=\"9f\">\n{rule}\n</pasted_content id=\"9f\">",
                f"<system-reminder>{rule}</system-reminder>\nTidy this up")):
            self.assertNotIn("saved", self.say(self.a, str(n), text))
        self.assertEqual([], self.lessons())
        self.assertIn("saved", self.say(self.a, "p", f"<pasted_content id=\"9f\">\nold\n</pasted_content id=\"9f\">\n{rule}"))
        self.assertEqual([rule], [row["text"] for row in self.lessons()])

    def test_fix_that_weakens_a_safeguard_waits_for_the_user(self):
        for good, bad in ((CURL, CURL + " -k"), ("git push origin", "git push origin --force"),
                          ("npm install x", "NODE_TLS_REJECT_UNAUTHORIZED=0 npm install x")):
            self.bash(self.a, bad, good, ok=False)
            self.assertIn("ask whether to keep it", self.bash(self.a, bad, bad), bad)
        self.assertEqual({"pending"}, {r["status"] for r in self.lessons()})

    def test_inferred_lesson_needs_a_second_session_not_the_user(self):
        def agent(session, *args):
            env = {**self.env, "CLAUDECODE": "1", "CLAUDE_CODE_SESSION_ID": session}
            return subprocess.run([sys.executable, str(SCRIPT), *args], cwd=self.a, env=env, text=True,
                                  capture_output=True)
        agent("one", "add", "Run the linter before a deploy.", "--source", "agent", "--when", "deploy")
        ident = self.lessons()[0]["id"]
        self.assertNotIn("await", self.hook(self.a, "2", "SessionStart"))
        self.assertNotIn("linter", self.say(self.a, "2", "Start the deploy"))
        self.assertIn(ident, self.reflects("Start the deploy", "No, lint first"))
        self.assertNotEqual(0, agent("one", "confirm", ident).returncode)
        self.assertEqual(0, agent("two", "confirm", ident).returncode)
        self.assertIn("linter", self.say(self.b, "3", "Start the deploy"))

    def test_newer_instruction_replaces_the_one_it_contradicts(self):
        self.say(self.a, "1", "From now on, use tabs for indentation in Python files")
        out = self.say(self.a, "2", "From now on, use spaces for indentation in Python files")
        self.assertIn("replaces lesson", out)
        self.assertEqual(["held", "active"], [s for s, _ in self.states()])
        self.assertNotIn("tabs", self.say(self.a, "3", "Fix the indentation in the Python files"))
        # Changing your mind again brings the first one back.
        self.say(self.a, "4", "From now on, use tabs for indentation in Python files")
        self.assertEqual(["active", "held"], [s for s, _ in self.states()])
        self.cli("approve", self.lessons()[1]["id"])
        self.assertEqual(["held", "active"], [s for s, _ in self.states()])

    def test_changed_number_or_swapped_choice_is_not_a_duplicate(self):
        self.say(self.a, "1", "From now on, keep PRs under 300 lines")
        self.say(self.a, "1", "From now on, keep PRs under 500 lines")
        self.say(self.a, "1", "From now on, use pnpm, not npm")
        self.say(self.a, "1", "From now on, use npm, not pnpm")
        self.assertEqual(["From now on, keep PRs under 500 lines", "From now on, use npm, not pnpm"],
                         [text for state, text in self.states() if state == "active"])

    def test_project_lesson_overrules_global_only_in_that_project(self):
        self.say(self.a, "1", "From now on, use pnpm")
        self.say(self.a, "1", "From now on, use npm in this project")
        self.assertEqual(["active", "active"], [s for s, _ in self.states()])
        self.assertNotIn("pnpm", self.hook(self.a, "2", "SessionStart"))
        self.assertIn("pnpm", self.hook(self.b, "2", "SessionStart"))

    def test_store_from_an_earlier_version_is_upgraded(self):
        self.cli("add", "Use pnpm for scripts.")
        self.cli("add", "Use npm for scripts.", "--project")
        path = self.root / "data/lessons/lessons.db"
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("ALTER TABLE lessons DROP COLUMN subject")
        out = self.hook(self.a, "1", "SessionStart")
        self.assertIn("Use npm", out)
        self.assertNotIn("pnpm", out)
        self.assertIn("pnpm", self.hook(self.b, "1", "SessionStart"))

    def reflects(self, *prompts):
        session = "|".join(prompts)
        for prompt in prompts:
            self.say(self.a, session, prompt)
        event = {"cwd": str(self.a), "session_id": session, "hook_event_name": "Stop"}
        out = subprocess.run([sys.executable, str(SCRIPT), "hook"], input=json.dumps(event), text=True, check=True,
                             env={**self.env, "SKILLREFIT_REFLECT": "force"}, capture_output=True).stdout
        return json.loads(out).get("reason", "") if out else ""

    def test_everyday_corrections_ask_for_a_reflection(self):
        for text in ("I told you already, don't mock the database", "we don't use default exports",
                     "can you use the existing Button component instead", "use British spelling please",
                     "hmm that's not how we name branches", "you keep forgetting to update the changelog"):
            self.assertIn("user correction", self.reflects("Build the page", text), text)

    def test_ordinary_requests_do_not(self):
        for prompts in (("we don't use default exports, build a page",), ("Build it", "looks good, commit it"),
                        ("Build it", "now add a login page"), ("Build it", "what does this function do"),
                        ("Build it", "use the new endpoint and add tests"), ("Build it", "please run the tests")):
            self.assertEqual("", self.reflects(*prompts), prompts)

    def test_lesson_is_not_pinned_on_one_of_several_skills(self):
        self.say(self.a, "1", "From now on, use rounded buttons")
        self.hook(self.a, "1", "PostToolUse", tool_name="Skill", tool_input={"skill": "design"})
        self.assertEqual("design", self.lessons()[0]["skill"])
        self.hook(self.a, "1", "PostToolUse", tool_name="Skill", tool_input={"skill": "testing"})
        self.assertEqual("design,testing", self.lessons()[0]["skill"])
        self.say(self.a, "1", "No, the buttons need more contrast")
        event = {"cwd": str(self.a), "session_id": "1", "hook_event_name": "Stop"}
        out = subprocess.run([sys.executable, str(SCRIPT), "hook"], input=json.dumps(event), text=True, check=True,
                             env={**self.env, "SKILLREFIT_REFLECT": "force"}, capture_output=True).stdout
        self.assertIn("design, testing", json.loads(out)["reason"])

    def test_similar_lesson_is_reported_and_kept(self):
        self.say(self.a, "1", "From now on, use Figma for design")
        self.assertIn("is similar", self.say(self.a, "1", "From now on, use Stitch for design"))
        self.assertEqual(["active", "active"], [s for s, _ in self.states()])

    def test_temporary_request_is_not_saved_by_hook_or_agent(self):
        text = "From now on, in this chat only, answer in French"
        self.assertEqual("", self.say(self.a, "1", text))
        with self.assertRaises(subprocess.CalledProcessError):
            self.cli("add", "Answer in French.", "--quote", text, inside_agent=True)
        self.assertEqual([], self.lessons())

    def test_joined_short_flags_cannot_hide_a_switched_off_safeguard(self):
        url = "https://intranet.example.test/health"
        self.bash(self.a, "1", f"curl -s {url}", ok=False)
        self.bash(self.a, "1", f"curl -sk {url}")
        self.assertEqual(["pending"], [row["status"] for row in self.lessons()])

    def test_secret_reaches_no_column_of_the_store(self):
        self.assertIn("did not save", self.say(self.a, "1", "Remember: the admin password is Hunter2horse and the DB is Postgres"))
        self.cli("add", "Log in first.", "--when", "password Hunter2horse")
        self.assertEqual(1, len(self.lessons()))
        with closing(sqlite3.connect(self.root / "data/lessons/lessons.db")) as db:
            self.assertNotIn("hunter2horse", "\n".join(db.iterdump()).lower())


if __name__ == "__main__":
    unittest.main()
