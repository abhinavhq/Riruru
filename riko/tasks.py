"""Bounded multi-step plans using Riruru's registered command handlers."""
import json
import re

from riko import actions, browser, companion, desktop, files, info, memory, messaging, plugins, runtime, system_settings, web, youtube


def execute(command, cfg, summarize):
    for run in (
        lambda: browser.reply(command),
        lambda: messaging.reply(command),
        lambda: system_settings.reply(command),
        lambda: files.reply(command, summarize), lambda: companion.reply(command, cfg, summarize),
        lambda: memory.reply(command), lambda: actions.reply(command, summarize),
        lambda: youtube.reply(command), lambda: desktop.reply(command),
        lambda: info.reply(command, cfg), lambda: web.reply(command, summarize),
        lambda: plugins.reply(command, cfg),
    ):
        answer = run()
        if answer is not None:
            return answer
    return None


def reply(text, cfg, complete, summarize):
    match = re.fullmatch(r"(?:plan and (?:do|execute)|run these tasks|do these tasks)[: ]+(.+)", text.strip(), re.I | re.S)
    if not match:
        return None
    prompt = (
        "Convert this user's task into at most 8 explicit command strings for a Windows companion. "
        "Return JSON only, as {\"steps\":[\"command\"]}. Commands can open apps or websites, search the web, "
        "read/summarize local documents, manage files, remember facts, set reminders, or change the avatar. "
        "File grammar: move/copy/rename file PATH to PATH; create folder PATH; "
        "write file PATH containing TEXT; delete file PATH; undo. "
        "Use original explicit paths. No shell, scripts, downloads, or invented file contents. "
        "Return an empty steps list if the task can't be expressed with those commands."
    )
    try:
        raw = complete([{"role": "system", "content": prompt}, {"role": "user", "content": match[1]}])
        plan = json.loads(raw)
        steps = plan["steps"]
        if not isinstance(steps, list) or not 1 <= len(steps) <= 8 or any(not isinstance(s, str) or len(s) > 2000 for s in steps):
            raise ValueError("Invalid plan.")
    except (ValueError, KeyError, TypeError):
        return "I couldn't form a supported plan. Try a sequence of specific commands, senpai."
    outcomes = []
    for number, command in enumerate(steps, 1):
        if runtime.interrupt.is_set():
            return f"Stopped after {len(outcomes)} steps, senpai."
        runtime.message("status", f"Step {number}/{len(steps)} — {command}")
        answer = execute(command, cfg, summarize)
        if answer is None:
            return f"Stopped at step {number}. I don't have a command for {command}."
        outcomes.append(f"{number}. {answer}")
        if any(word in answer.casefold() for word in ["couldn't", "canceled", "cannot", "unavailable", "not found"]):
            break
    return "\n".join(outcomes)
