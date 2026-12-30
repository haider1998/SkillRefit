"""Repeatable pre-push release gate. Never publishes or calls a paid model.

Optional Claude CLI integration checks use only disposable settings and loopback
fixtures. A blocked or failed check is a gate failure, not a silent skip.
"""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--marketplace', action='store_true', help='verify local Claude marketplace install/upgrade')
    p.add_argument('--loopback', action='store_true', help='run real CLI hooks against a synthetic local responder')
    p.add_argument('--latency', action='store_true', help='measure timing without enforcing machine-dependent thresholds')
    args = p.parse_args()
    if sys.version_info < (3, 11):
        p.error('Python 3.11+ is required')
    node = shutil.which('node')
    if not node:
        p.error('Node.js is required for installer tests')
    if (args.marketplace or args.loopback) and not shutil.which('claude'):
        p.error('Claude Code is required for optional marketplace/loopback checks')
    python = sys.executable
    checks = [
        ('Python regression suite', [python, '-m', 'unittest', 'discover', '-s', 'tests', '-q']),
        ('Installer tests', [node, '--test', 'tests/test_setup.js']),
        ('Static website and documentation', [python, 'tools/publish_docs.py', '--check']),
    ]
    for script in ('demo', 'brief_demo', 'continuity', 'skill_guides', 'workflow_transfer',
                   'scenarios', 'site_demo', 'lessons_recall', 'live_outcomes'):
        checks.append((script, [python, f'bench/{script}.py']))
    checks.append(('What to learn from messages', [python, 'bench/what_to_learn.py', '--check']))
    checks.append(('What to learn from failures', [python, 'bench/what_to_learn.py', '--fixes', '--check']))
    checks.append(('Contextual recall regression', [python, 'bench/recall_challenge.py', '--check']))
    checks.append(('Additional recall probes', [python, 'bench/recall_followups.py', '--check']))
    checks.append(('Frontend testing recall', [python, 'bench/recall_frontend_testing.py', '--check']))
    if shutil.which('claude'):
        checks.append(('Lessons panel', ['claude', 'plugin', 'test', 'plugins/skillrefit']))
    if args.marketplace:
        checks.append(('Local marketplace', [python, 'bench/marketplace_offline.py']))
    if args.loopback:
        for script in ('claude_smoke', 'autoload_smoke', 'lessons_smoke', 'skill_update_smoke', 'retry_smoke', 'judge_smoke'):
            checks.append((script, [python, f'bench/{script}.py']))
    if args.latency:
        for script in ('latency', 'lesson_latency'):
            checks.append((script, [python, f'bench/{script}.py']))
    failed = []
    for name, command in checks:
        print(f'\n=== {name} ===', flush=True)
        result = subprocess.run(command, cwd=ROOT)
        if result.returncode:
            failed.append(name)
    print(f'\nPassed {len(checks)-len(failed)}/{len(checks)} selected release checks.')
    if failed:
        print('Failed: ' + ', '.join(failed))
        return 1
    if not args.loopback:
        print('Loopback integration not selected; not verified by this run.')
    if not args.marketplace:
        print('Marketplace installation not selected; not verified by this run.')
    print('No paid inference, Git push or deployment performed.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
