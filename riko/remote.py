"""Explicitly enabled HTTPS phone dashboard with per-launch bearer pairing."""
import ipaddress
import json
import secrets
import socket
import ssl
import threading
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from http.cookies import SimpleCookie, CookieError
from urllib.parse import parse_qs, urlsplit

from riko import runtime
from riko.config import ROOT

_server = None
_lock = threading.Lock()
_url = ""


def _certificate(address):
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import NameOID
    folder = ROOT / ".riruru"
    folder.mkdir(exist_ok=True)
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Riruru local dashboard")])
    now = datetime.now(timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
            .serial_number(x509.random_serial_number()).not_valid_before(now - timedelta(minutes=5))
            .not_valid_after(now + timedelta(days=7))
            .add_extension(x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address(address))]), False)
            .sign(key, hashes.SHA256()))
    cert_path, key_path = folder / "remote.crt", folder / "remote.key"
    cert_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    key_path.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                          serialization.NoEncryption()))
    return cert_path, key_path


_HTML = r"""<!doctype html><html><meta name="viewport" content="width=device-width">
<title>Riruru remote</title><style>body{background:#201b24;color:#f5e6ee;font:16px system-ui;
max-width:620px;margin:32px auto;padding:16px}input,button{font:inherit;padding:12px;margin:4px;
max-width:90%;border-radius:8px}#log{white-space:pre-wrap;line-height:1.6}</style>
<h1>Riruru</h1><p>Connected to your computer.</p><form><input name="text" required maxlength="4000"
placeholder="Ask Riruru" aria-label="Command"><button>Send</button></form><button id="stop">Stop speech</button>
<p id="status" role="status"></p><div id="log"></div><script>
const token=new URL(location).searchParams.get('token');history.replaceState(null,'','/');
async function call(path,body){const r=await fetch(path,{method:body?'POST':'GET',headers:{
'Authorization':'Bearer '+token,'Content-Type':'application/json'},body:body?JSON.stringify(body):undefined});
const d=await r.json();if(!r.ok)throw Error(d.error||'Request failed');return d;}
document.querySelector('form').onsubmit=async e=>{e.preventDefault();try{await call('/chat',
{text:e.target.text.value});e.target.reset();}catch(x){document.querySelector('#status').textContent=x.message;}};
document.querySelector('#stop').onclick=()=>call('/stop',{});async function poll(){try{const d=await call('/state');
document.querySelector('#log').textContent=d.messages.slice(-20).map(m=>m.role+': '+m.text).join('\n\n');
document.querySelector('#status').textContent='Connected';}catch(e){document.querySelector('#status').textContent=e.message;}
setTimeout(poll,1200);}poll();</script></html>"""


def start(host=None, port=8443):
    global _server, _url
    with _lock:
        if _server:
            return _url
        address = host or socket.gethostbyname(socket.gethostname())
        if ipaddress.ip_address(address).is_loopback and not host:
            raise ValueError("A LAN address is unavailable. Connect your PC and phone to the same network.")
        token = secrets.token_urlsafe(32)
        class Handler(BaseHTTPRequestHandler):
            def send(self, body, code=200, content="application/json", pair=False):
                self.send_response(code)
                self.send_header("Content-Type", content)
                self.send_header("Cache-Control", "no-store")
                self.send_header("Referrer-Policy", "no-referrer")
                if pair:
                    self.send_header("Set-Cookie", "riruru_pair=" + token + "; Path=/; HttpOnly; Secure; SameSite=Strict")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def authorized(self):
                try:
                    cookie = SimpleCookie(self.headers.get("Cookie", ""))
                    paired = cookie.get("riruru_pair")
                    valid_cookie = paired and secrets.compare_digest(paired.value, token)
                except CookieError:
                    valid_cookie = False
                return bool(valid_cookie or secrets.compare_digest(self.headers.get("Authorization", ""), "Bearer " + token))

            def do_GET(self):
                parts = urlsplit(self.path)
                supplied = parse_qs(parts.query).get("token", [""])[0]
                if parts.path == "/" and secrets.compare_digest(supplied, token):
                    return self.send(_HTML.encode(), content="text/html; charset=utf-8", pair=True)
                if not self.authorized():
                    return self.send(b'{"error":"Pair with the private link from your PC."}', 403)
                if parts.path == "/":
                    return self.send(_HTML.encode(), content="text/html; charset=utf-8")
                if parts.path == "/state":
                    snapshot = runtime.snapshot()
                    return self.send(json.dumps({"messages": snapshot["messages"], "name": snapshot["name"]}).encode())
                return self.send(b"{}", 404)

            def do_POST(self):
                if not self.authorized():
                    return self.send(b'{"error":"Pairing required."}', 403)
                try:
                    size = int(self.headers.get("Content-Length", "0"))
                    if not 0 < size < 20000:
                        raise ValueError("Invalid payload size.")
                    self.connection.settimeout(5)
                    data = json.loads(self.rfile.read(size))
                    if self.path == "/chat":
                        runtime.submit(data.get("text"))
                    elif self.path == "/stop":
                        runtime.interrupt.set()
                    else:
                        return self.send(b"{}", 404)
                    self.send(b'{"accepted":true}')
                except (ValueError, TypeError, AttributeError) as exc:
                    self.send(json.dumps({"error": str(exc)}).encode(), 400)

            def log_message(self, *args):
                pass
        server = ThreadingHTTPServer((address, port), Handler)
        try:
            cert, key = _certificate(address)
            ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            ctx.minimum_version = ssl.TLSVersion.TLSv1_2
            ctx.load_cert_chain(cert, key)
            server.socket = ctx.wrap_socket(server.socket, server_side=True)
        except Exception:
            server.server_close()
            raise
        _server = server
        _url = f"https://{address}:{server.server_port}/?token={token}"
        import qrcode
        # SVG is generated by the QR library so Pillow is optional.
        from qrcode.image.svg import SvgPathImage
        qrcode.make(_url, image_factory=SvgPathImage).save(ROOT / ".riruru" / "remote-pair.svg")
        threading.Thread(target=server.serve_forever, daemon=True).start()
        return _url


def stop():
    global _server
    with _lock:
        if _server:
            _server.shutdown()
            _server.server_close()
            _server = None


def details():
    with _lock:
        if not _server:
            return {"enabled": False}
        return {"enabled": True, "url": _url,
                "qr": (ROOT / ".riruru" / "remote-pair.svg").read_text(encoding="utf-8")}
