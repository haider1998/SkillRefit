"""Measure fresh lesson hooks and in-process recall at the maximum store size.

Local synthetic data only. No network, model calls, or user configuration reads.
Timing is diagnostic, not a cross-machine release gate.
"""
from contextlib import closing
import json
import math
import os
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import time

SCRIPT = Path(__file__).resolve().parents[1] / 'plugins/skillrefit/scripts/lessons.py'
sys.path.insert(0, str(SCRIPT.parent))
import lessons


def p95(times):
    return sorted(times)[math.ceil(0.95 * len(times)) - 1]


def main(n=30):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        project = root / 'project'
        (project / '.git').mkdir(parents=True)
        env = dict(os.environ, SKILLREFIT_HOME=str(root / 'data'), SKILLREFIT_ANALYTICS='off',
                   SKILLREFIT_REFLECT='off', SKILLREFIT_OFF='', HOME=str(root), USERPROFILE=str(root),
                   CLAUDE_CONFIG_DIR=str(root / 'claude'))
        os.environ['SKILLREFIT_HOME'] = env['SKILLREFIT_HOME']
        with closing(lessons.connect()) as db, db:
            target = lessons.add(db, 'Resolve Python packages from the internal mirror.',
                                 str(project), cues='pip package dependency')
            for i in range(lessons.MAX_LESSONS - 1):
                code = ''.join(chr(97 + (i // 26**j) % 26) for j in (2, 1, 0))
                lessons.add(db, 'For synthetic module fixture' + code + ' retain the original label.',
                            str(project), cues='fixture' + code)
            assert db.execute('SELECT count(*) FROM lessons').fetchone()[0] == lessons.MAX_LESSONS
            lookup = []
            for _ in range(n):
                start = time.perf_counter()
                got = lessons.relevant(db, str(project), 'Add numpy to the Python virtual environment')
                lookup.append((time.perf_counter() - start) * 1000)
                assert [row['id'] for row in got] == [target]
            print(f'500-lesson lookup: p50={statistics.median(lookup):.2f} ms p95={p95(lookup):.2f} ms')
        samples = {kind: [] for kind in ('SessionStart', 'UserPromptSubmit', 'Stop')}
        for i in range(n):
            for kind in samples:
                event = dict(cwd=str(project), session_id=str(i), hook_event_name=kind)
                if kind == 'UserPromptSubmit':
                    event['prompt'] = 'Add numpy to the Python virtual environment'
                start = time.perf_counter()
                result = subprocess.run([sys.executable, '-I', '-S', str(SCRIPT), 'hook'],
                                        env=env, cwd=project, input=json.dumps(event),
                                        capture_output=True, text=True, timeout=5, check=True)
                samples[kind].append((time.perf_counter() - start) * 1000)
                if kind == 'UserPromptSubmit':
                    assert 'internal mirror' in result.stdout, result.stdout
        for kind, times in samples.items():
            print(f'{kind:18} n={n} p50={statistics.median(times):.1f} ms p95={p95(times):.1f} ms')


if __name__ == '__main__':
    main()
