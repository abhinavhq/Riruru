"""Local SQLite memory and persistent reminder scheduling."""
import re
import sqlite3
from contextlib import closing, contextmanager
from datetime import datetime, timedelta
from threading import Event
from time import monotonic

from riko.config import ROOT

DATABASE = ROOT / "riruru-memory.sqlite3"
_NUMBERS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "ten": 10,
            "fifteen": 15, "twenty": 20, "thirty": 30}
_STOP_WORDS = {"about", "what", "remember", "please", "riruru", "from", "with", "that", "this"}


@contextmanager
def _database():
    connection = sqlite3.connect(DATABASE, timeout=4)
    try:
        with connection:
            connection.executescript("""
                CREATE TABLE IF NOT EXISTS facts (
                    fact TEXT PRIMARY KEY COLLATE NOCASE, saved TEXT NOT NULL,
                    source TEXT NOT NULL DEFAULT 'legacy-unknown'
                );
                CREATE TABLE IF NOT EXISTS turns (
                    id INTEGER PRIMARY KEY, prompt TEXT NOT NULL, answer TEXT NOT NULL, saved TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS reminders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, message TEXT NOT NULL, due REAL NOT NULL,
                    missed_policy TEXT NOT NULL DEFAULT 'run_once', grace_seconds INTEGER NOT NULL DEFAULT 300
                );
                CREATE TABLE IF NOT EXISTS sessions (
                    id INTEGER PRIMARY KEY, started TEXT NOT NULL, ended TEXT NOT NULL,
                    summary TEXT NOT NULL, consumed INTEGER NOT NULL DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS projects (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL UNIQUE COLLATE NOCASE,
                    created TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS project_tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, project_id INTEGER NOT NULL,
                    title TEXT NOT NULL, operation TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'pending', result TEXT NOT NULL DEFAULT '',
                    owner_session TEXT NOT NULL DEFAULT '', owner_pid INTEGER NOT NULL DEFAULT 0,
                    owner_started REAL NOT NULL DEFAULT 0, updated TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS engineering_changes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, path TEXT NOT NULL,
                    old_hash TEXT NOT NULL, new_hash TEXT NOT NULL,
                    status TEXT NOT NULL, created TEXT NOT NULL
                );
            """)
            if not any(row[1] == "source" for row in connection.execute("PRAGMA table_info(facts)")):
                connection.execute("ALTER TABLE facts ADD COLUMN source TEXT NOT NULL DEFAULT 'legacy-unknown'")
            reminder_columns = {row[1] for row in connection.execute("PRAGMA table_info(reminders)")}
            if "missed_policy" not in reminder_columns:
                connection.execute("ALTER TABLE reminders ADD COLUMN missed_policy TEXT NOT NULL DEFAULT 'run_once'")
            if "grace_seconds" not in reminder_columns:
                connection.execute("ALTER TABLE reminders ADD COLUMN grace_seconds INTEGER NOT NULL DEFAULT 300")
            task_columns = {row[1] for row in connection.execute("PRAGMA table_info(project_tasks)")}
            if "owner_pid" not in task_columns:
                connection.execute("ALTER TABLE project_tasks ADD COLUMN owner_pid INTEGER NOT NULL DEFAULT 0")
            if "owner_started" not in task_columns:
                connection.execute("ALTER TABLE project_tasks ADD COLUMN owner_started REAL NOT NULL DEFAULT 0")
            yield connection
    finally:
        connection.close()


def context(text):
    """Return recent and topic-matched facts, plus familiarity and time of day."""
    keywords = set(re.findall(r"\b\w{3,}\b", text.casefold())) - _STOP_WORDS
    with _database() as db:
        rows = db.execute("SELECT fact FROM facts ORDER BY saved DESC").fetchall()
        total = db.execute("SELECT COUNT(*) FROM turns").fetchone()[0]
    facts = [row[0] for row in rows]
    scored = [
        (len(keywords & set(re.findall(r"\b\w{3,}\b", fact.casefold()))), fact)
        for fact in facts
    ]
    relevant = [fact for score, fact in sorted(scored, key=lambda item: item[0], reverse=True)
                if score > 0][:6]
    from riko import runtime
    if runtime.snapshot()["settings"].get("semantic_memory", False):
        from riko.semantic import recall
        semantic = recall(text, facts)
        relevant = list(dict.fromkeys([*semantic, *relevant]))[:6]
    hour = datetime.now().hour
    time_of_day = "morning" if hour < 12 else "afternoon" if hour < 18 else "evening"
    familiar = "familiar, with occasional playful teasing" if total >= 20 else "friendly and getting acquainted"
    return time_of_day, familiar, relevant


def _save_fact(db, fact, source):
    db.execute("INSERT OR REPLACE INTO facts(fact,saved,source) VALUES (?,?,?)",
               (fact, datetime.now().isoformat(), source))


def facts():
    with _database() as db:
        return [{"fact": fact, "saved": saved, "source": source} for fact, saved, source in
                db.execute("SELECT fact,saved,source FROM facts ORDER BY saved DESC")]


def forget(fact):
    if not isinstance(fact, str) or not fact or len(fact) > 1000:
        raise ValueError("Choose an exact saved memory.")
    with _database() as db:
        return _forget(db, fact)


def _forget(db, fact):
    removed = bool(db.execute("DELETE FROM facts WHERE fact = ?", (fact,)).rowcount)
    if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='embeddings'").fetchone():
        db.execute("DELETE FROM embeddings WHERE fact = ? COLLATE NOCASE", (fact,))
    return removed


def record_turn(text, answer):
    with _database() as db:
        db.execute("INSERT INTO turns(prompt,answer,saved) VALUES (?,?,?)",
                   (text, answer, datetime.now().isoformat()))
        preference = re.fullmatch(r"(?:my name is|i (?:like|love|dislike|prefer|usually)) [^.!?]{1,110}[.!]?",
                                  text.strip(), re.I)
        if preference:
            _save_fact(db, preference[0].rstrip(".!"), "stated-preference")


def start_session():
    """Return a finalizer capturing this database, including during test isolation."""
    started = datetime.now().isoformat()
    location = DATABASE
    with _database():
        pass
    def finish():
        if not location.exists():
            return
        try:
            with closing(sqlite3.connect(location, timeout=4)) as db, db:
                rows = db.execute("SELECT prompt FROM turns WHERE saved >= ? ORDER BY id DESC LIMIT 8",
                                  (started,)).fetchall()
                topics = list(dict.fromkeys(row[0][:150] for row in reversed(rows)))
                if topics:
                    db.execute("INSERT INTO sessions(started,ended,summary) VALUES (?,?,?)",
                               (started, datetime.now().isoformat(), "We discussed " + "; ".join(topics)))
        except sqlite3.Error as exc:
            print("[memory] Session recap could not be saved: " + type(exc).__name__)
    return finish


def previous_summary():
    today = datetime.now().date().isoformat()
    with _database() as db:
        row = db.execute("SELECT id,summary FROM sessions WHERE ended < ? AND consumed=0 ORDER BY id DESC LIMIT 1",
                         (today,)).fetchone()
        if row:
            db.execute("UPDATE sessions SET consumed=1 WHERE id=?", (row[0],))
    return row[1] if row else ""


def reply(text):
    command = re.sub(r"^(?:please |(?:can|could|would) you )", "", text.strip(), flags=re.I).rstrip("?! .")
    lower = command.casefold()
    store = re.fullmatch(r"remember that (.+)", command, re.I)
    recall = re.fullmatch(r"(?:recall|search) (?:my )?memory(?: (?:for |about )?(.+))?", command, re.I)
    forget = re.fullmatch(r"forget (?:the )?memory (.+)", command, re.I)
    past = re.fullmatch(r"recall (?:a |our )?conversation about (.+)", command, re.I)
    remind = re.fullmatch(r"remind me to (.+) in (\d+|[a-z]+) (seconds?|minutes?|hours?|days?)(?:,? (skip if missed|expire if missed))?", command, re.I)
    cancel = re.fullmatch(r"cancel reminder (\d+|[a-z]+)", lower)
    list_reminders = lower in {"show reminders", "list reminders", "what are my reminders"}
    if not (store or recall or forget or past or remind or cancel or list_reminders):
        return None
    with _database() as db:
        if store:
            _save_fact(db, store[1][:500], "remember-command")
            return "I'll remember that, senpai."
        if recall:
            query = (recall[1] or "").casefold()
            facts = [fact for fact, in db.execute("SELECT fact FROM facts ORDER BY saved DESC")
                     if query in fact.casefold()]
            for fact in facts[:8]:
                print(fact)
            if not facts:
                return "I found no matching memories, senpai."
            return f"Here's what I remember, senpai. {facts[0]}"
        if forget:
            count = _forget(db, forget[1])
            return "I removed that memory, senpai." if count else "Say the exact memory to forget, senpai."
        if past:
            match = db.execute(
                "SELECT prompt,answer FROM turns WHERE instr(lower(prompt || ' ' || answer),?) > 0 "
                "ORDER BY id DESC LIMIT 1", (past[1].casefold(),),
            ).fetchone()
            if not match:
                return "I found no matching chat in my local memory, senpai."
            print(f"You: {match[0]}\nRiruru: {match[1]}")
            return "I found a past conversation and printed it in the terminal, senpai."
        if remind:
            amount = int(remind[2]) if remind[2].isdigit() else _NUMBERS.get(remind[2].casefold(), 0)
            unit = remind[3].casefold().rstrip("s")
            seconds = amount * {"second": 1, "minute": 60, "hour": 3600, "day": 86400}[unit]
            if not 0 < seconds <= 366 * 86400:
                return "Choose a reminder time between one second and one year, senpai."
            date = datetime.now() + timedelta(seconds=seconds)
            policy = "skip" if remind[4] and remind[4].casefold() == "skip if missed" else ("expire" if remind[4] else "run_once")
            cursor = db.execute("INSERT INTO reminders(message,due,missed_policy) VALUES (?,?,?)",
                                (remind[1][:500], date.timestamp(), policy))
            identifier = cursor.lastrowid
            from riko import background, runtime
            native = runtime.snapshot()["settings"].get("native_reminders", False)
            scheduled = background.schedule(identifier, date.timestamp()) if native else False
            return (f"Reminder {identifier} is set for {date:%B %d at %I:%M %p}, senpai. "
                    + ("It will be skipped if more than five minutes late. " if policy != "run_once" else "")
                    + ("Windows can alert you even when Riruru is closed." if scheduled
                       else "Keep Riruru running for the alert."))
        if cancel:
            identifier = int(cancel[1]) if cancel[1].isdigit() else _NUMBERS.get(cancel[1], 0)
            count = db.execute("DELETE FROM reminders WHERE id = ?", (identifier,)).rowcount
            from riko import background, runtime
            if count and runtime.snapshot()["settings"].get("native_reminders", False):
                background.cancel(identifier)
            return "I canceled it, senpai." if count else "That reminder was not found, senpai."
        reminders = db.execute("SELECT id,message,due FROM reminders ORDER BY due").fetchall()
        for number, message, due in reminders:
            print(f"{number}. {datetime.fromtimestamp(due):%Y-%m-%d %H:%M} | {message}")
        return f"You have {len(reminders)} pending reminders, senpai. Details are in the terminal."


def claim_due_reminders(now=None, identifier=None):
    """Atomically claim due jobs; expire only jobs explicitly configured to skip late runs."""
    now = datetime.now().timestamp() if now is None else now
    with _database() as db:
        if identifier is None:
            rows = db.execute("DELETE FROM reminders WHERE due <= ? RETURNING message,due,missed_policy,grace_seconds",
                              (now,)).fetchall()
        else:
            rows = db.execute("DELETE FROM reminders WHERE id = ? AND due <= ? RETURNING message,due,missed_policy,grace_seconds",
                              (identifier, now + 1)).fetchall()
    return [message for message, due, policy, grace in rows
            if policy == "run_once" or (policy in {"skip", "expire"} and now - due <= grace)]


def notify_loop(notify, stop, proactive=False, watch_games=False):
    """Deliver due reminders and optional HUD check-ins without using the mic."""
    next_checkin = monotonic() + 600
    checkin_signature=None
    next_game_check = monotonic()
    previous_games = set()
    next_game_comment = monotonic() + 600
    while not stop.is_set():
        from riko import runtime
        settings = runtime.snapshot()["settings"]
        from riko import behavior,cognitive
        opts=behavior.options(settings.get('behavior'))
        signature=(settings.get('check_ins',proactive),cognitive.options(settings.get('cognitive'))['initiative'],opts['checkin_minutes'])
        if signature!=checkin_signature:
            next_checkin=monotonic()+opts['checkin_minutes']*60
            checkin_signature=signature
        if DATABASE.exists():
            try:
                for message in claim_due_reminders():
                    notify("Reminder", message)
            except sqlite3.Error as exc:
                print(f"[reminders] {exc}")
        from riko import behavior
        if settings.get("check_ins", proactive) and behavior.proactive_allowed(settings) and monotonic() >= next_checkin:
            hour = datetime.now().hour
            greeting = "morning" if hour < 12 else "afternoon" if hour < 18 else "evening"
            from riko import cognitive
            suggestion=cognitive.initiative(settings)
            if suggestion:notify('Riruru',suggestion)
            opts = behavior.options(settings.get('behavior'))
            next_checkin = monotonic() + opts['checkin_minutes']*60
        if settings.get("watch_games", watch_games) and monotonic() >= next_game_check:
            from riko import desktop
            from subprocess import SubprocessError

            next_game_check = monotonic() + 30
            try:
                games = set(desktop.active_games())
                for name in sorted(games - previous_games):
                    notify("Gaming", f"Have fun playing {name}, senpai.")
                for name in sorted(previous_games - games):
                    notify("Gaming", f"Finished playing {name}? Hope it went well, senpai.")
                previous_games = games
                if games and monotonic() >= next_game_comment:
                    notify("Gaming", f"Still playing {', '.join(sorted(games))}? Enjoy your game, senpai.")
                    next_game_comment = monotonic() + 600
            except (OSError, SubprocessError) as exc:
                print(f"[games] {exc}")
        stop.wait(1)
