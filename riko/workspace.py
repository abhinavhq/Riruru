"""Small local application registry and bounded search over existing Riruru data."""

import json
from pathlib import Path

from riko import memory, repository
from riko.config import ROOT

APPLICATIONS = (
    {'id': 'math', 'name': 'Math Studio', 'records': 'explicitly saved calculations',
     'persistence': '.riruru/math-exports', 'permission': 'private local viewer session',
     'actions': ({'id': 'calculate', 'route': '/api/math', 'required': ('expression',), 'effect': 'read'},
                 {'id': 'save', 'route': '/api/math/export', 'required': ('expression',), 'effect': 'write'})},
    {'id': 'developer', 'name': 'Developer Studio', 'records': 'visible project text',
     'persistence': 'project files', 'permission': 'private local viewer session',
     'actions': ({'id': 'index', 'route': '/api/repository/index', 'required': (), 'effect': 'read'},
                 {'id': 'search', 'route': '/api/repository/search', 'required': ('query',), 'effect': 'read'},
                 {'id': 'preview', 'route': '/api/repository/preview', 'required': ('path', 'old', 'new'), 'effect': 'preview'},
                 {'id': 'apply', 'route': '/api/repository/apply', 'required': ('token',), 'effect': 'write'},
                 {'id': 'cancel', 'route': '/api/repository/cancel', 'required': ('token',), 'effect': 'write'},
                 {'id': 'history', 'route': '/api/repository/history', 'required': (), 'effect': 'read'})},
    {'id': 'memory', 'name': 'Memory', 'records': 'explicitly saved facts',
     'persistence': 'local SQLite', 'permission': 'private local viewer session',
     'actions': ({'id': 'list', 'route': '/api/memory', 'required': (), 'effect': 'read'},)},
)
_IDS = {app['id'] for app in APPLICATIONS}


def applications():
    return {'version': 1,
            'applications': [{**app, 'actions': [{**action, 'required': list(action['required']), 'method':
                              'GET' if action['route'] == '/api/memory' else 'POST'}
                             for action in app['actions']]}
                             for app in APPLICATIONS],
            'scope': 'Existing local tools only; this is not an installed-app marketplace.'}


def search(query, apps=None):
    if not isinstance(query, str) or not 2 <= len(query.strip()) <= 80 or not query.isprintable():
        raise ValueError('Search text must be 2–80 printable characters.')
    if apps is None:
        apps = ['math', 'developer', 'memory']
    if not isinstance(apps, list) or not apps or len(apps) > 3 or any(
            not isinstance(app, str) or app not in _IDS for app in apps) or len(set(apps)) != len(apps):
        raise ValueError('Choose Math Studio, Developer Studio or Memory once each.')
    needle = query.strip().casefold()
    matches = []
    for app in apps:
        if app == 'developer':
            found = repository.search(query)
            matches.extend({'app': app, 'source': item['source'], 'preview': item['line']}
                           for item in found['matches'][:10])
        elif app == 'memory':
            with memory._database() as db:
                rows = db.execute('SELECT fact FROM facts ORDER BY saved DESC LIMIT 500').fetchall()
            for (fact,) in rows:
                if needle in fact.casefold():
                    matches.append({'app': app, 'source': 'saved fact', 'preview': fact[:240]})
                    if sum(item['app'] == app for item in matches) >= 10:
                        break
        else:
            folder = ROOT / '.riruru' / 'math-exports'
            for path in sorted(folder.glob('math-*.json'), reverse=True)[:100]:
                try:
                    if path.is_symlink() or path.stat().st_size > 16_000:
                        continue
                    report = json.loads(path.read_text(encoding='utf-8'))
                    if not isinstance(report, dict):
                        continue
                    expression, exact = report.get('expression'), report.get('exact')
                    if not isinstance(expression, str) or not isinstance(exact, str):
                        continue
                    if needle in (expression + ' ' + exact).casefold():
                        matches.append({'app': app, 'source': path.name,
                                        'preview': f'{expression[:160]} = {exact[:80]}',
                                        'expression': expression[:160]})
                        if sum(item['app'] == app for item in matches) >= 10:
                            break
                except (OSError, ValueError, TypeError):
                    continue
    return {'query': query.strip(), 'matches': matches, 'apps': apps,
            'limits': 'At most 10 results per app; 500 recent facts, 100 recent saved calculations, bounded source search.'}
