"""Discover user-authored command plugins once, with isolated import/handler failures."""
import importlib.util
import re
from pathlib import Path

from riko.config import ROOT

_skills = []
_errors = []


def configure(enabled=False, folder=None):
    """Never import executable plugins without an explicit launch opt-in."""
    if type(enabled) is not bool:
        raise ValueError('Plugin opt-in must be true or false.')
    if enabled:
        return discover(folder)
    _skills.clear()
    _errors.clear()
    return []


def discover(folder=None):
    _skills.clear()
    _errors.clear()
    for path in sorted(Path(folder or ROOT / "plugins").glob("*.py")):
        if path.name.startswith("_"):
            continue
        try:
            spec = importlib.util.spec_from_file_location("riruru_plugin_" + path.stem, path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            tool = module.TOOL
            if not isinstance(tool, dict) or not isinstance(tool.get("name"), str) or not callable(module.handle):
                raise ValueError("Plugin needs TOOL.name, TOOL.description, TOOL.commands and handle(text,cfg).")
            patterns = [re.compile(p, re.I) for p in tool["commands"]]
            if not patterns or not isinstance(tool.get("description"), str):
                raise ValueError("Plugin needs command patterns and a description.")
            _skills.append((tool, patterns, module.handle))
        except (Exception, SystemExit) as exc:
            _errors.append(path.name + ": " + type(exc).__name__)
            print("[plugins] Could not load " + _errors[-1])
    return catalog()


def catalog():
    return [{"name": t["name"], "description": t["description"]} for t, _, _ in _skills]


def reply(text, cfg):
    for tool, patterns, handle in _skills:
        if any(pattern.fullmatch(text.strip()) for pattern in patterns):
            try:
                answer = handle(text, cfg)
                if not isinstance(answer, str):
                    raise ValueError("Plugin must return a spoken string.")
                return answer
            except (Exception, SystemExit) as exc:
                print(f"[plugins] {tool['name']}: {type(exc).__name__}")
                return f"The {tool['name']} plugin couldn't complete that command, senpai."
    return None
