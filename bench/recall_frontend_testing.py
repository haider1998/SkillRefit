"""Independent synthetic recall and exception benchmark: frontend testing domain.

Adds 5 fictional lesson/cue pairs with both a primary prompt, a follow-up prompt,
and an unrelated near-miss or explicit-exception negative control. Does not
modify the matcher; misses and triggered controls are reported honestly as
evidence rather than tuned away. `--check` fails only if results get worse than
the first measurement (5/5, 3/5, 6 extra reminders, 3/5 controls).
"""
from contextlib import closing
from pathlib import Path
import os
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'plugins/skillrefit/scripts'))
import lessons

# Each tuple:
# (lesson, cues, positive, followup, negative, rationale)
CASES = (
    (
        'Query elements by accessible role or label rather than CSS class selectors.',
        'frontend test selector accessible role',
        'Update the login form unit test to locate the submit button reliably.',
        'The modal close icon test breaks whenever Tailwind utility classes change.',
        'Change the button hover color in the CSS stylesheet.',
        'UI test queries benefit from role/label guidance; pure styling edits do not.',
    ),
    (
        'Mock network requests at the HTTP boundary with synthetic fixtures instead of calling staging.',
        'frontend mock api http fixture',
        'Write an integration test for the checkout error banner when the API returns 500.',
        'The profile page spec fails offline because it hits the remote user endpoint.',
        'Draft a customer email explaining scheduled staging maintenance.',
        'Test isolation applies to specs calling APIs; operational emails are unrelated.',
    ),
    (
        'Avoid fixed sleep delays in end-to-end tests; wait on visible state or network completion.',
        'playwright cypress e2e flaky wait',
        'Fix the flaky Playwright spec that randomly misses the toast notification.',
        'The Cypress checkout flow times out on slower CI runners after form submit.',
        'Wait five minutes for the oven timer before checking the bread.',
        'Waiting on UI state belongs to E2E flakiness; everyday waiting is a near-miss.',
    ),
    (
        'Include keyboard-only focus checks for interactive dialogs and dropdowns.',
        'accessibility keyboard focus dialog',
        'Add coverage verifying Escape closes the confirmation modal and restores focus.',
        'Test tab navigation order inside the navigation drawer menu.',
        'Replace the physical keyboard batteries on the desk.',
        'Keyboard focus rules belong to interactive UI widgets, not hardware care.',
    ),
    (
        'For component snapshots, keep them scoped to small leaf elements rather than full pages.',
        'snapshot test component jest vitest',
        'Add a Vitest snapshot for the empty-state badge component.',
        'Capture a small Jest snapshot for the formatted price pill.',
        'Skip snapshots completely for this layout prototype and assert only visible text.',
        'Explicit exception: the prompt asks to avoid snapshots and assert text instead.',
    ),
)


def evaluate(db):
    ids = [
        lessons.add(db, text, source='agent', status='active', cues=cues)
        for text, cues, *_ in CASES
    ]

    def recalled(prompt):
        return {r['id'] for r in lessons.relevant(db, '', prompt)}

    pos_hits = fol_hits = extras = controls = 0
    for ident, (text, _, positive, followup, negative, rationale) in zip(ids, CASES, strict=True):
        got_pos = recalled(positive)
        got_fol = recalled(followup)
        got_neg = recalled(negative)
        p_hit = ident in got_pos
        f_hit = ident in got_fol
        extra = len(got_pos - {ident}) + len(got_fol - {ident})
        bad = bool(got_neg)
        pos_hits += p_hit
        fol_hits += f_hit
        extras += extra
        controls += bad
        print(
            f'POS={"HIT" if p_hit else "MISS"} | '
            f'FOL={"HIT" if f_hit else "MISS"} | '
            f'extra={extra} | '
            f'control={"FAIL" if bad else "pass"} | '
            f'{text}'
        )
        if bad:
            print(f'  triggered control: {negative} (got {len(got_neg)} reminder(s))')
    total = len(CASES)
    print(
        f'Frontend testing benchmark: primary {pos_hits}/{total}, '
        f'follow-up {fol_hits}/{total}, '
        f'{extras} extra reminders, '
        f'{controls}/{total} controls triggered'
    )
    return pos_hits, fol_hits, extras, controls


def main():
    with tempfile.TemporaryDirectory() as tmp:
        os.environ['SKILLREFIT_HOME'] = tmp + '/data'
        with closing(lessons.connect()) as db:
            pos_hits, fol_hits, extras, controls = evaluate(db)
            if '--check' in sys.argv and (pos_hits < 5 or fol_hits < 3 or extras > 6 or controls > 3):
                raise SystemExit('Frontend testing recall regression')


if __name__ == '__main__':
    main()
