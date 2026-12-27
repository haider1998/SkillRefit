"""Does the right lesson come back, and how often does an irrelevant one? Hand-written cases.

Half of the positive requests reuse a cue word and half are paraphrases, to show the limit of
keyword matching. These are authored examples, not user data.
"""
from contextlib import closing
from pathlib import Path
import os
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugins/skillrefit/scripts"))
import lessons

# (lesson, cues, request using a cue, paraphrase)
CASES = [
    ("Partition BigQuery tables by event date.", "bigquery table partition", "Create a BigQuery table for clicks", "Model the clickstream in our warehouse"),
    ("Name Airflow DAGs team_source_frequency.", "airflow dag", "Write an Airflow DAG for payroll", "Schedule the nightly ingestion job"),
    ("Set the CA bundle path before calling internal HTTPS services.", "certificate ssl https", "Fix this SSL error", "The handshake with the internal service is rejected"),
    ("Install packages from the internal mirror.", "pip install package dependency", "Install the pandas package", "Add pandas to this environment"),
    ("Cover letters stay under one page and skip 'passionate'.", "cover letter", "Draft a cover letter", "Help me apply for this role"),
    ("Start emails to leadership with the decision needed.", "email leadership director", "Email the director about the delay", "Write to my boss's boss"),
    ("Slide titles state the takeaway as a sentence.", "slide deck presentation", "Build a slide deck on churn", "I have to present churn on Friday"),
    ("Report money in INR lakhs and crores.", "revenue budget cost amount", "Summarize the budget", "How much did we spend"),
    ("Contracts must name Lucknow courts for jurisdiction.", "contract agreement jurisdiction", "Review this contract", "Check the vendor NDA"),
    ("Cite primary sources and give the year.", "research sources cite", "Research battery recycling sources", "Look into battery recycling"),
    ("Mock the clock in tests that touch dates.", "test flaky date", "Why is this test flaky", "CI fails only at midnight"),
    ("Database migrations need a tested rollback script.", "migration schema database", "Write a database migration", "Add a column to the users model"),
    ("Charts use a colour-blind safe palette.", "chart graph plot colour", "Plot a chart of signups", "Visualise the signup trend"),
    ("Mask PAN and Aadhaar before logging.", "log logging customer", "Add logging to the KYC service", "Print the customer record for debugging"),
]
UNRELATED = ["Explain the CAP theorem", "Translate good morning to Japanese", "What is 17 times 23",
             "Suggest a name for my cat", "Rename this variable", "Summarize this novel chapter",
             "Plan a weekend trip to Goa", "How do I reverse a linked list", "Give me a paneer recipe",
             "What changed in the last commit"]


def main():
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["SKILLREFIT_HOME"] = tmp + "/data"
        with closing(lessons.connect()) as db:
            ids = [lessons.add(db, text, context="", source="agent", status="active", cues=cues)
                   for text, cues, *_ in CASES]
            noise = total = 0
            for column, label in ((2, "requests reusing a cue"), (3, "paraphrased requests")):
                hit = 0
                for ident, case in zip(ids, CASES):
                    got = [r["id"] for r in lessons.relevant(db, "", case[column])]
                    hit += ident in got
                    noise += len([i for i in got if i != ident])
                    total += len(got)
                print(f"{label}: {hit}/{len(CASES)} recalled")
            false = sum(bool(lessons.relevant(db, "", text)) for text in UNRELATED)
            print(f"unrelated requests that got a lesson: {false}/{len(UNRELATED)}")
            print(f"other lessons delivered alongside: {noise} of {total} deliveries")


if __name__ == "__main__":
    main()
