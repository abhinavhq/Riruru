"""Guided, local physical acceptance without claiming automated evidence."""

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from riko.config import ROOT


STEPS = (
    ('microphone', 'Speak a short phrase. Did Riruru transcribe it correctly?'),
    ('speaker', 'Play a reply. Can you hear Riruru clearly on the selected speaker?'),
    ('wake_word', 'Say Hey Riruru once. Does listening remain active afterward?'),
    ('conversation', 'Have a short live conversation. Are replies relevant?'),
    ('interruption', 'Interrupt a spoken reply. Does obsolete speech stop promptly?'),
    ('expression', 'Trigger two expressions. Does the face visibly change?'),
    ('lip_sync', 'Watch a spoken reply. Does the mouth move in time with audio?'),
    ('animation', 'Try idle, walk, and sit. Do poses and transitions look natural?'),
    ('outfit', 'Switch outfits, save, and reload. Does the visible look persist?'),
    ('export', 'Export and reimport a character. Is the saved model valid?'),
    ('desktop', 'Test the desktop window: drag, pin, transparency, and close.'),
    ('application', 'Open an approved application or website and verify the result.'),
    ('memory', 'Save a synthetic fact, restart, recall it, then delete it.'),
    ('offline', 'Enable offline mode. Are network-dependent features blocked?'),
    ('sleep_wake', 'Sleep and wake Windows. Does Riruru recover cleanly?'),
    ('performance', 'Record Lite FPS, CPU, RAM, and GPU during a real session.'),
)


def _safe_report_path(value):
    target = Path(value).expanduser().resolve()
    root = ROOT.resolve()
    if target == root or root not in target.parents:
        raise ValueError('Acceptance report must be a file inside the Riruru project.')
    if target.suffix.lower() != '.json':
        raise ValueError('Acceptance report must be a JSON file.')
    return target


def run(*, input_fn=input, output=print, report_path=None):
    """Ask for human observations; export statuses only, never free-text notes."""
    target = _safe_report_path(report_path) if report_path is not None else None
    results = []
    output('Riruru Alpha physical acceptance. Enter p=pass, f=fail, s=skip, or q=quit.')
    output('Use synthetic facts for the memory step. No audio or screen data is saved here.')
    for index, (identifier, instruction) in enumerate(STEPS, 1):
        output(f'\n{index}/{len(STEPS)} {instruction}')
        while True:
            try:
                answer = input_fn('Result [p/f/s/q]: ').strip().lower()
            except (EOFError, KeyboardInterrupt):
                answer = 'q'
            if answer in {'p', 'f', 's', 'q'}:
                break
            output('Enter p, f, s, or q.')
        if answer == 'q':
            break
        try:
            note = input_fn('Optional private note (not exported): ').strip()
        except (EOFError, KeyboardInterrupt):
            note = ''
        results.append({'id': identifier, 'status': {'p': 'pass', 'f': 'fail', 's': 'skip'}[answer],
                        'noteProvided': bool(note)})
    counts = {status: sum(row['status'] == status for row in results)
              for status in ('pass', 'fail', 'skip')}
    report = {'schema': 'riruru-alpha-acceptance-v1',
              'createdUtc': datetime.now(timezone.utc).isoformat(),
              'completed': len(results) == len(STEPS),
              'counts': counts, 'results': results}
    output(f"\nRecorded {len(results)}/{len(STEPS)} checks: "
           f"{counts['pass']} pass, {counts['fail']} fail, {counts['skip']} skip.")
    if target is not None:
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = None
        try:
            with tempfile.NamedTemporaryFile('w', encoding='utf-8', dir=target.parent,
                                             prefix='.alpha-acceptance-', suffix='.tmp',
                                             delete=False) as stream:
                temporary = Path(stream.name)
                json.dump(report, stream, indent=2)
                stream.write('\n')
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, target)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
        output(f'Redacted report saved to {target}')
    return report
