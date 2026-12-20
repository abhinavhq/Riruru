
"""Her body: a tiny web server for the avatar page (client/index.html).

The page asks /next four times a second. When a new voice clip is waiting,
it plays it, moves her mouth to it, and calls /done when the clip ends, so
push-to-talk only comes back after she has finished talking.

No page open? The clip plays on your speakers instead.
"""
import json
import base64
import shutil
import sys
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit
from urllib.request import Request, urlopen
from uuid import uuid4

import sounddevice as sd
import soundfile as sf

from pathlib import Path
from riko import emotions, runtime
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
_transcript = ""
_live_audio = []
_live_reset = 0
_audio_owner = None


def live_audio(pcm=None):
    global _live_reset
    with _audio_ready:
        if pcm is None:
            _live_audio.clear()
            _live_reset += 1
            return False
        if time.monotonic() - _page_last_seen > 2:
            return False
        _live_audio.append(base64.b64encode(pcm).decode())
        del _live_audio[:-64]
        return True


def transcript(text):
    global _transcript
    _transcript = text


def notify(title, text):
    global _notification
    print(f"\n[{title}] {text}", flush=True)
    runtime.message("status", title + " — " + text)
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
    from riko import cognitive
    lower=value.casefold()
    state='listening' if 'listen' in lower else 'speaking' if 'speaking' in lower else 'thinking' if 'thinking' in lower else 'resting' if 'paused' in lower else 'idle'
    cognitive.state(state)


class _Handler(SimpleHTTPRequestHandler):
    def _local_host(self):
        port = self.server.server_port
        return self.headers.get("Host") in {f"127.0.0.1:{port}", f"localhost:{port}"}

    def do_GET(self):
        global _page_last_seen
        if not self._local_host():
            return self._send(b"{}", "application/json", 403)
        if self.path == "/studio-session":
            token = getattr(self.server, "preview_token", None)
            if token and self.headers.get("X-Riruru-Desktop") == "1" and not self.headers.get("Origin"):
                return self._send(token.encode(), "text/plain")
            return self._send(b"", "text/plain", 404)
        if self.path == "/hud":
            with _display_lock:
                state = {"display": _display, "status": _status, "emotion": _emotion,
                         "notification": _notification, "voiceStop": _voice_stop,
                         "companion": runtime.snapshot()}
            return self._send(json.dumps(state).encode(), "application/json")
        if self.path in {"/api/state", "/api/memory", "/api/privacy", "/api/activity", "/api/learning", "/api/devices", "/api/hardware", "/api/remote", "/api/voices", "/api/edge-voices", "/api/kokoro-voices", "/api/voice-profiles",'/api/cognitive'}:
            try:
                if self.path == '/api/privacy':
                    from riko import privacy
                    data = privacy.status()
                elif self.path == '/api/activity':
                    from riko import activity
                    data = activity.snapshot()
                elif self.path == '/api/learning':
                    from riko import learning
                    data = learning.snapshot()
                elif self.path == '/api/cognitive':
                    from riko import cognitive
                    data={'current':cognitive.snapshot(),'settings':cognitive.options(runtime.snapshot()['settings'].get('cognitive')),
                          'memories':cognitive.memories(),'profiles':cognitive.profiles(),'development':cognitive.development('history',{})}
                elif self.path == "/api/kokoro-voices":
                    from riko.voice_kokoro import voices
                    data = voices()
                elif self.path == "/api/voice-profiles":
                    from riko.voice_profiles import read
                    data = read()
                elif self.path == "/api/edge-voices":
                    if runtime.snapshot()['offlineAI']:
                        raise ValueError('Offline AI mode blocks cloud voice discovery.')
                    from riko.voice_library import list_edge_voices
                    data = list_edge_voices()
                elif self.path == "/api/voices":
                    from riko.voice_library import list_windows_voices
                    data = list_windows_voices()
                elif self.path == "/api/state":
                    data = runtime.snapshot()
                elif self.path == "/api/memory":
                    from riko.memory import facts
                    data = facts()
                elif self.path == "/api/hardware":
                    from riko.companion import hardware
                    data = hardware()
                elif self.path == "/api/remote":
                    from riko.remote import details
                    data = details()
                else:
                    data = runtime.device_list()
                return self._send(json.dumps(data).encode(), "application/json")
            except Exception as exc:
                return self._send(json.dumps({"error": str(exc)}).encode(), "application/json", 400)
        if self.path == "/avatar.vrm":
            if _avatar is None:
                return self._send(b"{}", "application/json", 404)
            try:
                source = _avatar.open("rb")
            except FileNotFoundError:
                return self._send(b"{}", "application/json", 404)
            with source:
                self.send_response(200)
                self.send_header("Content-Type", "application/octet-stream")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(source.seek(0, 2)))
                source.seek(0)
                self.end_headers()
                try:
                    shutil.copyfileobj(source, self.wfile, length=1024 * 1024)
                except (BrokenPipeError, ConnectionResetError):
                    pass  # A closed avatar tab does not need to keep the server thread alive.
            return
        if self.path != "/next":
            return super().do_GET()  # the page and the voice clip, from client/
        payload = {"audio": None}
        with _audio_ready:
            if _audio_owner and self.headers.get("X-Riruru-Audio-Owner") != _audio_owner:
                return self._send(b'{"audio":null,"owner":false}', "application/json")
            _page_last_seen = time.monotonic()
            if _clip and _clip["state"] == "queued":
                _clip["state"] = "claimed"
                payload = {"audio": _clip["url"], "id": _clip["id"], "text": _clip.get("text", ""), 'visemes': _clip.get('visemes', [])}
                _audio_ready.notify_all()
            if runtime.snapshot()["mode"] == "live":
                payload.update(live=list(_live_audio), liveReset=_live_reset, streaming=True)
                _live_audio.clear()
        self._send(json.dumps(payload).encode(), "application/json")

    def do_POST(self):
        global _audio_owner
        if not self._local_host():
            return self._send(b"{}", "application/json", 403)
        if self.path.startswith("/api/"):
            origins = {f"http://127.0.0.1:{self.server.server_port}",
                       f"http://localhost:{self.server.server_port}"}
            if self.headers.get("Origin") not in origins or self.headers.get_content_type() != "application/json":
                return self._send(b'{"error":"Use the local companion controls."}', "application/json", 403)
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= (910000 if self.path == '/api/voice-reference' else 20000):
                    raise ValueError("Command payload is too large.")
                self.connection.settimeout(5)
                body = json.loads(self.rfile.read(size))
                if not isinstance(body, dict):
                    raise ValueError("Expected a command object.")
                if self.path in {"/api/voice-profile/save", "/api/voice-profile/select", "/api/voice-profile/delete"}:
                    from riko import voice_profiles
                    if self.path.endswith('/save'):
                        data = voice_profiles.save(body.get('name'), body.get('settings'))
                    elif self.path.endswith('/select'):
                        data = voice_profiles.select(body.get('id'))
                    else:
                        voice_profiles.delete(body.get('id'))
                        data = {'deleted': True}
                elif self.path == "/api/voice-reference":
                    from riko.voice_reference import store
                    data = store(body)
                elif self.path == "/api/voice-design":
                    if runtime.snapshot()['offlineAI']:
                        raise ValueError('Offline AI mode blocks cloud voice design.')
                    from riko.voice_design import design
                    data = design(body)
                elif self.path == "/api/voice-design/save":
                    if runtime.snapshot()['offlineAI']:
                        raise ValueError('Offline AI mode blocks cloud voice design.')
                    from riko.voice_design import publish
                    identifier = publish(body)
                    data = {"voice": identifier}
                elif self.path == "/api/voice-preview":
                    from riko.voice_library import preview
                    audio, kind = preview(body, runtime.snapshot())
                    return self._send(audio, kind)
                elif self.path == "/api/chat":
                    if runtime.snapshot()["mode"] == "studio":
                        raise ValueError("Start main.py --lite or --text --viewer to use chat.")
                    runtime.submit(body.get("text"))
                    data = {"queued": True}
                elif self.path == "/api/announce":
                    text = body.get("text")
                    if not isinstance(text, str) or len(text) > 4000:
                        raise ValueError("Invalid announcement.")
                    runtime.announce(text)
                    data = {"queued": True}
                elif self.path == "/api/settings":
                    data = runtime.settings(body)
                elif self.path == '/api/privacy/erase':
                    from riko import privacy
                    data = privacy.erase(body.get('category'))
                elif self.path == '/api/activity':
                    from riko import activity
                    data = activity.update(body)
                elif self.path.startswith('/api/learning/'):
                    from riko import learning
                    if self.path == '/api/learning/preference': data = learning.set_preference(body.get('category'), body.get('value'))
                    elif self.path == '/api/learning/feedback': data = learning.record_feedback(body.get('rating'), body.get('note', ''))
                    elif self.path == '/api/learning/rollback': data = learning.rollback(body.get('id'))
                    else: raise ValueError('Unknown learning action.')
                elif self.path == '/api/capture':
                    from riko import senses
                    data=senses.capture(body)
                elif self.path.startswith('/api/cognitive/'):
                    from riko import cognitive
                    cfg=runtime.snapshot()['settings']
                    if self.path=='/api/cognitive/memory/save':data={'id':cognitive.save_memory(body)}
                    elif self.path=='/api/cognitive/memory/delete':data={'deleted':cognitive.delete_memory(body.get('id'))}
                    elif self.path=='/api/cognitive/profile':data=cognitive.profile(body.get('action'),body.get('name'),cfg)
                    elif self.path=='/api/cognitive/development':data=cognitive.development(body.get('action'),cfg,body.get('trait'),body.get('direction',1))
                    else:raise ValueError('Unknown cognitive action.')
                elif self.path == '/api/behavior-memory/clear':
                    from riko import behavior
                    behavior.clear_memory()
                    data = {'cleared': True}
                elif self.path == '/api/behavior-presence':
                    from riko import behavior
                    from riko import senses
                    senses.require(body.get('capture'),{'presence'})
                    data = behavior.presence(body.get('image'))
                elif self.path == '/api/behavior-memory/correct':
                    from riko import behavior
                    behavior.correct_memory(body.get('index'), body.get('name'))
                    data = {'corrected': True}
                elif self.path == "/api/interrupt":
                    runtime.interrupt.set()
                    status('Listening')
                    data = {"interrupted": True}
                elif self.path == "/api/audio-claim":
                    owner = body.get("id")
                    if not isinstance(owner, str) or not 1 <= len(owner) <= 80:
                        raise ValueError("Invalid audio page identifier.")
                    with _audio_ready:
                        _audio_owner = owner
                    data = {"claimed": True}
                elif self.path == "/api/microphone":
                    if type(body.get("muted")) is not bool:
                        raise ValueError("Expected a muted checkbox value.")
                    (runtime.muted.set if body["muted"] else runtime.muted.clear)()
                    runtime.input_pending.set()
                    data = {"muted": runtime.muted.is_set()}
                elif self.path == "/api/media-audio":
                    if type(body.get("audible")) is not bool:
                        raise ValueError("Expected an audible checkbox value.")
                    (runtime.media_audio.set if body["audible"] else runtime.media_audio.clear)()
                    runtime.input_pending.set()
                    data = {"audible": runtime.media_audio.is_set()}
                elif self.path == "/api/memory/delete":
                    from riko.memory import forget
                    data = {"deleted": forget(body.get("fact"))}
                else:
                    return self._send(b"{}", "application/json", 404)
                return self._send(json.dumps(data).encode(), "application/json")
            except (ValueError, OSError, TypeError, RuntimeError) as exc:
                return self._send(json.dumps({"error": str(exc)}).encode(), "application/json", 400)
        if self.path == "/studio-session":
            token = getattr(self.server, "preview_token", None)
            if not token or self.headers.get("Origin") or self.headers.get("X-Riruru-Desktop") != token:
                return self._send(b"", "text/plain", 403)
            self._send(b"", "text/plain", 200)
            self.server.shutdown()
            return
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
                from riko import senses
                senses.require(body.get('capture'),{'camera','screen','image'})

                result = vision.analyze(body.get("image"), body["task"])
                senses.require(body.get('capture'),{'camera','screen','image'})
                runtime.message("vision", result)
                if body.get("speak") is True:
                    runtime.announce(result)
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


def _server(model):
    global _avatar
    _avatar = ROOT / model
    if not _avatar.exists():
        sys.exit(f"[setup] Avatar not found: {_avatar}. Check vrm_model in character_config.yaml.")
    return ThreadingHTTPServer((HOST, PORT), partial(_Handler, directory=str(ROOT / "client")))


def _handoff_preview():
    """Let the voice companion inherit its own standalone preview's localhost origin."""
    url = f"http://{HOST}:{PORT}/studio-session"
    try:
        with urlopen(Request(url, headers={"X-Riruru-Desktop": "1"}), timeout=1.5) as reply:
            token = reply.read(33).decode("ascii")
        if len(token) != 32 or any(c not in "0123456789abcdef" for c in token):
            return False
        with urlopen(Request(url, method="POST", headers={"X-Riruru-Desktop": token}), timeout=1.5) as reply:
            return reply.status == 200
    except (OSError, ValueError):
        return False


def serve_studio(open_browser=True):
    """Run just the editor in the foreground, without initializing voice or AI services."""
    import webbrowser
    from riko.config import available_avatar, load_config
    cfg = {**load_config(), **runtime.load()}
    model = available_avatar(cfg.get("vrm_model", "client/models/riruru-composite.vrm"))
    try:
        server = _server(model)
    except OSError:
        sys.exit(f"[studio] Port {PORT} is in use. If Riruru is running, open http://{HOST}:{PORT}/?lite=1")
    with server:
        server.preview_token = uuid4().hex
        status("Studio preview")
        runtime.configure({"runtime_mode": "studio"})
        url = f"http://{HOST}:{PORT}/?lite=1"
        print(f"[studio] {url}  (Ctrl+C to stop)", flush=True)
        if open_browser:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


def start(cfg):
    try:
        server = _server(cfg["vrm_model"])
    except OSError:
        if not _handoff_preview():
            sys.exit(f"[setup] Port {PORT} is busy. Close the other service or change PORT in riko/viewer.py.")
        for attempt in range(20):
            try:
                server = _server(cfg["vrm_model"])
                break
            except OSError:
                if attempt == 19:
                    sys.exit(f"[setup] Port {PORT} is still busy after closing the preview.")
                time.sleep(.05)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print(f"[viewer] avatar: {cfg['vrm_model']}")
    print(f"[viewer] avatar page: http://{HOST}:{PORT}  (open it, then click once)")


def _wait_for_state(clip, states, timeout, interrupt):
    with _audio_ready:
        deadline = time.monotonic() + timeout
        while clip["state"] not in states:
            if (interrupt is not None and interrupt.is_set()) or runtime.interrupt.is_set():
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
        clip = {"id": token, "url": f"audio/{wav_path.name}?v={token}", "state": "queued", "text": _transcript}
        try:
            cues = json.loads(Path(str(wav_path)+'.visemes.json').read_text(encoding='utf-8'))
            clip['visemes'] = cues if isinstance(cues, list) else []
        except (OSError, ValueError):
            pass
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
    if (interrupt is not None and interrupt.is_set()) or runtime.interrupt.is_set():
        return
    if time.monotonic() - _page_last_seen >= 5:
        print(f"[viewer] avatar page is not requesting audio. Open http://{HOST}:{PORT}/?lite=1 "
              "and click Greet Riruru; playing on speakers for now")
    else:
        print("[viewer] avatar audio playback did not complete; playing on speakers")
    data, sample_rate = sf.read(wav_path)
    sd.play(data, sample_rate)
    if interrupt is not None:
        stream = sd.get_stream()
        while stream.active and not interrupt.wait(0.05) and not runtime.interrupt.is_set():
            pass
        if interrupt.is_set() or runtime.interrupt.is_set():
            sd.stop()
    sd.wait()
