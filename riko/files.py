"""Explicit file operations with conflict-aware undo and recoverable deletion."""
import hashlib
import re
import shutil
import threading
from pathlib import Path
from uuid import uuid4

from riko.config import ROOT

_undo = []
_lock = threading.RLock()


def _path(value):
    path = Path(value.strip().strip('"')).expanduser()
    return path.resolve() if path.is_absolute() else (ROOT / path).resolve()


def _digest(path):
    if path.is_dir():
        return None
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _remember(label, reverse):
    _undo.append((label, reverse))


def undo():
    with _lock:
        if not _undo:
            return "There are no file or setting actions to undo, senpai."
        label, reverse = _undo[-1]
        try:
            reverse()
        except (OSError, ValueError) as exc:
            return f"I couldn't undo {label}: {exc}"
        _undo.pop()
        return f"Undid {label}, senpai."


def remember(label, reverse):
    with _lock:
        _remember(label, reverse)


def _move(source, target):
    if not source.exists() or target.exists():
        raise ValueError("The source must exist and the destination must be unused.")
    if source.is_dir() and target.is_relative_to(source):
        raise ValueError("A folder cannot be moved inside itself.")
    shutil.move(str(source), str(target))
    fingerprint = _digest(target)
    def restore():
        if source.exists() or not target.exists() or _digest(target) != fingerprint:
            raise ValueError("The files changed after the action. Resolve that change first.")
        shutil.move(str(target), str(source))
    return restore


def read(path):
    path = _path(path)
    if not path.is_file() or path.stat().st_size > 10_000_000:
        raise ValueError("Choose a document under 10 MB.")
    if path.suffix.lower() == ".pdf":
        from pypdf import PdfReader
        from pypdf.errors import PdfReadError
        try:
            return "\n".join(p.extract_text() or "" for p in PdfReader(path).pages)[:30000]
        except PdfReadError as exc:
            raise ValueError("The PDF could not be read or needs a password.") from exc
    if path.suffix.lower() == ".docx":
        from docx import Document
        from zipfile import BadZipFile
        from docx.opc.exceptions import PackageNotFoundError
        try:
            return "\n".join(p.text for p in Document(path).paragraphs)[:30000]
        except (BadZipFile, PackageNotFoundError) as exc:
            raise ValueError("The Word document could not be read.") from exc
    with path.open(encoding="utf-8-sig") as stream:
        return stream.read(30000)


def reply(text, summarize=None):
    command = re.sub(r"^(?:please |(?:can|could|would) you )", "", text.strip(), flags=re.I).rstrip("?!")
    if command.casefold() in {"undo", "undo last action", "undo file action"}:
        return undo()
    with _lock:
        try:
            match = re.fullmatch(r"(move|copy|rename) file (.+?) to (.+)", command, re.I)
            if match:
                action, src, dst = match.groups()
                source, target = _path(src), _path(dst)
                if action.lower() == "rename" and not Path(dst.strip('"')).is_absolute():
                    target = source.with_name(dst.strip('"'))
                if action.lower() != "copy":
                    reverse = _move(source, target)
                else:
                    if not source.is_file() or target.exists():
                        raise ValueError("Choose an existing file and an unused destination.")
                    shutil.copy2(source, target)
                    fingerprint = _digest(target)
                    def reverse():
                        if not target.is_file() or _digest(target) != fingerprint:
                            raise ValueError("The copied file has changed.")
                        target.unlink()
                _remember(action.lower() + " " + source.name, reverse)
                return f"Completed {action.lower()} to {target}, senpai. You can say undo."
            match = re.fullmatch(r"create folder (.+)", command, re.I)
            if match:
                folder = _path(match[1])
                folder.mkdir()
                _remember("create folder " + folder.name, folder.rmdir)
                return "Created the folder, senpai. You can say undo."
            match = re.fullmatch(r"(?:write|create) file (.+?) (?:containing|with text) (.*)", command, re.I | re.S)
            if match:
                path = _path(match[1])
                if path.exists() and (not path.is_file() or path.stat().st_size > 1_000_000):
                    raise ValueError("Overwriting supports undo for files up to 1 MB.")
                before = path.read_bytes() if path.exists() else None
                content = match[2].encode("utf-8")
                if len(content) > 1_000_000:
                    raise ValueError("Choose text up to 1 MB.")
                temp = path.with_name("." + path.name + "." + uuid4().hex + ".tmp")
                try:
                    temp.write_bytes(content)
                    temp.replace(path)
                finally:
                    temp.unlink(missing_ok=True)
                def reverse():
                    if path.read_bytes() != content:
                        raise ValueError("The file has changed since it was written.")
                    if before is None:
                        path.unlink()
                    else:
                        path.write_bytes(before)
                _remember("write " + path.name, reverse)
                return "Saved the file, senpai. You can say undo."
            match = re.fullmatch(r"delete file (.+)", command, re.I)
            if match:
                source = _path(match[1])
                if not source.is_file():
                    raise ValueError("Choose a file to move into Riruru's recovery folder.")
                recovery = ROOT / ".riruru" / "recovery"
                recovery.mkdir(parents=True, exist_ok=True)
                reverse = _move(source, recovery / (uuid4().hex + "-" + source.name))
                _remember("delete " + source.name, reverse)
                return "Moved the file to my recovery folder, senpai. Say undo to restore it."
            match = re.fullmatch(r"organize (?:my )?desktop", command, re.I)
            if match:
                desktop = Path.home() / "Desktop"
                moved, created = [], []
                try:
                    for file in desktop.iterdir():
                        if not file.is_file() or file.name.lower() == "desktop.ini":
                            continue
                        folder = desktop / (file.suffix.lower().lstrip(".") or "other")
                        if not folder.exists():
                            folder.mkdir()
                            created.append(folder)
                        target = folder / file.name
                        moved.append(_move(file, target))
                except (OSError, ValueError):
                    # Journal every completed move, even if a later one fails.
                    if moved:
                        _remember("partial desktop organization", lambda: _restore_moves(moved, created))
                    raise
                _remember("desktop organization", lambda: _restore_moves(moved, created))
                return f"Organized {len(moved)} desktop files by type, senpai. Say undo to restore them."
            match = re.fullmatch(r"(read|summarize) (?:local )?(?:document|file) (.+)", command, re.I)
            if match:
                content = read(match[2])
                if match[1].lower() == "summarize" and summarize:
                    return summarize(content[:16000])
                print(content)
                return content[:1800] or "The document has no readable text, senpai."
        except (OSError, ValueError, ImportError, UnicodeError) as exc:
            return f"I couldn't complete the file action: {exc}"
    return None


def _restore_moves(moved, created):
    while moved:
        moved[-1]()
        moved.pop()
    for folder in created:
        if folder.exists() and not any(folder.iterdir()):
            folder.rmdir()
