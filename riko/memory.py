"""Local SQLite memory and persistent reminder scheduling."""
import re
import sqlite3
from contextlib import contextmanager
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
                    fact TEXT PRIMARY KEY COLLATE NOCASE, saved TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS turns (
                    id INTEGER PRIMARY KEY, prompt TEXT NOT NULL, answer TEXT NOT NULL, saved TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS reminders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, message TEXT NOT NULL, due REAL NOT NULL
                );
            """)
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
    relevant = sorted(
        facts, key=lambda fact: len(keywords & set(re.findall(r"\b\w{3,}\b", fact.casefold()))),
        reverse=True,
    )[:6]
    hour = datetime.now().hour
    time_of_day = "morning" if hour < 12 else "afternoon" if hour < 18 else "evening"
    familiar = "familiar, with occasional playful teasing" if total >= 20 else "friendly and getting acquainted"
    return time_of_day, familiar, relevant


def _save_fact(db, fact):
    db.execute("INSERT OR REPLACE INTO facts VALUES (?,?)", (fact, datetime.now().isoformat()))


def record_turn(text, answer):
    with _database() as db:
        db.execute("INSERT INTO turns(prompt,answer,saved) VALUES (?,?,?)",
                   (text, answer, datetime.now().isoformat()))
        preference = re.fullmatch(r"(?:my name is|i (?:like|love|dislike|prefer|usually)) [^.!?]{1,110}[.!]?",
                                  text.strip(), re.I)
        if preference:
            _save_fact(db, preference[0].rstrip(".!"))


def reply(text):
    command = re.sub(r"^(?:please |(?:can|could|would) you )", "", text.strip(), flags=re.I).rstrip("?! .")
    lower = command.casefold()
    store = re.fullmatch(r"remember that (.+)", command, re.I)
    recall = re.fullmatch(r"(?:recall|search) (?:my )?memory(?: (?:for |about )?(.+))?", command, re.I)
    forget = re.fullmatch(r"forget (?:the )?memory (.+)", command, re.I)
    past = re.fullmatch(r"recall (?:a |our )?conversation about (.+)", command, re.I)
    remind = re.fullmatch(r"remind me to (.+) in (\d+|[a-z]+) (seconds?|minutes?|hours?|days?)", command, re.I)
    cancel = re.fullmatch(r"cancel reminder (\d+|[a-z]+)", lower)
    list_reminders = lower in {"show reminders", "list reminders", "what are my reminders"}
    if not (store or recall or forget or past or remind or cancel or list_reminders):
        return None
    with _database() as db:
        if store:
            _save_fact(db, store[1][:500])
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
            count = db.execute("DELETE FROM facts WHERE fact = ?", (forget[1],)).rowcount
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
            cursor = db.execute("INSERT INTO reminders(message,due) VALUES (?,?)", (remind[1][:500], date.timestamp()))
            return f"Reminder {cursor.lastrowid} is set for {date:%B %d at %I:%M %p}, senpai."
        if cancel:
            identifier = int(cancel[1]) if cancel[1].isdigit() else _NUMBERS.get(cancel[1], 0)
            count = db.execute("DELETE FROM reminders WHERE id = ?", (identifier,)).rowcount
            return "I canceled it, senpai." if count else "That reminder was not found, senpai."
        reminders = db.execute("SELECT id,message,due FROM reminders ORDER BY due").fetchall()
        for number, message, due in reminders:
            print(f"{number}. {datetime.fromtimestamp(due):%Y-%m-%d %H:%M} | {message}")
        return f"You have {len(reminders)} pending reminders, senpai. Details are in the terminal."


def notify_loop(notify, stop, proactive=False, watch_games=False):
    """Deliver due reminders and optional HUD check-ins without using the mic."""
    next_checkin = monotonic() + 600
    next_game_check = monotonic()
    previous_games = set()
    while not stop.is_set():
        if DATABASE.exists():
            try:
                with _database() as db:
                    due = db.execute(
                        "DELETE FROM reminders WHERE due <= ? RETURNING message",
                        (datetime.now().timestamp(),),
                    ).fetchall()
                for message, in due:
                    notify("Reminder", message)
            except sqlite3.Error as exc:
                print(f"[reminders] {exc}")
        if proactive and monotonic() >= next_checkin:
            notify("Riruru", "Hey, senpai. How's it going?")
            next_checkin = monotonic() + 600
        if watch_games and monotonic() >= next_game_check:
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
            except (OSError, SubprocessError) as exc:
                print(f"[games] {exc}")
        stop.wait(1)
