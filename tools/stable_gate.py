"""Fail-closed check of known Stable Edition release prerequisites.

Passing this subset does not replace security, installation, voice, or hardware review.
"""

import json
import sys
from pathlib import Path

try:
    from tools.release_preflight import ROOT, check_files, tracked_files
except ModuleNotFoundError:  # direct `python tools/stable_gate.py`
    from release_preflight import ROOT, check_files, tracked_files

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from riko.alpha_acceptance import STEPS


def physical_acceptance(path):
    """Validate the entire human checklist rather than trusting its summary counts."""
    path = Path(path)
    if not path.is_file():
        return {'status': 'missing', 'detail': 'No physical acceptance report was saved.'}
    try:
        if path.stat().st_size > 1_000_000:
            raise ValueError('Report exceeds the size limit.')
        data = json.loads(path.read_text(encoding='utf-8'))
        rows = data['results']
        expected = [identifier for identifier, _ in STEPS]
        if (data.get('schema') != 'riruru-alpha-acceptance-v1' or
                data.get('completed') is not True or not isinstance(rows, list) or
                [row['id'] for row in rows] != expected or
                any(row['status'] not in {'pass', 'fail', 'skip'} for row in rows)):
            raise ValueError('Incomplete or invalid physical acceptance results.')
        counts = {status: sum(row['status'] == status for row in rows)
                  for status in ('pass', 'fail', 'skip')}
        if data.get('counts') != counts:
            raise ValueError('Reported totals do not match individual results.')
        if counts['fail'] or counts['skip']:
            return {'status': 'incomplete', 'counts': counts,
                    'detail': 'Every required physical check needs an observed pass.'}
        return {'status': 'passed', 'counts': counts,
                'detail': 'All checklist results were marked passed by a human; independent review remains required.'}
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError, TypeError, KeyError) as exc:
        return {'status': 'invalid', 'detail': str(exc)}


def evaluate(*, manual_path=None, root=ROOT):
    root = Path(root)
    assets = check_files(tracked_files(root), root=root)
    manual = physical_acceptance(manual_path or root / '.riruru' / 'alpha-acceptance.json')
    return {
        'knownPrerequisitesPassed': assets['readyForPublicPackage'] and manual['status'] == 'passed',
        'assets': {'status': 'passed' if assets['readyForPublicPackage'] else 'blocked',
                   'findings': assets['findings']},
        'physicalAcceptance': manual,
        'remainingIndependentReviews': ['security', 'clean installation', 'live voice and avatar',
                                        'target hardware performance', 'update and rollback'],
        'note': 'This check covers known prerequisites only. It cannot declare Riruru stable.'
    }


def main():
    result = evaluate()
    print(json.dumps(result, indent=2))
    return 0 if result['knownPrerequisitesPassed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
