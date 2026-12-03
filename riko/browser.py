"""Explicit DOM controls in an isolated, user-visible browser window."""
import atexit
import re
from urllib.parse import urlsplit

from riko import web, youtube

_window = None


def close():
    global _window
    if _window:
        _window.close()
        _window = None


atexit.register(close)


def reply(text):
    global _window
    command = text.strip().rstrip(" .!?")
    opening = re.fullmatch(r"(?:control website|open controlled) (.+?)(?: in (brave|chrome|edge|vivaldi|chromium))?", command, re.I)
    if opening:
        name, browser = opening.groups()
        browser = browser or web._preferred_browser
        if browser == "default":
            browser = youtube._default_browser()
        if browser not in youtube._SUPPORTED or not (path := web._browser_path(browser)):
            return "Choose an installed Chromium browser, such as Brave or Edge."
        try:
            url = web._url(web._SITES.get(name.casefold(), name), open_only=True).geturl()
            host = urlsplit(url).hostname
            allowed = {host, host.removeprefix("www."), "www." + host.removeprefix("www.")}
            close()
            _window = youtube.YouTubeWindow(browser, path, url, allowed)
            return f"Opened a controlled {browser.title()} window for {host}, senpai."
        except (ValueError, OSError):
            return "I couldn't open that controlled website. Try its site name or address."
    clicking = re.fullmatch(r"click (?:the )?(?:link|button|text) (.+)", command, re.I)
    typing = re.fullmatch(r"type (.+?) into (?:the )?(.+?)(?: field| box)?", command, re.I)
    search = re.fullmatch(r"search this (?:site|website) for (.+)", command, re.I)
    if not (clicking or typing or search):
        return None
    if not _window or _window.process.poll() is not None:
        return "Say control website followed by the site name to open a controlled window first."
    try:
        if clicking:
            label = clicking[1]
            if re.search(r"\b(send|pay|buy|purchase|delete|confirm|checkout|submit)\b", label, re.I):
                from riko.messaging import _confirm
                if not _confirm("browser action", label, "Click " + label):
                    return "Click canceled."
            result = _window.evaluate("""label => {
                const matches=[...document.querySelectorAll('a,button,[role="button"]')].filter(e =>
                  e.getClientRects().length && (e.innerText||e.getAttribute('aria-label')||'').trim().toLowerCase()===label.toLowerCase());
                if(matches.length!==1)return matches.length;
                matches[0].click();return -1;
            }""", label)
        else:
            result = _window.evaluate("""({text,label,search}) => {
                const fields=[...document.querySelectorAll('input,textarea')].filter(e=>e.getClientRects().length&&!e.disabled&&e.type!=='password');
                const matches=fields.filter(e=> search ? (e.type==='search'||e.getAttribute('role')==='searchbox'||/search/i.test(e.placeholder||'')) :
                  [e.getAttribute('aria-label'),e.placeholder,e.name].some(v=>v&&v.toLowerCase()===label.toLowerCase()));
                if(matches.length!==1)return matches.length;
                const e=matches[0];e.focus();
                const setter=Object.getOwnPropertyDescriptor(e.tagName==='TEXTAREA'?HTMLTextAreaElement.prototype:HTMLInputElement.prototype,'value').set;
                setter.call(e,text);e.dispatchEvent(new Event('input',{bubbles:true}));e.dispatchEvent(new Event('change',{bubbles:true}));
                if(search){if(e.form)e.form.requestSubmit();else e.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',code:'Enter',bubbles:true}));}
                return -1;
            }""", {"text": search[1] if search else typing[1], "label": typing[2] if typing else "", "search": bool(search)})
        if result == -1:
            return "Completed the browser action, senpai."
        return "I couldn't identify one matching visible element. Use its exact label, senpai."
    except (OSError, RuntimeError):
        return "The controlled browser isn't ready. Finish any consent or sign-in screen and try again."
