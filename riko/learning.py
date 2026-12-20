"""Explicit, reversible response preferences. No model training or code changes."""
import re
import time
from riko import memory

CHOICES = {'length': {'brief', 'detailed'}, 'address': {'neutral', 'senpai'}}


def _init(db):
    db.execute('''CREATE TABLE IF NOT EXISTS learning_preferences (
        category TEXT PRIMARY KEY, value TEXT NOT NULL, updated REAL NOT NULL)''')
    db.execute('''CREATE TABLE IF NOT EXISTS learning_history (
        id INTEGER PRIMARY KEY, category TEXT NOT NULL, previous TEXT,
        value TEXT, action TEXT NOT NULL, at REAL NOT NULL)''')
    db.execute('''CREATE TABLE IF NOT EXISTS learning_feedback (
        id INTEGER PRIMARY KEY, rating TEXT NOT NULL, note TEXT NOT NULL, at REAL NOT NULL)''')


def snapshot():
    with memory._database() as db:
        _init(db)
        choices = dict(db.execute('SELECT category,value FROM learning_preferences'))
        history = [dict(id=i, category=c, previous=p, value=v, action=a, at=t)
                   for i,c,p,v,a,t in db.execute('SELECT id,category,previous,value,action,at FROM learning_history ORDER BY id DESC LIMIT 30')]
        feedback = [dict(id=i, rating=r, note=n, at=t) for i,r,n,t in
                    db.execute('SELECT id,rating,note,at FROM learning_feedback ORDER BY id DESC LIMIT 30')]
    return {'preferences': choices, 'history': history, 'feedback': feedback,
            'note': 'Explicit prompt preferences only; model weights are unchanged.'}


def set_preference(category, value):
    if not isinstance(category, str) or category not in CHOICES or (value is not None and value not in CHOICES[category]):
        raise ValueError('Choose a supported response preference.')
    with memory._database() as db:
        _init(db)
        row = db.execute('SELECT value FROM learning_preferences WHERE category=?', (category,)).fetchone()
        previous = row[0] if row else None
        if previous != value:
            if value is None:
                db.execute('DELETE FROM learning_preferences WHERE category=?', (category,))
            else:
                db.execute('INSERT OR REPLACE INTO learning_preferences VALUES (?,?,?)', (category,value,time.time()))
            db.execute('INSERT INTO learning_history(category,previous,value,action,at) VALUES (?,?,?,?,?)',
                       (category,previous,value,'set',time.time()))
    return snapshot()


def rollback(identifier):
    if type(identifier) is not int or identifier < 1:
        raise ValueError('Choose a learning history entry.')
    with memory._database() as db:
        _init(db)
        row = db.execute('SELECT category,previous,value,action FROM learning_history WHERE id=?', (identifier,)).fetchone()
        if not row or row[3] != 'set':
            raise ValueError('Choose a saved preference change.')
        category, previous, value, _ = row
        current = db.execute('SELECT value FROM learning_preferences WHERE category=?', (category,)).fetchone()
        current_value = current[0] if current else None
        if current_value != value:
            raise ValueError('A newer preference conflicts with this rollback.')
        if previous is None:
            db.execute('DELETE FROM learning_preferences WHERE category=?', (category,))
        else:
            db.execute('INSERT OR REPLACE INTO learning_preferences VALUES (?,?,?)',
                       (category,previous,time.time()))
        db.execute('INSERT INTO learning_history(category,previous,value,action,at) VALUES (?,?,?,?,?)',
                   (category,value,previous,'rollback',time.time()))
    return snapshot()


def record_feedback(rating, note=''):
    if rating not in {'positive','negative'} or not isinstance(note,str) or len(note)>300 or not note.isprintable():
        raise ValueError('Choose positive or negative feedback and an optional short note.')
    with memory._database() as db:
        _init(db)
        db.execute('INSERT INTO learning_feedback(rating,note,at) VALUES (?,?,?)', (rating,note.strip(),time.time()))
    return snapshot()


def clear():
    with memory._database() as db:
        _init(db)
        for table in ('learning_preferences','learning_history','learning_feedback'):
            db.execute(f'DELETE FROM {table}')
    return snapshot()


def prompt():
    with memory._database() as db:
        _init(db)
        choices = dict(db.execute('SELECT category,value FROM learning_preferences'))
    rules = []
    if choices.get('length') == 'brief': rules.append('The user explicitly prefers brief replies.')
    if choices.get('length') == 'detailed': rules.append('The user explicitly prefers detailed replies when useful.')
    if choices.get('address') == 'neutral': rules.append('The user explicitly prefers no pet name or senpai address.')
    if choices.get('address') == 'senpai': rules.append('The user explicitly prefers being addressed as senpai occasionally.')
    return ' '.join(rules)


def apply_address_preference(answer):
    """Remove only a vocative pet name when the user selected neutral address."""
    if not isinstance(answer, str):
        return answer
    with memory._database() as db:
        _init(db)
        row = db.execute('SELECT value FROM learning_preferences WHERE category=?', ('address',)).fetchone()
    if not row or row[0] != 'neutral':
        return answer
    answer = re.sub(r'(?i)^\s*senpai[,!]\s*', '', answer)
    return re.sub(r'(?i),\s*senpai\b(?=[.!?…]|$)', '', answer)
