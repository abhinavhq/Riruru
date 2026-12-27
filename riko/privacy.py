"""Inventory and erase Riruru-owned local private data on explicit request."""
import sqlite3
from contextlib import closing

from riko import cognitive, memory, runtime
from riko.config import ROOT

TABLES = {
    'conversations': ('turns', 'sessions'),
    'memories': ('facts', 'embeddings', 'cognitive_memories', 'character_development'),
    'learning': ('learning_preferences', 'learning_history', 'learning_feedback'),
    'profiles': ('character_profiles',),
    'reminders': ('reminders',),
    'projects': ('project_tasks', 'projects'),
    'engineering': ('engineering_changes',),
}


def _counts():
    counts = {key: 0 for key in TABLES}
    if not memory.DATABASE.exists():
        return counts
    with closing(sqlite3.connect(memory.DATABASE, timeout=4)) as db:
        existing = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        for category, tables in TABLES.items():
            counts[category] = sum(db.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]
                                   for table in tables if table in existing)
    return counts


def status():
    from riko import activity
    return {
        'counts': _counts(),
        'mathExports': len(list((ROOT / '.riruru' / 'math-exports').glob('math-*.json'))),
        'activitySaved': activity.STATE.exists(),
        'voiceReferences': len(list((ROOT / '.riruru' / 'reference-audio').glob('*.wav'))),
        'transcriptsEnabled': cognitive.options(runtime.snapshot()['settings'].get('cognitive'))['store_transcripts'],
        'microphonePaused': runtime.muted.is_set(),
        'offlineAI': runtime.snapshot()['offlineAI'],
        'note': 'Cloud chat or transcription may send voice or text to the configured provider. Browser data is stored separately on this device.',
    }


def erase(category):
    if category not in {*TABLES, 'voice-references', 'activity', 'math-exports'}:
        raise ValueError('Choose a supported data category.')
    if category == 'activity':
        from riko import activity
        activity.clear()
    elif category == 'voice-references':
        folder = ROOT / '.riruru' / 'reference-audio'
        for path in folder.glob('*.wav'):
            path.unlink()
        runtime.settings({'reference_id': ''})
    elif category == 'math-exports':
        for path in (ROOT / '.riruru' / 'math-exports').glob('math-*.json'):
            path.unlink()
    elif category == 'engineering':
        from riko import repository
        repository.erase_history()
    else:
        if memory.DATABASE.exists():
            with closing(sqlite3.connect(memory.DATABASE, timeout=4)) as db, db:
                existing = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                for table in TABLES[category]:
                    if table in existing:
                        db.execute(f'DELETE FROM {table}')
        if category == 'conversations':
            path = ROOT / 'chat_history.json'
            path.unlink(missing_ok=True)
            cognitive.configure()
            runtime.clear_private_session()
        if category == 'memories':
            from riko import behavior
            behavior.clear_memory()
    return status()
