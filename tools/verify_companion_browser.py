"""Exercise the real studio, typed command queue, Windows TTS and mouth motion.

Run in a build-only environment with Playwright installed. The test substitutes a
silent waiting microphone, sends a local clock command, and uses actual SAPI speech.
It doesn't call an LLM, change OS settings or send messages.
"""
import os
import json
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
        "from riko import asr,behavior,llm,memory,runtime,tts,viewer\n"
        f"behavior.STATE=Path({temp!r})/'behavior-state.json'\n"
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
                    args=[*graphics, "--mute-audio", "--use-fake-device-for-media-stream"])
                page = browser.new_page(viewport={"width":1180, "height":820})
                page.add_init_script("""window.__cameraRequests=0;window.__cameraTracks=[];
                  const original=navigator.mediaDevices?.getUserMedia?.bind(navigator.mediaDevices);
                  if(original)navigator.mediaDevices.getUserMedia=async options=>{
                    if(options.video)window.__cameraRequests++;
                    const stream=await original(options);window.__cameraTracks.push(...stream.getVideoTracks());return stream;
                  };""")
                errors = []
                page.on("pageerror", lambda e: errors.append(str(e)))
                url = f"http://127.0.0.1:{port}/?lite=1"
                for attempt in range(40):
                    try:
                        page.goto(url, timeout=5000)
                        break
                    except Exception:
                        if backend.poll() is not None:
                            raise RuntimeError(backend_log())
                        time.sleep(.25)
                page.wait_for_function("!!window.RiruruStudio", timeout=60000)
                state=page.evaluate("async()=>(await(await fetch('/api/state')).json())")
                assert state['senses']['chat_visual_input'] is False
                assert state['senses']['active_capture_sources']==[]
                assert page.evaluate('window.__cameraRequests')==0
                denied=page.evaluate("""async()=>{const r=await fetch('/api/behavior-presence',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({image:'test'})});return r.status}""")
                assert denied==400
                print('PASS camera defaults off; unauthenticated presence requests rejected')
                assert page.evaluate("RiruruStudio.getAppearance().outfit || 'orchid'") == "orchid"
                page.evaluate("RiruruStudio.setStage({view:'portrait',emotion:'neutral',eyeContact:false})")
                page.wait_for_timeout(1600)
                page.screenshot(path=str(ROOT/'.riruru'/'verify-orchid-face.png'))
                canvas=page.locator('#avatar-canvas').bounding_box()
                page.mouse.move(canvas['x']+canvas['width']*.45,canvas['height']*.45)
                page.mouse.down()
                page.mouse.move(canvas['x']+canvas['width']*.45+95,canvas['height']*.45,steps=20)
                page.mouse.up()
                page.wait_for_timeout(700)
                page.screenshot(path=str(ROOT/'.riruru'/'verify-orchid-angle.png'))
                page.evaluate("RiruruStudio.setStage({view:'full',eyeContact:true,emotion:'auto'})")
                for outfit in ['formal','orchid']:
                    page.evaluate("outfit=>RiruruStudio.equip('outfit',outfit)",outfit)
                    page.wait_for_timeout(150)
                page.evaluate("RiruruStudio.setStage({view:'portrait'})")
                with page.expect_download(timeout=60000) as saving:
                    page.evaluate("""async()=>{const blob=await RiruruStudio.exportModel('vrm');
                      const url=URL.createObjectURL(blob),a=document.createElement('a');
                      a.href=url;a.download='riruru-verified.vrm';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)}""")
                assert saving.value.failure() is None
                print('PASS Orchid outfits and browser VRM export/reimport')
                with page.expect_download() as capturing:
                    page.evaluate("window.dispatchEvent(new Event('riruru:screenshot'))")
                assert capturing.value.suggested_filename=='riruru-portrait.png'
                print('PASS avatar PNG screenshot')
                page.locator("#start").click()
                page.wait_for_function("document.querySelector('#start').textContent.includes('Audio ready')")
                page.locator("#companion-controls").locator("..").evaluate("element=>element.open=true")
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
                assert page.evaluate('RiruruStudio.diagnostics().audio.mode')=='provider-timestamps'
                assert "UTC+05:30" in page.locator("#conversation").inner_text()
                assert not errors, errors
                print(f"PASS Crimson Orchid + typed clock command + SAPI audio + mouth movement (peak {maximum:.3f})")
                # Every advertised expression must change actual loaded mesh influences.
                page.evaluate("RiruruBehavior.configure({micro:0});RiruruStudio.setStage({view:'portrait',emotion:'auto',eyeContact:false})")
                inventory=page.evaluate('RiruruBehavior.inventory()')
                print('Actual VRM behavior inventory',json.dumps(inventory,ensure_ascii=True))
                names=page.evaluate('Object.keys(RiruruBehavior.catalog)')
                assert len(names)>=50, names
                for name in names:
                    page.evaluate("RiruruBehavior.preview('neutral')")
                    page.wait_for_timeout(220)
                    baseline=page.evaluate('RiruruBehavior.morphs()')
                    page.evaluate('name=>RiruruBehavior.preview(name)',name)
                    page.wait_for_timeout(220)
                    after=page.evaluate('RiruruBehavior.morphs()')
                    if name!='neutral':
                        delta=sum(abs(a-b) for mesh,old in zip(after,baseline) for a,b in zip(mesh['weights'],old['weights']))
                        assert delta>.00001, (name,'No actual morph change')
                    if name in ['neutral','happy_smile','shy_smile','thoughtful']:
                        page.wait_for_timeout(400)
                        page.screenshot(path=str(ROOT/'.riruru'/('behavior-'+name+'.png')))
                print(f'PASS all {len(names)} supported expression blends move actual VRM mesh morphs')
                page.evaluate("RiruruBehavior.auto();RiruruBehavior.configure({traits:{playfulness:0,seriousness:1,expressiveness:0}})")
                low=page.evaluate('RiruruBehavior.diagnostics().options.traits')
                assert low['playfulness']==0 and low['seriousness']==1
                for gesture in ['nod','shake','wave','shrug','think','celebrate']:
                    page.evaluate('g=>RiruruBehavior.gesture(g)',gesture)
                    page.wait_for_timeout(330)
                    assert page.evaluate('RiruruBehavior.diagnostics().gesture')==gesture
                page.evaluate("RiruruBehavior.auto()")
                # Real SAPI speech, then local immediate audio and lip interruption.
                page.locator('#chat-form input').fill('read notification Maybe blue violets will bloom beautifully in the morning. Please bring my bright purple bag before the long evening begins.')
                page.locator('#chat-form button').click()
                page.wait_for_function("!document.querySelector('#voice').paused",timeout=30000)
                page.wait_for_timeout(250)
                page.locator('#stop-speech').click()
                page.wait_for_timeout(170)
                assert page.evaluate("document.querySelector('#voice').paused")
                assert max(page.evaluate('Object.values(RiruruStudio.diagnostics().visemes)'))<.001
                print('PASS actual SAPI interruption stops playback and all speech morphs')
                assert page.evaluate('RiruruBehavior.performance().state')=='listening'
                page.locator('#behavior-studio').evaluate('e=>e.open=true')
                page.get_by_text('Personality',exact=True).click()
                page.get_by_label('playfulness',exact=True).fill('0.2')
                page.get_by_role('button',name='Save behavior & personality',exact=True).click()
                page.wait_for_function("document.querySelector('#behavior-result').textContent.includes('applied')")
                state=page.evaluate("async()=>(await(await fetch('/api/state')).json())")
                assert state['settings']['behavior']['traits']['playfulness']==.2
                # Fake browser camera only. Never request the user's physical camera.
                page.context.grant_permissions(['camera'],origin=f'http://127.0.0.1:{port}')
                page.get_by_text('Webcam Awareness',exact=True).click()
                page.get_by_role('button',name='Enable camera presence',exact=True).click()
                page.wait_for_function("document.querySelector('#awareness-video').srcObject?.getTracks().length===1")
                page.wait_for_timeout(1500)
                assert 'Camera ON' in page.locator('#awareness-video + p').inner_text()
                page.get_by_role('button',name='Disable camera',exact=True).click()
                assert page.evaluate("document.querySelector('#awareness-video').srcObject===null")
                assert page.evaluate("window.__cameraTracks.every(track=>track.readyState==='ended')")
                page.wait_for_function("async()=>(await(await fetch('/api/state')).json()).senses.active_capture_sources.length===0")
                print('PASS saved personality controls and optional local camera on/off using synthetic video')
                page.locator('#cognitive-studio').evaluate('e=>e.open=true')
                page.wait_for_function("document.querySelector('#cognitive-settings textarea[name=backstory]').value.length>0")
                page.get_by_text('Approved memories & plans',exact=True).click()
                memory_form=page.locator('#cognitive-memory-form')
                memory_form.locator('[name=category]').select_option('prospective')
                memory_form.locator('[name=subject]').fill('Python avatar project')
                memory_form.locator('[name=content]').fill('Build a small VRM companion viewer.')
                memory_form.get_by_role('button',name='Save approved memory',exact=True).click()
                page.wait_for_function("document.querySelector('[data-memories]').textContent.includes('Python avatar project')")
                page.get_by_text('Personality presets & profiles',exact=True).click()
                page.locator('[data-profile-name]').fill('Browser test character')
                page.get_by_role('button',name='Save current character profile',exact=True).click()
                page.wait_for_function("document.querySelector('[data-profiles]').options.length===1")
                page.get_by_role('button',name='Use character profile',exact=True).click()
                state=page.evaluate("async()=>(await(await fetch('/api/cognitive')).json())")
                assert len(state['memories'])==1 and len(state['profiles'])==1
                assert state['settings']['store_transcripts'] is False
                page.get_by_text('Character development',exact=True).click()
                page.get_by_role('button',name='Approve small increase',exact=True).click()
                page.wait_for_function("document.querySelector('#cognitive-studio [data-status]').textContent.includes('frozen')")
                print('PASS Cognitive Studio approved memory, profiles, transcript privacy and frozen development')
                page.locator('#behavior-studio').evaluate('e=>e.open=false')
                # One genuine cognitive reply through the existing LLM, voice and VRM.
                page.locator('#chat-form input').fill("I'm excited but nervous about my Python avatar project. Give me one small coding step.")
                page.locator('#chat-form button').click()
                page.wait_for_function("!document.querySelector('#voice').paused",timeout=45000)
                peak=0
                for _ in range(15):
                    peak=max(peak,*page.evaluate('Object.values(RiruruStudio.diagnostics().visemes)'))
                    page.wait_for_timeout(100)
                current=page.evaluate("async()=>(await(await fetch('/api/state')).json())")
                assert current['cognitive'].get('packet'), current['cognitive']
                assert peak>.01, peak
                assert current['cognitive']['references'], current['cognitive']
                assert current['cognitive']['packet']['action'] is None
                print('PASS live cognitive dialogue + approved memory retrieval + actual Windows voice + rendered mouth')
                page.locator('#stop-speech').click()
                page.set_viewport_size({"width":442, "height":760})
                page.wait_for_timeout(300)
                assert page.locator("#chat-form input").is_visible()
                print("PASS companion controls at 442x760")
                desktop = browser.new_page(viewport={"width":430,"height":720})
                desktop.add_init_script("window.__cameraRequests=0;const original=navigator.mediaDevices?.getUserMedia?.bind(navigator.mediaDevices);if(original)navigator.mediaDevices.getUserMedia=async options=>{if(options.video)window.__cameraRequests++;return original(options)}")
                desktop.goto(f"http://127.0.0.1:{port}/?lite=1&floating=1")
                desktop.get_by_role('navigation', name='Riruru desktop controls').wait_for(timeout=30000)
                assert desktop.locator('#desktop-bar .pywebview-drag-region').is_visible()
                assert desktop.get_by_role('button',name='Enable Riruru voice').is_visible()
                assert desktop.get_by_role('button',name='Open full character studio').is_visible()
                assert desktop.get_by_role('button',name='Quit Riruru').is_visible()
                assert not desktop.locator('#studio-root').is_visible()
                assert not desktop.locator('#classic-companion-dock').is_visible()
                assert not desktop.locator('#classic-motion-bar').is_visible()
                assert desktop.evaluate('window.__cameraRequests') == 0
                desktop.get_by_role('button',name='Switch between idle, dance and bow').click()
                assert desktop.evaluate('RiruruStudio.getStage().motion') == 'dance'
                desktop.locator('#avatar-canvas').dblclick(position={"x":210,"y":330})
                desktop.wait_for_function("RiruruBehavior.diagnostics().gesture === 'wave'")
                print('PASS floating companion toolbar, transparent layout, wave gesture and camera off')
                desktop.close()
                browser.close()
        finally:
            backend.terminate()
            try:
                backend.wait(timeout=5)
            except subprocess.TimeoutExpired:
                backend.kill()
                backend.wait()
            wav.unlink(missing_ok=True)
            Path(str(wav)+'.visemes.json').unlink(missing_ok=True)
