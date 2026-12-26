"""Fail-closed inventory gate for files considered for a public release.

This does not grant a license or build an installer. It reads Git's tracked-file
list so untracked private assets never enter the release candidate by accident.
"""
import json
import subprocess
from pathlib import Path

try:
    from tools.audit_creative_assets import ROOT, inspect
except ModuleNotFoundError:  # direct `python tools/release_preflight.py`
    from audit_creative_assets import ROOT, inspect


def tracked_files(root=ROOT):
    result = subprocess.run(['git', 'ls-files', '--cached', '-z'], cwd=root,
                            check=True, capture_output=True)
    return [name.decode('utf-8', 'replace').replace('\\', '/')
            for name in result.stdout.split(b'\0') if name]


def check_files(paths, root=ROOT, inspect_asset=inspect):
    findings = []
    assets = []
    root = Path(root).resolve()
    for raw in sorted(set(paths)):
        name = raw.replace('\\', '/')
        lower = name.casefold()
        pieces = Path(name).parts
        if not name or name.startswith('/') or '..' in pieces or ':' in name:
            findings.append({'path': name, 'reason': 'unsafe release path'})
            continue
        if (lower == '.env' or (lower.startswith('.env.') and lower != '.env.example') or lower.startswith('.venv/') or
            lower.startswith('.riruru/') or lower.startswith('client/audio/') or
            lower.startswith('deliverables/') or lower in {'chat_history.json', 'riruru-memory.sqlite3'} or
            lower.startswith('client/models/riruru-imported-') or
            lower == 'client/models/riruru-composite.vrm'):
            findings.append({'path': name, 'reason': 'private or restricted file'})
            continue
        source = root / name
        # A tracked link (or a linked parent directory) can resolve outside the
        # checkout and accidentally package private data. Release inputs must
        # resolve inside the checkout, and tracked files cannot be links.
        if source.is_symlink() or not source.resolve().is_relative_to(root):
            findings.append({'path': name, 'reason': 'unsafe release symlink'})
            continue
        if not source.is_file():
            findings.append({'path': name, 'reason': 'tracked file is missing'})
            continue
        if lower.endswith(('.vrm', '.glb')):
            try:
                asset = inspect_asset(source)
            except (OSError, ValueError, KeyError, TypeError):
                findings.append({'path': name, 'reason': 'invalid creative asset'})
                continue
            assets.append(asset)
            if asset['redistribution'] != 'allowed-by-vrm-metadata':
                findings.append({'path': name, 'reason': 'redistribution not cleared by embedded metadata'})
    return {'readyForPublicPackage': not findings,
            'findings': findings, 'creativeAssets': assets,
            'note': 'A clean metadata gate is not proof of copyright, voice consent or third-party license rights.'}


def main():
    result = check_files(tracked_files())
    print(json.dumps(result, indent=2))
    return 0 if result['readyForPublicPackage'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
