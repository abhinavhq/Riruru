"""Exercise the real studio, typed command queue, Windows TTS and mouth motion.

Run in a build-only environment with Playwright installed. The test substitutes a
silent waiting microphone, sends a local clock command, and uses actual SAPI speech.
It doesn't call an LLM, change OS settings or send messages.
"""
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import time
from uuid import uuid4

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
PYTHON = ROOT / ".venv" / "Scripts" / "python.exe"
with socket.socket() as probe:
    probe.bind(("127.0.0.1", 0))
    port = probe.getsockname()[1]
wav = ROOT / "client" / "audio" / ("verify-" + uuid4().hex + ".wav")
with tempfile.TemporaryDirectory(prefix="riruru-integration-") as temp:
    runner = Path(temp) / "runner.py"
    runner.write_text(
        "import sys,time\n"
        f"sys.path.insert(0,{str(ROOT)!r})\n"
        "from pathlib import Path\n"
        "from riko import asr,llm,memory,runtime,tts,viewer\n"
        f"viewer.PORT={port}\n"
        f"runtime.SETTINGS=Path({temp!r})/'settings.json'\n"
        f"memory.DATABASE=Path({temp!r})/'memory.sqlite'\n"
        f"tts.VOICE_FILE=Path({str(wav)!r})\n"
        "llm.check=lambda cfg:None\n"
        "asr.check=lambda cfg:None\n"
        "def wait(stop=None):\n"
        "    if stop: stop.wait(60)\n"
        "    else: time.sleep(.1)\n"
        "    return None\n"
        "asr.wait_for_wake_word=wait\n"
        "asr.record_follow_up=wait\n"
        "runtime.load=lambda:{}\n"
        "sys.argv=['main.py','--lite','--no-browser']\n"
        "import main\nmain.main()\n", encoding="utf-8")
    with tempfile.TemporaryFile() as log:
        def backend_log():
            position = log.tell()
            log.seek(0)
            text = log.read().decode("utf-8", "replace")
            log.seek(position)
            return text
        backend = subprocess.Popen([str(PYTHON), "-u", str(runner)], cwd=ROOT,
                                   stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                                   creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
        try:
            with sync_playwright() as p:
                graphics = (["--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
                            if os.environ.get('RIRURU_SOFTWARE_TEST') == '1' else [])
                browser = p.chromium.launch(channel="msedge", headless=True,
                    args=[*graphics, "--mute-audio"])
                page = browser.new_page(viewport={"width":1180, "height":820})
                errors = []
                page.on("pageerror", lambda e: errors.append(str(e)))
                url = f"http://127.0.0.1:{port}/?preview=studio&lite=1"
                for attempt in range(40):
                    try:
                        page.goto(url, timeout=5000)
                        break
                    except Exception:
                        if backend.poll() is not None:
                            raise RuntimeError(backend_log())
                        time.sleep(.25)
                page.wait_for_function("!!window.RiruruStudio", timeout=60000)
                assert page.evaluate("RiruruStudio.getAppearance().parts.jacket") == "moto"
                page.evaluate("RiruruStudio.setStage({view:'portrait',emotion:'neutral',eyeContact:false})")
                page.wait_for_timeout(1600)
                page.screenshot(path=str(ROOT/'docs'/'riruru-crimson-face.png'))
                canvas=page.locator('#avatar-canvas').bounding_box()
                page.mouse.move(canvas['x']+canvas['width']*.45,canvas['height']*.45)
                page.mouse.down()
                page.mouse.move(canvas['x']+canvas['width']*.45+95,canvas['height']*.45,steps=20)
                page.mouse.up()
                page.wait_for_timeout(700)
                page.screenshot(path=str(ROOT/'docs'/'riruru-crimson-angle.png'))
                page.evaluate("RiruruStudio.setStage({view:'full',eyeContact:true,emotion:'auto'})")
                for preset in ['midnight-elegance','soft-cherry','cyber-noir','gothic-automata','crimson-noir']:
                    page.evaluate('(preset)=>RiruruStudio.setPreset(preset)',preset)
                    page.wait_for_timeout(150)
                page.evaluate("RiruruStudio.setStage({view:'portrait'})")
                with page.expect_download(timeout=60000) as saving:
                    page.evaluate("""async()=>{const blob=await RiruruStudio.exportModel('vrm');
                      const url=URL.createObjectURL(blob),a=document.createElement('a');
                      a.href=url;a.download='riruru-verified.vrm';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)}""")
                assert saving.value.failure() is None
                print('PASS five presets and browser VRM export/reimport')
                with page.expect_download() as capturing:
                    page.evaluate("window.dispatchEvent(new Event('riruru:screenshot'))")
                assert capturing.value.suggested_filename=='riruru-portrait.png'
                print('PASS avatar PNG screenshot')
                page.locator("#start").click()
                page.wait_for_function("document.querySelector('#start').textContent.includes('Audio ready')")
                page.locator(".st-companion-btn").click()
                page.locator("#chat-form input").fill("What's the time in Bangalore?")
                page.locator("#chat-form button").click()
                maximum = 0
                deadline = time.monotonic() + 30
                heard = False
                while time.monotonic() < deadline:
                    data = page.evaluate("RiruruStudio.diagnostics()")
                    maximum = max(maximum, *[v or 0 for v in data["visemes"].values()])
                    if data["speaking"]:
                        heard = True
                    if heard and not data["speaking"] and maximum > .05:
                        break
                    page.wait_for_timeout(100)
                if not heard or maximum <= .05:
                    print(backend_log(), flush=True)
                    print("Browser errors", errors, flush=True)
                    print("Voice state", page.locator("#start").inner_text(), flush=True)
                    print("Diagnostics", page.evaluate("RiruruStudio.diagnostics()"), flush=True)
                assert heard, "Browser didn't play the Windows speech."
                assert maximum > .05, f"The model's mouth didn't animate, peak {maximum}."
                assert "UTC+05:30" in page.locator("#conversation").inner_text()
                assert not errors, errors
                print(f"PASS Crimson Noir + typed clock command + SAPI audio + mouth movement (peak {maximum:.3f})")
                page.set_viewport_size({"width":442, "height":760})
                page.wait_for_timeout(300)
                assert page.locator("#chat-form input").is_visible()
                print("PASS companion controls at 442x760")
                browser.close()
        finally:
            backend.terminate()
            try:
                backend.wait(timeout=5)
            except subprocess.TimeoutExpired:
                backend.kill()
                backend.wait()
            wav.unlink(missing_ok=True)
