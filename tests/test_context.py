"""Project continuity from verified choices and explicitly enabled path hints."""
import unittest
from test_refit import RefitFixture

QUESTION = "Which output format do you want?"
REPORT = "Prepare a shipment receipt."
ANSWER = '{"depot":"Lima","parcel":2}'


class Context(RefitFixture, unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.cli("enable", "--adaptive", "--remember-paths")

    def choose(self, sid, value="JSON", question=QUESTION, reply=ANSWER, multi=False, prompt=REPORT):
        self.prompt(prompt, sid)
        self.event("PostToolUse", sid, tool_name="AskUserQuestion",
                   tool_input={"questions": [dict(question=question, multiSelect=multi,
                                                 options=[{"label":"JSON"}, {"label":"CSV"}])]},
                   tool_response={"answers": {question:value}})
        self.event("Stop", sid, last_assistant_message=reply)

    def test_verified_choice(self):
        self.choose("a")
        self.assertFalse(self.prompt(REPORT, "fresh"))
        self.choose("b", prompt="Draft the delivery receipt.")
        self.assertIn("JSON", self.prompt("Create a shipping receipt.", "c"))
        self.assertFalse(self.prompt("Prepare a shipment receipt using CSV.", "d"))
        self.assertFalse(self.prompt("Write a release digest.", "e"))
        self.assertEqual(self.cli("stats")["verified_choices"], 2)
        raw = next(self.data.glob("*.sqlite3")).read_bytes()
        for value in ("depot", "Lima", QUESTION):
            self.assertNotIn(value.encode(), raw)

    def test_ambiguous_choices(self):
        for i, options in enumerate([dict(value="free text"), dict(value=["CSV"]), dict(multi=True),
                                     dict(question="Which input format?"), dict(question="Which format this time?"),
                                     dict(value="CSV"), dict(prompt="Give the shipment receipt in CSV.")]):
            self.choose(str(i), **options)
        self.assertFalse(self.cli("status")["rules"])

    def test_review(self):
        self.cli("mode", "review")
        self.choose("one")
        self.choose("two")
        self.assertFalse(self.prompt(REPORT, "three"))
        name = self.cli("status")["rules"][0]["name"]
        self.cli("approve", name)
        self.assertIn("JSON", self.prompt(REPORT, "four"))
        self.cli("forget", name)
        self.assertFalse(self.prompt(REPORT, "five"))

    def repair(self, sid="learn", dest="docs/guide.md"):
        target = self.project / dest
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("new title")
        self.prompt("Revise the onboarding handbook.", sid)
        self.event("PostToolUse", sid, tool_name="Skill", tool_input={"skill":"editor:revise"})
        self.event("PostToolUseFailure", sid, tool_name="Read", error="File does not exist",
                   tool_input={"file_path":str(self.project / "old" / target.name)})
        self.event("PostToolUse", sid, tool_name="Edit",
                   tool_input=dict(file_path=str(target), old_string="old title", new_string="new title"))
        self.event("Stop", sid)
        return target

    def recall(self, sid="fresh", prompt="Update guide.md", skill="editor:revise"):
        self.assertFalse(self.event("SessionStart", sid))
        self.assertFalse(self.prompt(prompt, sid))
        return self.event("PreToolUse", sid, tool_name="Skill", tool_input={"skill":skill})

    def test_path_and_purge(self):
        self.repair()
        self.assertFalse(self.recall("unrelated", "Fix typos"))
        self.assertFalse(self.recall("other", skill="editor:other"))
        self.assertFalse(self.recall("override","Update other/guide.md"))
        self.assertIn("docs/guide.md", self.recall())
        self.assertIn("docs/guide.md", self.recall("topic","Revise our onboarding handbook"))
        self.assertEqual(self.cli("stats")["location_reminders"], 2)
        self.cli("enable", "--adaptive")
        self.assertFalse(self.cli("status")["rules"])
        self.assertFalse(self.recall("off"))

    def test_verified_atomic_save(self):
        path = self.repair()
        self.prompt("Update guide.md", "edit")
        self.assertIn("docs/guide.md", self.event("PostToolUse", "edit", tool_name="Skill",
                                                  tool_input={"skill": "editor:revise"}))
        replacement = path.with_suffix(".tmp")
        replacement.write_text("final title")
        replacement.replace(path)
        self.event("PostToolUse", "edit", tool_name="Edit",
                   tool_input=dict(file_path=str(path), old_string="new title", new_string="final title"))
        self.event("Stop", "edit")
        self.assertIn("docs/guide.md", self.recall())
        self.assertEqual(self.cli("stats")["location_refreshes"], 1)

    def test_unobserved_replacement(self):
        path = self.repair()
        replacement = path.with_suffix(".tmp")
        replacement.write_text("different file")
        replacement.replace(path)
        self.assertFalse(self.recall())
        self.assertEqual(self.cli("status")["rules"][0]["state"], "held")

    def test_stale_path(self):
        p = self.repair()
        p.rename(p.with_name("moved.md"))
        self.assertFalse(self.recall())
        row, = self.cli("status")["rules"]
        self.assertEqual(row["state"], "held")
        self.assertNotIn("relative_path", row)

    def test_conflict_and_privacy(self):
        self.repair()
        self.repair("second", "public/guide.md")
        self.assertFalse(self.recall())
        self.assertEqual(self.cli("status")["rules"][0]["state"], "held")
        self.repair("third", ".private/secret.txt")
        self.assertNotIn("secret.txt", str(self.cli("export")))
        self.assertNotIn(b".private/secret.txt", next(self.data.glob("*.sqlite3")).read_bytes())

    def test_no_path_by_default(self):
        self.cli("enable", "--adaptive")
        self.repair()
        self.assertNotIn("docs/guide.md", self.recall())
        self.assertNotIn(b"docs/guide.md", next(self.data.glob("*.sqlite3")).read_bytes())
