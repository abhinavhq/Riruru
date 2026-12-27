"""Local actions shared by Riruru's typed and spoken commands."""
import ctypes
import ctypes.wintypes
import os
import re
import shutil
import subprocess
import threading
from datetime import datetime
from itertools import chain
from pathlib import Path

from riko.config import ROOT
from riko import clock

NOTES = ROOT / "riruru-notes.txt"
PROJECT_DIRS = ("riko", "client", "docs", "character_files")
FILE_TYPES = {".py", ".md", ".yaml", ".toml", ".html", ".ts", ".tsx", ".js", ".css", ".vrm", ".glb", ".png"}
APP_NAMES = {"notepad": "notepad.exe", "calculator": "calc.exe", "file explorer": "explorer.exe",
             "explorer": "explorer.exe", "paint": "mspaint.exe"}
NUMBERS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "ten": 10,
           "fifteen": 15, "twenty": 20, "thirty": 30, "sixty": 60}
_notes_written = []


def _status():
    disk = shutil.disk_usage(ROOT)
    message = f"The project drive has {disk.free / 1024**3:.0f} gigabytes free"
    if os.name == "nt":
        class MemoryStatus(ctypes.Structure):
            _fields_ = [
                ("length", ctypes.wintypes.DWORD), ("load", ctypes.wintypes.DWORD),
                ("total", ctypes.c_uint64), ("available", ctypes.c_uint64),
                ("page_total", ctypes.c_uint64), ("page_available", ctypes.c_uint64),
                ("virtual_total", ctypes.c_uint64), ("virtual_available", ctypes.c_uint64),
                ("extended_available", ctypes.c_uint64),
            ]

        memory = MemoryStatus(length=ctypes.sizeof(MemoryStatus))
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory)):
            message += f", and Windows has {memory.available / 1024**3:.1f} gigabytes of RAM available"
    return message + ", senpai."


def _find_files(query):
    query = query.casefold()
    def project_files():
        for name in PROJECT_DIRS:
            for folder, subdirs, filenames in os.walk(ROOT / name):
                subdirs[:] = [d for d in subdirs if d not in {"node_modules", "__pycache__"}]
                yield from (Path(folder) / file for file in filenames)
    files = sorted(
        (path for path in chain(ROOT.iterdir(), project_files())
         if path.suffix.casefold() in FILE_TYPES and path.is_file()
         and query in path.name.casefold()),
        key=lambda path: (path.name.casefold() != query, path.as_posix().casefold()),
    )[:8]
    for path in files:
        print(path)
    if files:
        return f"I found {len(files)} project files, senpai. Their paths are in the terminal."
    return "I couldn't find that filename in the project, senpai."


def _launch(app):
    if os.name != "nt":
        return "That app shortcut requires Windows, senpai."
    windows = os.environ.get("SystemRoot", r"C:\Windows")
    executable = os.path.join(windows, APP_NAMES[app]) if APP_NAMES[app] == "explorer.exe" else (
        os.path.join(windows, "System32", APP_NAMES[app])
    )
    args = [executable, str(ROOT)] if APP_NAMES[app] == "explorer.exe" else [executable]
    subprocess.Popen(args, cwd=ROOT)
    return f"I opened {app}, senpai."


def _timer_finished(label):
    print(f"\n[riruru] Timer finished: {label}", flush=True)
    if os.name == "nt":
        import winsound
        winsound.MessageBeep()


def reply(user_text, summarize=None):
    current_time = clock.reply(user_text)
    if current_time is not None:
        return current_time
    command = re.sub(r"^(?:(?:can|could|would) you|please)\s+", "", user_text.strip(), flags=re.I)
    original = command
    command = command.rstrip(".?!").strip()
    lower = command.casefold()
    try:
        if lower in {"what can you do", "show commands", "help"}:
            print("\nRiruru commands\n"
                  "  Open Notepad, Calculator, Paint or File Explorer\n"
                  "  System status | What time is it | What date is it\n"
                  "  Find project file README | Take a note: buy tea | Show notes\n"
                  "  Set a timer for 5 minutes\n"
                  "  Search for Pokémon | Open result 1 | Read result 1\n"
                  "  Weather in Mumbai | Bitcoin price | Headlines | Directions to Mumbai Airport\n"
                  "  Remember that I like tea | Recall memory about tea | Show reminders\n"
                  "  Remind me to drink water in ten minutes | What game am I playing\n"
                  "  Create project Riruru | Add project task Check readme to Riruru\n"
                  "  Set project task 1 operation inspect project file README.md | Run project task 1\n"
                  "  Resume project task 1 | Project report Riruru\n"
                  "  Calculate (1/3 + 1/6) * 12 | Math Studio in companion tools\n"
                  "  Open Spotify | Volume down | New tab | Show emotions\n"
                  "  Open wikipedia.org | Scrape https://example.com")
            return "I can check your laptop, open apps, remember notes, set timers, and use the web. The terminal has examples, senpai."
        if lower in {"system status", "check system status", "check my laptop", "run diagnostics"}:
            return _status()
        if lower in {"what date is it", "what day is it", "what's the date", "current date"}:
            return datetime.now().strftime("It's %A, %B %d, %Y, senpai.")
        if lower.startswith(("open ", "launch ", "start ")):
            app = lower.split(" ", 1)[1].removeprefix("the ")
            if app in APP_NAMES:
                return _launch(app)
        match = re.fullmatch(r"find (?:a |the )?(?:project )?files?(?: named| called)? (.+)", command, re.I)
        if not match:
            match = re.fullmatch(r"search(?: for)? (.+?) (?:on|in) (?:the )?file explorer", command, re.I)
        if match:
            return _find_files(match[1].strip('"'))
        match = re.fullmatch(r"(read|summarize) (?:project )?file (.+)", command, re.I)
        if match:
            path = (ROOT / match[2].strip('"')).resolve()
            readable = {".py", ".md", ".yaml", ".toml", ".html", ".js", ".css"}
            if not path.is_relative_to(ROOT) or path.suffix.lower() not in readable or not path.is_file():
                return "Give me the path of a supported project text file, senpai."
            relative = path.relative_to(ROOT)
            if any(part.startswith(".") for part in relative.parts) or (
                len(relative.parts) > 1 and relative.parts[0] not in PROJECT_DIRS
            ):
                return "That file is outside the project reading folders, senpai."
            with path.open(encoding="utf-8-sig", errors="replace") as stream:
                excerpt = stream.read(9000)
            if match[1].lower() == "summarize" and summarize:
                return summarize(excerpt)
            print(excerpt)
            return "I printed the file excerpt, senpai."
        match = re.fullmatch(r"(?:recall|search) (?:my )?notes (?:for |about )?(.+)", command, re.I)
        if match:
            query = match[1].casefold()
            notes = NOTES.read_text(encoding="utf-8").splitlines() if NOTES.exists() else []
            found = [note for note in notes if query in note.split("  ", 1)[-1].casefold()]
            if not found:
                return "I couldn't find a matching note, senpai."
            print("\n".join(found))
            return "I found this in your notes, senpai. " + found[-1].split("  ", 1)[-1][:350]
        match = re.match(r"^(?:take a note|write a note|save a note|remember this|note)(?::\s*|\s+)(.+)", original, re.I | re.S)
        if match:
            note = " ".join(match[1].split())
            entry = f"{datetime.now().isoformat(timespec='minutes')}  {note}\n".encode("utf-8")
            with NOTES.open("ab") as stream:
                offset = stream.tell()
                stream.write(entry)
            _notes_written.append((NOTES, offset, entry))
            return "I saved that note, senpai."
        if lower == "undo last note":
            if not _notes_written or _notes_written[-1][0] != NOTES or not NOTES.exists():
                return "There is no note from this session to undo, senpai."
            _, offset, entry = _notes_written[-1]
            with NOTES.open("r+b") as stream:
                stream.seek(offset)
                if stream.read() != entry:
                    return "The notebook changed since that note. I left it alone, senpai."
                stream.truncate(offset)
            _notes_written.pop()
            return "I removed the last note I saved, senpai."
        if lower in {"show notes", "show my notes", "read my notes", "what are my notes"}:
            if not NOTES.exists():
                return "Your notebook is empty, senpai."
            notes = NOTES.read_text(encoding="utf-8").splitlines()
            if not notes:
                return "Your notebook is empty, senpai."
            print("\n".join(notes))
            if lower == "read my notes":
                recent = [line.split("  ", 1)[-1] for line in notes[-3:]]
                return "Here are your latest notes, senpai. " + " ".join(recent)[:500]
            return "Your notes are in the terminal, senpai."
        match = re.fullmatch(r"(?:set|start) (?:a )?timer(?: for)? (\d+|[a-z]+) (seconds?|minutes?|hours?)", lower)
        if match:
            amount = int(match[1]) if match[1].isdigit() else NUMBERS.get(match[1], 0)
            unit = match[2].rstrip("s")
            seconds = amount * {"second": 1, "minute": 60, "hour": 3600}[unit]
            if not 0 < seconds <= 86400:
                return "Choose a timer between one second and 24 hours, senpai."
            label = f"{amount} {unit}{'s' if amount != 1 else ''}"
            timer = threading.Timer(seconds, _timer_finished, args=(label,))
            timer.daemon = True
            timer.start()
            return f"I set a timer for {label}, senpai."
    except OSError as exc:
        print(f"[riruru] {exc}")
        return "I couldn't finish that action, senpai. I printed the error in the terminal."
    return None
