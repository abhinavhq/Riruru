"""Bounded multi-step plans using Riruru's registered command handlers."""
import json
import re
from threading import RLock
from time import monotonic

from riko import actions, browser, companion, desktop, files, info, math_engine, memory, messaging, plugins, projects, runtime, system_settings, web, youtube

_pending = None
_lock = RLock()
_APPROVE = {'approve plan', 'confirm plan', 'run approved plan'}
_CANCEL = {'cancel plan', 'discard plan'}
_PLAN_SECONDS = 300


def execute(command, cfg, summarize):
    for run in (
        lambda: browser.reply(command),
        lambda: messaging.reply(command),
        lambda: math_engine.reply(command),
        lambda: projects.reply(command),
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
    global _pending
    command_text = text.strip().casefold().rstrip('.!?')
    if command_text in _CANCEL:
        with _lock:
            _pending = None
        return 'I discarded the pending plan, senpai.'
    if command_text in _APPROVE:
        with _lock:
            selected = _pending
            _pending = None
        if not selected or selected['session'] != runtime.snapshot()['session'] or monotonic() > selected['expires']:
            return 'There is no current plan to approve, senpai.'
        steps = selected['steps']
    else:
        steps = None
    match = re.fullmatch(r"(?:plan and (?:do|execute)|run these tasks|do these tasks)[: ]+(.+)", text.strip(), re.I | re.S)
    if not match and steps is None:
        return None
    if match:
        with _lock:
            _pending = None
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
            if not isinstance(steps, list) or not 1 <= len(steps) <= 8 or any(
                not isinstance(s, str) or not s.strip() or len(s) > 2000 for s in steps
            ):
                raise ValueError("Invalid plan.")
        except (ValueError, KeyError, TypeError):
            return "I couldn't form a supported plan. Try a sequence of specific commands, senpai."
        with _lock:
            _pending = {'steps': steps, 'session': runtime.snapshot()['session'],
                        'expires': monotonic() + _PLAN_SECONDS}
        preview = '\n'.join(f'{number}. {step}' for number, step in enumerate(steps, 1))
        runtime.message('status', 'Plan awaiting approval:\n' + preview)
        print('Plan awaiting approval:\n' + preview)
        return ('I prepared a plan. Review its steps in the companion or terminal, then say '
                'approve plan within five minutes, or cancel plan.')
    outcomes = []
    for number, command in enumerate(steps, 1):
        if runtime.interrupt.is_set():
            return f"Stopped after {len(outcomes)} steps, senpai."
        runtime.message("status", f"Step {number}/{len(steps)} — {command}")
        try:
            answer = execute(command, cfg, summarize)
        except Exception as exc:
            kind = type(exc).__name__
            runtime.message('status', f'Step {number} stopped: {kind}')
            return (f'Stopped at step {number}. Earlier steps with reported results: {len(outcomes)}. '
                    f'The command failed ({kind}). Review earlier results before retrying.')
        if answer is None:
            runtime.message('status', f'Step {number} stopped: unsupported command')
            return f"Stopped at step {number}. I don't have a command for {command}."
        outcomes.append(f"{number}. {answer}")
        runtime.message('status', f'Step {number} result: {answer}')
        if any(word in answer.casefold() for word in ["couldn't", "canceled", "cannot", "unavailable", "not found"]):
            break
    return "\n".join(outcomes)
