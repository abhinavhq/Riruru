"""Messaging through explicitly configured recipients and human-confirmed sends."""
import atexit
import ctypes
import json
import os
import re
import time
from urllib.parse import urlencode

import requests

from riko import web, youtube

_window = None


def _confirm(service, name, text):
    if os.name != "nt":
        return False
    return ctypes.windll.user32.MessageBoxW(
        None, f"Send this {service} message to {name}?\n\n{text}",
        "Confirm message", 0x10124
    ) == 6


def _close():
    global _window
    if _window:
        _window.close()
        _window = None


atexit.register(_close)


def reply(text):
    global _window
    command = text.strip().rstrip(".!?")
    if command.casefold() == "open whatsapp messaging":
        browser = web._preferred_browser if web._preferred_browser != "default" else youtube._default_browser()
        if browser not in youtube._SUPPORTED or not (path := web._browser_path(browser)):
            return "Choose an installed Brave, Edge or Chrome browser first, senpai."
        _close()
        _window = youtube.YouTubeWindow(browser, path, "https://web.whatsapp.com/", {"web.whatsapp.com"})
        return "Opened WhatsApp Web. Sign in there, then ask me to send your message."
    match = re.fullmatch(r"send (?:a )?(whatsapp|telegram) message to (.+?)(?:[:,]\s*| saying )(.+)", command, re.I)
    if not match:
        return None
    service, name, body = match.groups()
    try:
        contacts = json.loads(os.getenv("RIRURU_" + service.upper() + "_CONTACTS") or "{}")
        recipient = next((value for key, value in contacts.items() if key.casefold() == name.casefold()), None)
        if recipient is None:
            return f"Add {name} to RIRURU_{service.upper()}_CONTACTS in your local .env first."
        if service.lower() == "telegram":
            token = os.getenv("TELEGRAM_BOT_TOKEN")
            if not token:
                return "Set TELEGRAM_BOT_TOKEN locally, and have the recipient start your bot first."
            if not _confirm(service, name, body):
                return "Message canceled, senpai."
            response = requests.post(f"https://api.telegram.org/bot{token}/sendMessage",
                                     json={"chat_id": recipient, "text": body[:4096]}, timeout=10)
            if not response.ok or not response.json().get("ok"):
                return "Telegram didn't accept the message. Check the bot and contact configuration."
            return "Telegram confirmed the message was sent, senpai."
        number = str(recipient).removeprefix("+")
        if not re.fullmatch(r"[1-9]\d{6,14}", number):
            return "Use an international phone number for that contact."
        if not _window or _window.process.poll() is not None:
            return "Say open WhatsApp messaging, sign in to the controlled browser, and try again."
        _window.navigate("https://web.whatsapp.com/send?" + urlencode({"phone": number, "text": body}))
        for _ in range(30):
            if _window.evaluate("() => Boolean(document.querySelector('[aria-label=\"Send\"], [data-testid=\"send\"]'))"):
                break
            time.sleep(.25)
        else:
            return "The send button isn't ready. Finish signing in or check the recipient in the messaging browser."
        if not _confirm(service, name, body):
            return "Message canceled. The draft remains in the browser."
        sent = _window.evaluate("""() => {
            const button=document.querySelector('[aria-label="Send"], [data-testid="send"]');
            if(!button) return false;button.click();return true;
        }""")
        return "Pressed Send in WhatsApp. Check its delivery indicator." if sent else "WhatsApp didn't show a send button."
    except (ValueError, TypeError, AttributeError, OSError, RuntimeError, requests.RequestException):
        return "Messaging couldn't complete that request. Check the local configuration and signed-in browser."
