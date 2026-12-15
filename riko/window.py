"""Small, local desktop host for Riruru's existing VRM viewer."""
import sys
import webbrowser
from threading import Thread
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit


def floating_url(url):
    parts = urlsplit(url)
    if parts.scheme != "http" or parts.hostname != "127.0.0.1" or parts.port != 8080 or parts.path not in {"", "/"}:
        raise ValueError("Expected Riruru's local viewer URL on port 8080.")
    query = dict(parse_qsl(parts.query, keep_blank_values=True))
    query["floating"] = "1"
    return urlunsplit((parts.scheme, parts.netloc, parts.path or "/", urlencode(query), ""))


def stop_when_closed(child, stop, input_pending, interrupt):
    """Wake a blocked voice input loop when the desktop host exits."""
    def watch():
        child.wait()
        stop.set()
        input_pending.set()
        interrupt.set()
    Thread(target=watch, name='riruru-desktop-lifetime', daemon=True).start()


class DesktopControls:
    def __init__(self, window, studio_url):
        self._window = window
        self._studio_url = studio_url
        self._compact = False

    def pin(self, value):
        if type(value) is not bool:
            raise ValueError("Pin must be true or false.")
        self._window.on_top = value
        return {"pinned": value}

    def size(self, compact):
        if type(compact) is not bool:
            raise ValueError("Compact must be true or false.")
        self._compact = compact
        self._window.resize(320 if compact else 430, 520 if compact else 720)
        return {"compact": compact}

    def minimize(self):
        self._window.minimize()
        return True

    def close(self):
        self._window.destroy()
        return True

    def studio(self):
        webbrowser.open(self._studio_url)
        return True


def main():
    try:
        import webview
    except ImportError as exc:
        raise SystemExit("Install the desktop extra with uv sync --extra desktop.") from exc
    if len(sys.argv) != 2:
        raise SystemExit("Supply Riruru's local preview URL.")
    try:
        url = floating_url(sys.argv[1])
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
    parts = urlsplit(url)
    studio_query = [(key, value) for key, value in parse_qsl(parts.query) if key != "floating"]
    studio_url = urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(studio_query), ""))
    api = DesktopControls(None, studio_url)
    window = webview.create_window(
        "Riruru", url, js_api=api, width=430, height=720,
        min_size=(300, 450), on_top=True, transparent=True, frameless=True,
        easy_drag=False, resizable=True, background_color="#18141c",
    )
    api._window = window
    webview.start(gui="edgechromium")


if __name__ == "__main__":
    main()
