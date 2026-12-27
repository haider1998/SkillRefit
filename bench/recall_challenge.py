"""Predeclared synthetic challenge prompts, separate from the original 14 examples.

Designed before the next matcher edit, not independently collected or blind.
Scores prompt-level intended recall, extra reminders, unrelated/near-miss controls
and explicit exceptions. All cases are fictional and local.
"""
from contextlib import closing
from pathlib import Path
import os
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'plugins/skillrefit/scripts'))
import lessons

CASES = (
    ('Package dependencies must resolve through the approved mirror.', 'pip package dependency',
     'Add scipy to the Python virtual environment', 'Install a shelf in the office'),
    ('Database schema changes require a rollback plan.', 'schema database migration',
     'Rename a field in the relational model', 'Rename a field on the contact form'),
    ('Time-sensitive tests must use a fixed clock.', 'flaky test clock',
     'CI fails whenever the date rolls over at midnight', 'Schedule a call at midnight'),
    ('Invoices place the tax amount on a separate line.', 'invoice billing',
     'Generate a bill for the consulting services', 'A bill was introduced in parliament'),
    ('Meeting recaps put decisions before actions.', 'meeting minutes recap',
     'Write up the minutes from our weekly standup', 'How many minutes remain on the timer'),
    ('Source citations include author and year.', 'research cite source',
     'Find published evidence for this claim', 'Find my missing keys'),
    ('For presentations use sentence-style slide titles.', 'slide presentation deck',
     'Make a PowerPoint for the product review', 'Repair the wooden deck'),
    ('Kubernetes deployments must have resource requests.', 'kubernetes deployment',
     'Configure K8s resource limits', 'Plan a resource allocation meeting'),
    ('Graphs use a color-blind safe palette.', 'chart graph plot',
     'Visualize monthly signups as a trend', 'Visualize a peaceful forest'),
    ('Financial reports show totals in INR lakhs.', 'budget revenue expense',
     'How much money was spent on catering?', 'How much time was spent waiting?'),
    ('For team recaps use three named headings.', 'team recap headings',
     'Draft a team recap with decisions', 'Draft a team recap without headings, one plain-text sentence'),
)


def evaluate(db):
    ids = [lessons.add(db, text, source='agent', status='active', cues=cues) for text,cues,*_ in CASES]
    def recalled(prompt):
        return {r['id'] for r in lessons.relevant(db, '', prompt)}
    hit = extras = controls = 0
    for ident, (text, _, positive, negative) in zip(ids, CASES):
        got = recalled(positive)
        bad = recalled(negative)
        hit += ident in got
        extras += len(got - {ident})
        wrong = bool(bad)
        controls += wrong
        print(f'{"HIT" if ident in got else "MISS"} | extra={len(got-{ident})} | control={"FAIL" if wrong else "pass"} | {positive}')
        if wrong:
            print('  control:', negative)
    print(f'Challenge: {hit}/{len(CASES)} recall; {extras} extra deliveries; {controls}/{len(CASES)} controls triggered')
    return hit, extras, controls


def main():
    with tempfile.TemporaryDirectory() as tmp:
        os.environ['SKILLREFIT_HOME'] = tmp + '/data'
        with closing(lessons.connect()) as db:
            hit, extras, controls = evaluate(db)
            if "--check" in sys.argv and (hit != len(CASES) or extras or controls):
                raise SystemExit("Recall challenge regression")


if __name__ == '__main__':
    main()
