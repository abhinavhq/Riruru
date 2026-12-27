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
OFFICIAL_FIXTURE_SHA256 = '2780401c05f2346fae4dac93e3f9bd7a0b9e205f9d3233f0069ceafeed737995'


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
    if not isinstance(spec, dict) or spec.get('version') != 1 or not isinstance(spec.get('id'), str):
        raise ValueError('Unsupported evaluation manifest.')
    canonical = json.dumps(spec, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    fixture_hash = hashlib.sha256(canonical).hexdigest()
    official = spec['id'] == 'paragon-math-v1'
    if official and fixture_hash != OFFICIAL_FIXTURE_SHA256:
        raise ValueError('Official evaluation fixture was modified; use a new test ID.')
    if not official and not spec['id'].startswith('test-'):
        raise ValueError('Custom evaluations must use a test- ID.')
    threshold = spec.get('threshold')
    if isinstance(threshold, bool) or not isinstance(threshold, (int, float)) or not 0 <= threshold <= 1:
        raise ValueError('Evaluation threshold must be between 0 and 1.')
    if not isinstance(spec.get('capability'), str):
        raise ValueError('Evaluation capability must be text.')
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
            'fixture_sha256': fixture_hash, 'official_fixture': official,
            'source_sha256': hashlib.sha256(Path(math_engine.__file__).read_bytes()).hexdigest(),
            'python': sys.version.split()[0],
            'isolated': True, 'external_provider': False,
            'cases': results, 'passed': passed, 'total': len(results),
            'score': passed / len(results), 'threshold': threshold,
            'accepted': passed / len(results) >= threshold}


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
