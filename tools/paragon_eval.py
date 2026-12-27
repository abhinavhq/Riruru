"""Versioned, offline evaluation of existing deterministic Riruru capabilities."""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from riko import math_engine  # noqa: E402

MANIFEST = ROOT / 'evals' / 'paragon-v1.json'


def _revision():
    try:
        result = subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], cwd=ROOT,
                                capture_output=True, text=True, timeout=3, check=True)
        return result.stdout.strip()
    except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
        return None


def _dirty():
    try:
        result = subprocess.run(['git', 'status', '--porcelain'], cwd=ROOT,
                                capture_output=True, text=True, timeout=3, check=True)
        return bool(result.stdout.strip())
    except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
        return None


def run(manifest=MANIFEST):
    """Evaluate only built-in arithmetic fixtures; never use personal data or a model."""
    manifest_bytes = Path(manifest).read_bytes()
    spec = json.loads(manifest_bytes.decode('utf-8'))
    if spec.get('version') != 1 or spec.get('id') != 'paragon-math-v1':
        raise ValueError('Unsupported evaluation manifest.')
    cases = spec.get('cases')
    if not isinstance(cases, list) or not 1 <= len(cases) <= 100:
        raise ValueError('Evaluation must contain 1–100 cases.')
    identifiers = set()
    results = []
    for case in cases:
        if not isinstance(case, dict) or not isinstance(case.get('id'), str) or case['id'] in identifiers:
            raise ValueError('Evaluation case IDs must be unique strings.')
        identifiers.add(case['id'])
        expression = case.get('expression')
        if not isinstance(expression, str) or not 1 <= len(expression) <= 160:
            raise ValueError('Evaluation expressions must be 1–160 characters.')
        if ('exact' in case) == ('error' in case):
            raise ValueError('A case needs exactly one exact result or expected error.')
        expected = case.get('exact', case.get('error'))
        if not isinstance(expected, str):
            raise ValueError('Expected outcome must be text.')
        started = time.perf_counter_ns()
        try:
            actual = math_engine.calculate(expression)
            observed = actual['exact'] if actual['verified'] else 'unverified result'
        except ValueError as exc:
            observed = str(exc)
        elapsed_ms = (time.perf_counter_ns() - started) / 1_000_000
        results.append({'id': case['id'], 'passed': observed == expected,
                        'expected': expected, 'observed': observed,
                        'elapsed_ms': round(elapsed_ms, 3)})
    passed = sum(case['passed'] for case in results)
    return {'manifest': spec['id'], 'version': spec['version'],
            'capability': spec['capability'], 'run_at_utc': datetime.now(timezone.utc).isoformat(),
            'revision': _revision(), 'dirty_worktree': _dirty(),
            'manifest_sha256': hashlib.sha256(manifest_bytes).hexdigest(),
            'python': sys.version.split()[0],
            'isolated': True, 'external_provider': False,
            'cases': results, 'passed': passed, 'total': len(results),
            'score': passed / len(results), 'threshold': spec['threshold'],
            'accepted': passed / len(results) >= spec['threshold']}


def save(report, destination):
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile('w', encoding='utf-8', dir=destination.parent,
                                         suffix='.tmp', delete=False) as stream:
            temporary = stream.name
            json.dump(report, stream, indent=2, ensure_ascii=False)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, destination)
    finally:
        if temporary and os.path.exists(temporary):
            os.unlink(temporary)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, help='Save JSON results to this explicit path')
    args = parser.parse_args()
    report = run()
    if args.output:
        save(report, args.output)
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if report['accepted'] else 1)
