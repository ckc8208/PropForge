# SPDX-License-Identifier: GPL-3.0-or-later
"""Batch processing: run the selected PropForge steps over many mesh objects.

`run_batch` is pure Python: every step is a callable ``step(obj) -> detail``
so one failing object or step never stops the rest. Raised exceptions become
FAILED entries; nothing is swallowed silently.
"""

STEP_ORDER = ('topology', 'uv', 'render', 'export')
STEP_LABELS = {'topology': 'Topology', 'uv': 'UV', 'render': 'Review renders', 'export': 'Export'}


def run_batch(names, steps, runner, progress=None):
    """Run `steps` (keys in STEP_ORDER) for every name; return result dicts.

    `runner(name, step)` performs one step and returns (ok, detail). It may raise.
    """
    ordered = [s for s in STEP_ORDER if s in steps]
    results = []
    total = max(1, len(names) * len(ordered))
    done = 0
    for name in names:
        entry = {'name': name, 'steps': []}
        for step in ordered:
            try:
                ok, detail = runner(name, step)
            except Exception as exc:  # report and continue with the next step/object
                ok, detail = False, f'{type(exc).__name__}: {exc}'
            entry['steps'].append({'step': step, 'ok': bool(ok), 'detail': str(detail)})
            done += 1
            if progress:
                progress(done / total)
        entry['ok'] = all(s['ok'] for s in entry['steps'])
        results.append(entry)
    return results


def format_batch_summary(results, steps):
    ordered = [s for s in STEP_ORDER if s in steps]
    failed = [r for r in results if not r['ok']]
    lines = [
        'PROPFORGE -- BATCH SUMMARY',
        'Steps: ' + (', '.join(STEP_LABELS[s] for s in ordered) or '(none)'),
        f'Objects: {len(results)} | Passed: {len(results) - len(failed)} | Failed: {len(failed)}',
        '',
    ]
    for entry in results:
        lines.append(('PASS ' if entry['ok'] else 'FAIL ') + entry['name'])
        for step in entry['steps']:
            mark = 'ok  ' if step['ok'] else 'FAIL'
            lines.append(f"  [{mark}] {STEP_LABELS[step['step']]}: {step['detail']}")
    return '\n'.join(lines) + '\n'
