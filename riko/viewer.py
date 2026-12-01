
"""Her body: a tiny web server for the avatar page (client/index.html).

The page asks /next four times a second. When a new voice clip is waiting,
it plays it, moves her mouth to it, and calls /done when the clip ends, so
push-to-talk only comes back after she has finished talking.

No page open? The clip plays on your speakers instead.
"""
import json
import sys
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

import sounddevice as sd
import soundfile as sf

from riko import emotions
from riko.config import ROOT

HOST, PORT = "127.0.0.1", 8080  # 127.0.0.1, not localhost: behaves the same on Windows and Linux

_audio_ready = threading.Condition()
_clip = None                    # one pending or playing voice clip
_page_last_seen = float("-inf")  # when the page last asked /next (time.monotonic); never yet
_avatar = None                  # the .vrm file named in character_config.yaml
_display_lock = threading.Lock()
_display = {"revision": 0, "mode": "avatar", "source": "", "title": ""}
_status = "ready"
_emotion = emotions.avatar("neutral")
_notification = None
_voice_stop = None


def notify(title, text):
    global _notification
    print(f"\n[{title}] {text}", flush=True)
    with _display_lock:
        _notification = {"id": uuid4().hex, "title": title, "text": text}
    if title == "Reminder" and sys.platform == "win32":
        import winsound

        try:
            winsound.MessageBeep()
        except RuntimeError:
            pass


def display(mode, source="", title=""):
    """Publish a view selection for every connected local HUD."""
    global _display
    with _display_lock:
        _display = dict(revision=_display["revision"] + 1, mode=mode, source=source, title=title)


def status(value, emotion=None):
    global _status, _emotion
    with _display_lock:
        _status = value
        if emotion is not None:
            _emotion = emotions.avatar(emotion)


class _Handler(SimpleHTTPRequestHandler):
    def _local_host(self):
        port = self.server.server_port
        return self.headers.get("Host") in {f"127.0.0.1:{port}", f"localhost:{port}"}

    def do_GET(self):
        global _page_last_seen
        if not self._local_host():
            return self._send(b"{}", "application/json", 403)
        if self.path == "/hud":
            with _display_lock:
                state = {"display": _display, "status": _status, "emotion": _emotion,
                         "notification": _notification, "voiceStop": _voice_stop}
            return self._send(json.dumps(state).encode(), "application/json")
        if self.path == "/avatar.vrm":
            if _avatar is None:
                return self._send(b"{}", "application/json", 404)
            return self._send(_avatar.read_bytes(), "application/octet-stream")
        if self.path != "/next":
            return super().do_GET()  # the page and the voice clip, from client/
        payload = {"audio": None}
        with _audio_ready:
            _page_last_seen = time.monotonic()
            if _clip and _clip["state"] == "queued":
                _clip["state"] = "claimed"
                payload = {"audio": _clip["url"], "id": _clip["id"]}
                _audio_ready.notify_all()
        self._send(json.dumps(payload).encode(), "application/json")

    def do_POST(self):
        if not self._local_host():
            return self._send(b"{}", "application/json", 403)
        if self.path == "/vision":
            origins = {f"http://127.0.0.1:{self.server.server_port}",
                       f"http://localhost:{self.server.server_port}"}
            if self.headers.get("Origin") not in origins or self.headers.get_content_type() != "application/json":
                return self._send(b'{"error":"Use the local Riruru HUD."}', "application/json", 403)
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size < 920_000:
                    raise ValueError("Vision input is too large.")
                self.connection.settimeout(8)
                body = json.loads(self.rfile.read(size))
                if not isinstance(body, dict) or not isinstance(body.get("task"), str):
                    raise ValueError("Invalid vision input.")
                from riko import vision

                result = vision.analyze(body.get("image"), body["task"])
            except (ValueError, OSError) as exc:
                return self._send(json.dumps({"error": str(exc)}).encode(), "application/json", 400)
            return self._send(json.dumps({"answer": result}).encode(), "application/json")
        route = urlsplit(self.path)
        if route.path == "/done":
            params = parse_qs(route.query)
            clip_id = params.get("id", [None])[0]
            state = params.get("state", [None])[0]
            with _audio_ready:
                if (_clip is not None and _clip["id"] == clip_id
                        and state in {"playing", "finished", "failed"}
                        and _clip["state"] in {"claimed", "playing"}):
                    _clip["state"] = state
                    _audio_ready.notify_all()
            return self._send(b"{}", "application/json")
        return self._send(b"{}", "application/json", 404)

    def _send(self, body, content_type, status_code=200):
        self.send_response(status_code)
        self.send_header("Content-Type", content_type)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass  # keep the terminal readable


def start(cfg):
    global _avatar
    _avatar = ROOT / cfg["vrm_model"]
    if not _avatar.exists():
        sys.exit(f"[setup] Avatar not found: {_avatar}. Check vrm_model in character_config.yaml.")
    try:
        server = ThreadingHTTPServer((HOST, PORT), partial(_Handler, directory=str(ROOT / "client")))
    except OSError:
        sys.exit(f"[setup] Port {PORT} is busy (is Riruru already running?). Close it or change PORT in riko/viewer.py.")
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print(f"[viewer] avatar: {cfg['vrm_model']}")
    print(f"[viewer] avatar page: http://{HOST}:{PORT}  (open it, then click once)")


def _wait_for_state(clip, states, timeout, interrupt):
    with _audio_ready:
        deadline = time.monotonic() + timeout
        while clip["state"] not in states:
            if interrupt is not None and interrupt.is_set():
                break
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            _audio_ready.wait(min(remaining, 0.05))
        return clip["state"]


def play(wav_path, interrupt=None):
    """Play her voice on the avatar page, or the speakers if no page is open. Returns when she is done."""
    global _clip, _voice_stop
    duration = sf.info(wav_path).duration
    if time.monotonic() - _page_last_seen < 5:
        token = uuid4().hex
        clip = {"id": token, "url": f"audio/{wav_path.name}?v={token}", "state": "queued"}
        with _audio_ready:
            _clip = clip
        try:
            if _wait_for_state(clip, {"claimed", "playing", "finished", "failed"}, 1.25, interrupt) != "queued":
                state = _wait_for_state(clip, {"playing", "finished", "failed"}, 2.5, interrupt)
            else:
                state = "queued"
            if state == "playing":
                state = _wait_for_state(clip, {"finished", "failed"}, duration + 2, interrupt)
            if state == "finished":
                return
            if state in {"claimed", "playing"}:
                with _display_lock:
                    _voice_stop = clip["url"]
            if state == "playing":
                print("[viewer] playback interrupted or did not report completion")
                return
        finally:
            with _audio_ready:
                _clip = None
    if interrupt is not None and interrupt.is_set():
        return
    print("[viewer] avatar audio unavailable, playing on speakers")
    data, sample_rate = sf.read(wav_path)
    sd.play(data, sample_rate)
    if interrupt is not None:
        stream = sd.get_stream()
        while stream.active and not interrupt.wait(0.05):
            pass
        if interrupt.is_set():
            sd.stop()
    sd.wait()
