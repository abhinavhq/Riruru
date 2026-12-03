"""Control a YouTube tab in a separate, local Chromium profile."""
import atexit
import json
import os
import re
import subprocess
import time
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlencode, urlsplit

import requests

from riko import web
from riko.config import ROOT

_SUPPORTED = {"brave", "edge", "chrome", "chromium", "vivaldi", "opera", "opera gx"}
_HOME = "https://www.youtube.com/"
_YOUTUBE_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com"}
session = None
in_context = False

_RESULTS = """() => [...document.querySelectorAll(
    'ytd-video-renderer a#video-title, ytd-rich-item-renderer a[href^="/watch?"], ytd-compact-video-renderer a[href^="/watch?"]'
)].map(a => ({href: a.href, title: (a.textContent.trim() || a.title || a.getAttribute('aria-label') || '').trim()}))
  .filter(x => x.title && new URL(x.href).searchParams.has('v'))
  .filter((x, i, all) => all.findIndex(y => y.href === x.href) === i).slice(0, 12)"""
_PLAYER = """async ({action, delta}) => {
  const player = document.querySelector('#movie_player');
  const video = player?.querySelector('video') || document.querySelector('video.html5-main-video');
  if (!video) return null;
  if (action === 'pause') {
    if (player?.pauseVideo) player.pauseVideo(); else video.pause();
  }
  if (action === 'resume') {
    if (player?.playVideo) player.playVideo();
    else {
      try { await video.play(); } catch { return false; }
    }
    for (let i = 0; i < 6 && video.paused; i++) {
      await new Promise(resolve => setTimeout(resolve, 200));
    }
    return !video.paused;
  }
  if (action === 'mute') {
    if (player?.mute) player.mute(); else video.muted = true;
  }
  if (action === 'unmute') {
    if (player?.unMute) player.unMute(); else video.muted = false;
  }
  if (action === 'volume') {
    if (player?.unMute) player.unMute(); else video.muted = false;
    if (player?.setVolume && player?.getVolume) {
      player.setVolume(Math.max(0, Math.min(100, player.getVolume() + delta * 100)));
      return Math.round(player.getVolume());
    }
    video.volume = Math.max(0, Math.min(1, video.volume + delta));
  }
  return Math.round(video.volume * 100);
}"""
_TYPE = """text => {
  const field = document.querySelector('input[name="search_query"], input#search');
  if (!field) return false;
  field.focus();
  Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(field, text);
  field.dispatchEvent(new InputEvent('input', {data: text, bubbles: true}));
  return field.value === text;
}"""


def _is_youtube(url):
    value = urlsplit(url)
    return value.scheme == "https" and value.hostname in _YOUTUBE_HOSTS


def _default_browser():
    """Use the Windows HTTP default when it is one of the supported browsers."""
    if os.name == "nt":
        import winreg

        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\Shell\Associations\UrlAssociations\https\UserChoice") as key:
                progid = winreg.QueryValueEx(key, "ProgId")[0].casefold()
            for prefix, browser in (("brave", "brave"), ("msedge", "edge"), ("chrome", "chrome"),
                                    ("vivaldi", "vivaldi"), ("opera", "opera"),
                                    ("firefox", "firefox")):
                if progid.startswith(prefix):
                    return browser
        except OSError:
            pass
    return "default"


class YouTubeWindow:
    def __init__(self, browser, path, url, allowed_hosts=None):
        self.browser = browser
        self.allowed_hosts = set(allowed_hosts or _YOUTUBE_HOSTS)
        self.target = None
        directory = ROOT / ".riruru-browser"
        directory.mkdir(exist_ok=True)
        self.profile = TemporaryDirectory(prefix=f"{browser}-", dir=directory, ignore_cleanup_errors=True)
        try:
            self.process = subprocess.Popen(
                [path, f"--user-data-dir={self.profile.name}", "--remote-debugging-port=0",
                 "--no-first-run", "--no-default-browser-check", url]
            )
        except OSError:
            self.profile.cleanup()
            raise

    def close(self):
        if self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                return
        self.profile.cleanup()

    def _connect(self):
        import websocket

        portfile = Path(self.profile.name) / "DevToolsActivePort"
        deadline = time.monotonic() + 6
        while not portfile.is_file() and self.process.poll() is None and time.monotonic() < deadline:
            time.sleep(.08)
        if not portfile.is_file():
            raise RuntimeError("The browser's control port did not start.")
        port = int(portfile.read_text().splitlines()[0])
        with requests.Session() as http:
            http.trust_env = False
            tabs = http.get(f"http://127.0.0.1:{port}/json/list", timeout=3).json()
        candidates = [tab for tab in tabs if tab.get("type") == "page"
                      and urlsplit(tab.get("url", "")).hostname in self.allowed_hosts]
        if not candidates:
            raise RuntimeError("Open a YouTube tab in the Riruru browser window first.")
        tab = next((tab for tab in candidates if tab["id"] == self.target), candidates[0])
        self.target = tab["id"]
        endpoint = tab["webSocketDebuggerUrl"]
        parsed = urlsplit(endpoint)
        if parsed.scheme != "ws" or parsed.hostname not in {"127.0.0.1", "localhost"} or parsed.port != port:
            raise RuntimeError("Unexpected browser control address.")
        return websocket.create_connection(endpoint, timeout=4, suppress_origin=True)

    def _call(self, method, params):
        import websocket

        try:
            with closing(self._connect()) as connection:
                connection.send(json.dumps({"id": 1, "method": method, "params": params}))
                while True:
                    response = json.loads(connection.recv())
                    if response.get("id") == 1:
                        break
        except websocket.WebSocketException as exc:
            raise RuntimeError("The YouTube tab's connection was lost.") from exc
        if "error" in response:
            raise RuntimeError(response["error"].get("message", "Browser command failed."))
        return response["result"]

    def navigate(self, url):
        if urlsplit(url).hostname not in self.allowed_hosts:
            raise ValueError("That website is outside this controlled window.")
        result = self._call("Page.navigate", {"url": url})
        if result.get("errorText"):
            raise RuntimeError(result["errorText"])

    def evaluate(self, script, value=None):
        url_guard = json.dumps(sorted(self.allowed_hosts)) + ".includes(location.hostname)"
        expression = f"(() => {url_guard} ? ({script})({json.dumps(value)}) : null)()"
        result = self._call("Runtime.evaluate", {"expression": expression, "returnByValue": True,
                                                "awaitPromise": True, "userGesture": True})
        if result.get("exceptionDetails"):
            raise RuntimeError("YouTube did not accept the action. Open a video or click Play once.")
        return result["result"].get("value")


def _close():
    global session, in_context
    if session:
        session.close()
        session = None
    in_context = False


atexit.register(_close)


def open_window(browser, url):
    """Open a controllable YouTube tab, or defer to ordinary browser launch."""
    global session, in_context
    if not _is_youtube(url):
        return None
    chosen = _default_browser() if browser == "default" else browser
    if chosen not in _SUPPORTED or not (path := web._browser_path(chosen)):
        return None
    if session and session.browser == chosen and session.process.poll() is None:
        try:
            session.navigate(url)
            in_context = True
            return f"Opened {chosen.title()}, senpai."
        except (RuntimeError, OSError, requests.RequestException):
            pass
    old = session
    session = YouTubeWindow(chosen, path, url)
    in_context = True
    if old:
        old.close()
    return f"Opened {chosen.title()}, senpai."


def _search(query):
    return _HOME + "results?" + urlencode({"search_query": query})


def _result_list():
    for _ in range(5):
        results = session.evaluate(_RESULTS) or []
        if results:
            return results
        time.sleep(.35)
    return []


def _choose(number):
    results = _result_list()
    if not 1 <= number <= len(results):
        return "I couldn't find that video on the page, senpai. Search YouTube or say 'list videos'."
    item = results[number - 1]
    if not _is_youtube(item["href"]):
        return "That result doesn't point to a YouTube video, senpai."
    clicked = session.evaluate(
        """href => {
          const link = [...document.querySelectorAll('a[href]')].find(a => a.href === href);
          if (!link) return false;
          link.click();
          return true;
        }""", item["href"]
    )
    if not clicked:
        session.navigate(item["href"])
    return f"Opening {item['title'][:95]}, senpai."


def reply(text):
    global in_context
    command = re.sub(r"^(?:(?:can|could|would) you |please |now )+", "", text.strip(), flags=re.I).rstrip(" .!?")
    lower = command.casefold()
    lower = re.sub(r"^(pause|play|resume|mute|unmute) the video$", r"\1 video", lower)
    search = re.fullmatch(r"(?:search(?: for)?|look up) (.+?) (?:on|in) (?:you\s*tube)", command, re.I)
    if not search:
        search = re.fullmatch(r"search (?:you\s*tube)(?: for)? (.+)", command, re.I)
    typing = re.fullmatch(r"type (.+?) in (?:the )?(?:youtube )?search(?: box)?", command, re.I)
    if not typing:
        typing = re.fullmatch(r"type in (?:the )?(?:youtube )?search(?: box)? (.+)", command, re.I)
    active = session is not None and session.process.poll() is None
    if not search and active and in_context:
        candidate = re.fullmatch(r"search(?: for)? (.+)", command, re.I)
        if candidate:
            platform = re.search(r"\s(?:in|on|with|using)\s+(?:the )?(.+)$", candidate[1], re.I)
            named_platforms = web._BROWSERS.keys() | web._BROWSER_ALIASES.keys() | web._ENGINES.keys()
            if not platform or platform[1].casefold() not in named_platforms:
                search = candidate
    play_search = re.fullmatch(r"play (.+?) (?:on|from) you\s*tube", command, re.I)
    if play_search:
        search = play_search
    click = re.fullmatch(r"(?:click(?: on)?|choose|open|play) (?:the )?(?:(\d+|first|second|third|fourth|fifth) video|video (\d+|one|two|three|four|five))", lower)
    actions = {
        "pause video": ("pause", 0), "pause youtube": ("pause", 0), "pause": ("pause", 0),
        "resume video": ("resume", 0), "play video": ("resume", 0), "resume": ("resume", 0),
        "play": ("resume", 0), "mute video": ("mute", 0), "unmute video": ("unmute", 0),
        "video volume up": ("volume", .10), "video volume down": ("volume", -.10),
        "increase video volume": ("volume", .10), "decrease video volume": ("volume", -.10),
    }
    scroll = {"scroll down": 1, "scroll up": -1, "scroll to bottom": 2, "scroll to top": -2}
    other = {"list videos", "show videos", "explore youtube", "youtube home", "go to youtube home",
             "youtube back", "go back", "go forward", "refresh page"}
    follow_up = re.fullmatch(r"(?:on|in|try) (?:you\s*tube)(?: instead)?", lower)
    query = search[1] if search else web.last_search_query if follow_up else None
    if follow_up and query is None:
        return "What should I search for on YouTube, senpai?"
    generic = {"go back", "go forward", "refresh page", "play", "pause", "resume"}
    if lower in generic and not (active and in_context):
        return None
    submit = active and in_context and lower in {"press enter", "submit youtube search"}
    if not (query or typing or submit or click or lower in actions or lower in other or (active and in_context and lower in scroll)):
        return None
    try:
        if query:
            query = web.spoken_query(query.strip())
            web.last_search_query = query
            url = _search(query)
            if active:
                session.navigate(url)
                in_context = True
            elif not open_window(web._preferred_browser, url):
                result = web._open_in(web._preferred_browser, url)
                if not result.startswith("Opened"):
                    return result
            if play_search and session and session.process.poll() is None:
                return _choose(1)
            return f"Showing YouTube results for {query}, senpai."
        if not active:
            if lower in {"go back", "go forward", "refresh page"}:
                return None
            if lower == "play video":
                return None
            return "Open YouTube in Brave or Edge first so I can control its tab, senpai."
        if typing:
            if session.evaluate(_TYPE, typing[1]):
                return "I typed it in YouTube's search box, senpai. Say 'press enter' to search."
            return "I couldn't find YouTube's search box, senpai."
        if submit:
            term = session.evaluate("() => document.querySelector('input[name=search_query], input#search')?.value")
            if not term or not term.strip():
                return "The YouTube search box is empty, senpai."
            session.navigate(_search(term.strip()))
            return "I submitted your YouTube search, senpai."
        if click:
            choice = click[1] or click[2]
            return _choose(int(choice) if choice.isdigit() else web._ORDINALS[choice])
        if lower in actions:
            action, delta = actions[lower]
            value = session.evaluate(_PLAYER, {"action": action, "delta": delta})
            if value is None:
                return "Open a YouTube video first, senpai."
            if action == "resume" and value is False:
                return "YouTube didn't start playback, senpai. Try clicking Play in the browser."
            if action == "volume":
                return f"YouTube volume is {value} percent, senpai."
            return {"pause": "Paused", "resume": "Playing", "mute": "Muted", "unmute": "Unmuted"}[action] + ", senpai."
        if lower in scroll:
            session.evaluate("direction => Math.abs(direction) === 2 ? scrollTo(0, direction < 0 ? 0 : document.body.scrollHeight) : scrollBy(0, direction * innerHeight * 0.8)", scroll[lower])
            return "Scrolled YouTube, senpai."
        if lower in {"list videos", "show videos"}:
            results = _result_list()
            for number, item in enumerate(results, 1):
                print(f"{number}. {item['title']}")
            return f"I listed {len(results)} videos, senpai." if results else "There are no video results on this page yet, senpai."
        if lower in {"youtube back", "go back", "go forward", "refresh page"}:
            scripts = {"go forward": "() => history.forward()", "refresh page": "() => location.reload()"}
            session.evaluate(scripts.get(lower, "() => history.back()"))
            return "Done, senpai."
        session.navigate(_HOME + ("feed/explore" if lower == "explore youtube" else ""))
        return "YouTube is open, senpai."
    except (OSError, RuntimeError, ValueError, requests.RequestException) as exc:
        print(f"[youtube] {exc}")
        return "I couldn't control that YouTube tab, senpai. Check the Riruru browser window."
