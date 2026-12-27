"""Additional synthetic probes on the challenge lesson bank; not a blind holdout.

First measured after initial tuning (6/11 recall, 2/11 wrong controls). The two
ambiguous direct cues were subsequently guarded; the missed positives remain
visible rather than tuning every example.
"""
from contextlib import closing
import os
import sys
import tempfile
from recall_challenge import CASES, lessons

PROBES = (
    ('Our virtualenv lacks requests; fix the missing import.', 'Add a plant to the office environment'),
    ('Remove the unused surname column from the customer model.', 'Change the width of a column in Excel'),
    ('The test suite breaks when the date changes across time zones.', 'Set the office clock to local time'),
    ('Send the client an itemized bill for this work.', 'Discuss the bill passed by the legislature'),
    ('Summarize the discussion at our standup yesterday.', 'Book a meeting with the new client'),
    ('Check this claim against peer-reviewed studies.', 'Find a restaurant near the office'),
    ('Put together slides for the quarterly planning session.', 'Paint the wooden deck blue'),
    ('Put the service on a k8s cluster.', 'Distribute the workload across three people'),
    ('Create a visualisation of the distribution of sales.', 'Visualise a quiet beach at sunset'),
    ('What did we pay for hosting last month?', 'How many hours were spent on the deployment?'),
    ('Write the team recap with clear action items.', 'Draft a team recap with no headings'),
)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        os.environ['SKILLREFIT_HOME'] = tmp + '/data'
        with closing(lessons.connect()) as db:
            ids = [lessons.add(db, text, source='agent', status='active', cues=cues) for text,cues,*_ in CASES]
            hits = extras = false = 0
            for ident, (positive, negative) in zip(ids, PROBES, strict=True):
                got = {r['id'] for r in lessons.relevant(db, '', positive)}
                bad = {r['id'] for r in lessons.relevant(db, '', negative)}
                hits += ident in got
                extras += len(got - {ident})
                false += bool(bad)
                print(f'{"HIT" if ident in got else "MISS"} | {positive} | control={"FAIL" if bad else "pass"}')
            print(f'Additional probes: {hits}/{len(PROBES)} recall, {extras} extra reminders, {false}/{len(PROBES)} triggered controls')
            if '--check' in sys.argv and (hits < 6 or extras or false):
                raise SystemExit('Additional recall probe regression')


if __name__ == '__main__':
    main()
