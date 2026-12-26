"""Local project checkpoints with explicitly authorized, read-only operations."""

import hashlib
import os
import re
from datetime import datetime, timezone
from pathlib import Path

import psutil

from riko import memory, runtime
from riko.config import ROOT

_READABLE = {".md", ".txt", ".py", ".js", ".ts", ".tsx", ".json", ".yaml", ".toml", ".html", ".css"}
_MAX_FILE_BYTES = 2_000_000


def _stamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _safe_name(value, limit):
    value = " ".join(value.split())
    if not value or len(value) > limit or not value.isprintable():
        raise ValueError(f"Use a printable name under {limit + 1} characters.")
    return value


def _inspect(path_text):
    relative = Path(path_text.strip().strip('"'))
    if relative.is_absolute() or not relative.parts or any(part.startswith(".") or part == ".." for part in relative.parts):
        raise ValueError("Choose a visible file inside this project.")
    path = (ROOT / relative).resolve()
    if not path.is_relative_to(ROOT.resolve()) or path.suffix.lower() not in _READABLE or not path.is_file():
        raise ValueError("Choose an existing project text file.")
    if path.stat().st_size > _MAX_FILE_BYTES:
        raise ValueError("Choose a project text file under 2 MB.")
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(65536):
            digest.update(chunk)
    return f"Inspected {relative.as_posix()}: {path.stat().st_size} bytes, SHA-256 {digest.hexdigest()}."


def _owner_alive(pid, started):
    if not pid:
        return False  # Legacy checkpoint without process identity.
    try:
        process = psutil.Process(pid)
        return started <= 0 or abs(process.create_time() - started) < 1
    except psutil.NoSuchProcess:
        return False
    except psutil.AccessDenied:
        return True  # Fail closed when liveness cannot be checked.


def _run(task_id, resume):
    session = runtime.snapshot()["session"]
    with memory._database() as db:
        row = db.execute("SELECT title,operation,status,owner_session,owner_pid,owner_started "
                         "FROM project_tasks WHERE id=?", (task_id,)).fetchone()
        if not row:
            return "That project task was not found."
        title, operation, status, owner, owner_pid, owner_started = row
        if not operation:
            return "Set a supported operation before running this project task."
        if status == "done":
            return "This project task is already complete. Its saved result is available with show project task."
        if status == "running" and owner == session:
            return "This project task is already running in this session."
        if status == "running" and _owner_alive(owner_pid, owner_started):
            return "This project task is still running in another process. Wait for its result."
        if resume and status not in {"running", "failed"}:
            return "This project task has no interrupted or failed checkpoint to resume."
        if not resume and status != "pending":
            return "This task has a saved checkpoint. Say resume project task with its number."
        pid = os.getpid()
        started = psutil.Process(pid).create_time()
        if resume:
            claimed = db.execute("UPDATE project_tasks SET status='running',owner_session=?,owner_pid=?,owner_started=?,updated=? "
                                 "WHERE id=? AND status=? AND owner_session=? AND owner_pid=? AND owner_started=?",
                                 (session, pid, started, _stamp(), task_id, status, owner, owner_pid, owner_started)).rowcount
        else:
            claimed = db.execute("UPDATE project_tasks SET status='running',owner_session=?,owner_pid=?,owner_started=?,updated=? "
                                 "WHERE id=? AND status='pending'", (session, pid, started, _stamp(), task_id)).rowcount
        if not claimed:
            return "Another session claimed this project task. Show its current checkpoint before retrying."
    try:
        match = re.fullmatch(r"inspect project file (.+)", operation, re.I)
        if not match:
            raise ValueError("Only inspect project file is supported for automatic project tasks.")
        result = _inspect(match[1])
        status = "done"
    except (OSError, ValueError) as exc:
        result = f"Operation failed: {type(exc).__name__}: {exc}"
        status = "failed"
    with memory._database() as db:
        db.execute("UPDATE project_tasks SET status=?,result=?,updated=? WHERE id=? AND owner_session=?",
                   (status, result[:2000], _stamp(), task_id, session))
    return f"Project task {task_id} ({title}): {result}"


def reply(text):
    """Handle explicit project commands; return None for unrelated conversation."""
    command = re.sub(r"^(?:please |(?:can|could|would) you )", "", text.strip(), flags=re.I).rstrip("?! .")
    lower = command.casefold()
    create = re.fullmatch(r"create project (.+)", command, re.I)
    add = re.fullmatch(r"add project task (.+?) to (.+)", command, re.I)
    attach = re.fullmatch(r"set project task (\d+) operation (.+)", command, re.I)
    run = re.fullmatch(r"(run|resume) project task (\d+)", command, re.I)
    show_task = re.fullmatch(r"show project task (\d+)", command, re.I)
    show = re.fullmatch(r"show project (.+)", command, re.I)
    report = re.fullmatch(r"project report (.+)", command, re.I)
    if not any((create, add, attach, run, show_task, show, report, lower == "list projects")):
        return None
    try:
        if run:
            return _run(int(run[2]), run[1].casefold() == "resume")
        with memory._database() as db:
            if create:
                name = _safe_name(create[1], 80)
                if db.execute("SELECT 1 FROM projects WHERE name=?", (name,)).fetchone():
                    return "That project already exists."
                cursor = db.execute("INSERT INTO projects(name,created) VALUES (?,?)", (name, _stamp()))
                return f"Created project {cursor.lastrowid}: {name}."
            if add:
                title, name = _safe_name(add[1], 200), _safe_name(add[2], 80)
                project = db.execute("SELECT id FROM projects WHERE name=?", (name,)).fetchone()
                if not project:
                    return "That project was not found. Create it first."
                cursor = db.execute("INSERT INTO project_tasks(project_id,title,updated) VALUES (?,?,?)",
                                    (project[0], title, _stamp()))
                return f"Added project task {cursor.lastrowid} to {name}: {title}."
            if attach:
                operation = _safe_name(attach[2], 250)
                if not re.fullmatch(r"inspect project file .+", operation, re.I):
                    return "Supported operation: inspect project file followed by a relative path."
                count = db.execute("UPDATE project_tasks SET operation=?,status='pending',result='',updated=? "
                                   "WHERE id=? AND status IN ('pending','failed')",
                                   (operation, _stamp(), int(attach[1]))).rowcount
                return "Project task operation saved. Say run project task with its number." if count else "That task is missing or already running or complete."
            if show_task:
                row = db.execute("SELECT p.name,t.title,t.operation,t.status,t.result,t.owner_session,t.owner_pid,t.owner_started,t.updated "
                                 "FROM project_tasks t JOIN projects p ON p.id=t.project_id WHERE t.id=?",
                                 (int(show_task[1]),)).fetchone()
                if not row:
                    return "That project task was not found."
                name, title, operation, status, result, owner, pid, started, updated = row
                if status == "running" and owner != runtime.snapshot()["session"] and not _owner_alive(pid, started):
                    status = "interrupted (resume available)"
                return f"Task {show_task[1]} in {name}: {title}. Status: {status}. Operation: {operation or 'none'}. Result: {result or 'none'}. Updated: {updated}."
            if report:
                name = _safe_name(report[1], 80)
                project = db.execute("SELECT id,name,created FROM projects WHERE name=?", (name,)).fetchone()
                if not project:
                    return "That project was not found."
                rows = db.execute("SELECT id,title,status,result FROM project_tasks WHERE project_id=? ORDER BY id",
                                  (project[0],)).fetchall()
                lines = [f"Project report: {project[1]} (#{project[0]}, created {project[2]}).",
                         f"Tasks: {len(rows)}. Results are local checkpoints."]
                lines.extend(f"{id}. {title} — {status}. {result or 'No result yet.'}" for id, title, status, result in rows[:20])
                if len(rows) > 20:
                    lines.append(f"{len(rows) - 20} more tasks omitted; use show project task with its number.")
                return "\n".join(lines)[:4000]
            if show:
                name = _safe_name(show[1], 80)
                project = db.execute("SELECT id,name FROM projects WHERE name=?", (name,)).fetchone()
                if not project:
                    return "That project was not found."
                rows = db.execute("SELECT id,title,status FROM project_tasks WHERE project_id=? ORDER BY id", (project[0],)).fetchall()
                details = "; ".join(f"{id}: {title} ({status})" for id, title, status in rows[:20])
                return f"Project {project[0]}: {project[1]}. {len(rows)} tasks. {details or 'No tasks yet.'}"
            rows = db.execute("SELECT id,name FROM projects ORDER BY id").fetchall()
            return "Projects: " + ("; ".join(f"{id}: {name}" for id, name in rows[:30]) or "none")
    except (OSError, ValueError) as exc:
        return f"Project command could not finish: {exc}"
