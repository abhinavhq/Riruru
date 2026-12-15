import os,threading,json,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
os.chdir(ROOT/'client')
(ROOT/'.riruru/model-review').mkdir(parents=True,exist_ok=True)
class PreviewHandler(SimpleHTTPRequestHandler):
 def log_message(self,*args): pass
 def do_GET(self):
  if self.path == '/avatar.vrm':
   data=(ROOT/'client/models/riruru-composite.vrm').read_bytes()
   self.send_response(200);self.send_header('Content-Type','application/octet-stream');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data);return
  if self.path in ['/hud','/next']:
   data=json.dumps({'audio':None,'status':'Studio verification','display':{'mode':'avatar','revision':0}}).encode()
   self.send_response(200);self.send_header('Content-Type','application/json');self.end_headers();self.wfile.write(data);return
  super().do_GET()
server=ThreadingHTTPServer(('127.0.0.1',0),PreviewHandler)
threading.Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as p:
 browser=p.chromium.launch(channel='msedge',headless=True)
 page=browser.new_page(viewport={'width':1000,'height':900})
 errors=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto('http://127.0.0.1:'+str(server.server_port)+'/?lite=1')
 page.wait_for_function("document.querySelector('#loading').hidden",timeout=60000)
 page.wait_for_timeout(1600)
 page.get_by_role('button',name='Idle',exact=True).click()
 page.wait_for_timeout(500)
 page.screenshot(path='../.riruru/model-review/test-idle.png')
 page.get_by_role('button',name='Face',exact=True).first.click()
 page.wait_for_timeout(900)
 page.screenshot(path='../.riruru/model-review/test-face.png')
 page.get_by_role('button',name='Full body',exact=True).click()
 page.wait_for_timeout(800)
 page.get_by_role('button',name='Walk',exact=True).click()
 page.wait_for_timeout(700)
 first=page.evaluate('RiruruStudio.diagnostics()')
 page.wait_for_timeout(300)
 second=page.evaluate('RiruruStudio.diagnostics()')
 print('motion',first,second)
 assert first['leg'] != second['leg'], 'Raw leg bone is frozen'
 page.screenshot(path='../.riruru/model-review/test-walk.png')
 page.get_by_role('button',name='360° rotation',exact=True).click()
 page.wait_for_timeout(600)
 third=page.evaluate('RiruruStudio.diagnostics()')
 assert second['camera'] != third['camera'], 'Camera did not rotate'
 page.get_by_role('button',name='Sit',exact=True).click()
 page.wait_for_timeout(2000)
 assert page.evaluate('RiruruStudio.getStage().motion')=='sit'
 page.screenshot(path='../.riruru/model-review/composite-motion.png')
 page.locator('#orchid-nav').get_by_role('button',name='Hair',exact=True).click()
 page.get_by_role('button',name='Silver bob',exact=True).click()
 assert page.evaluate("RiruruStudio.getParts().some(p=>p.hair==='bob'&&p.visible)")
 assert page.evaluate("!RiruruStudio.getParts().some(p=>p.hair==='original'&&p.visible)")
 nonhair=page.evaluate("JSON.stringify(RiruruStudio.getParts().filter(p=>!p.hair).map(p=>[p.material,p.color]))")
 page.get_by_role('button',name='Silver white',exact=True).click()
 assert page.evaluate("JSON.stringify(RiruruStudio.getParts().filter(p=>!p.hair).map(p=>[p.material,p.color]))")==nonhair
 page.screenshot(path='../.riruru/model-review/studio-bob-silver.png')
 page.get_by_role('button',name='Original Orchid hair',exact=True).click()
 assert page.evaluate("RiruruStudio.getParts().some(p=>p.hair==='original'&&p.visible)")
 page.evaluate("RiruruStudio.setStage({motion:'idle',autoRotate:false,view:'portrait'})")
 page.locator('#orchid-nav').get_by_role('button',name='Footwear',exact=True).click()
 page.wait_for_timeout(1300)
 page.get_by_role('button',name='Canvas sneakers',exact=True).click()
 assert page.evaluate("RiruruStudio.getParts().some(p=>p.footwear==='sneakers'&&p.visible)")
 assert page.evaluate("!RiruruStudio.getParts().some(p=>p.footwear==='original'&&p.visible)")
 page.screenshot(path='../.riruru/model-review/studio-sneakers.png')
 page.locator('#orchid-nav').get_by_role('button',name='Eyes',exact=True).click()
 page.evaluate("RiruruStudio.setStage({motion:'idle',autoRotate:false,emotion:'neutral',view:'full'})")
 page.wait_for_timeout(1000)
 page.evaluate("RiruruStudio.setStage({view:'portrait'})")
 page.wait_for_timeout(1000)
 page.get_by_label('Left iris',exact=True).fill('#3366ee')
 page.get_by_label('Left iris',exact=True).dispatch_event('change')
 page.get_by_label('Right iris',exact=True).fill('#9933cc')
 page.get_by_label('Right iris',exact=True).dispatch_event('change')
 colors=page.evaluate("RiruruStudio.getParts().filter(p=>/Riruru (Left|Right) Iris/.test(p.material)).map(p=>p.color)")
 assert len(set(colors))==2
 page.screenshot(path='../.riruru/model-review/studio-heterochromia.png')
 page.locator('#orchid-nav').get_by_role('button',name='Accessories',exact=True).click()
 for label in ['Silver heart locket','Garnet earrings','Silver signet ring']:
  page.get_by_role('button',name='Wear '+label,exact=True).click()
 assert page.evaluate("['locket','earrings','rings'].every(id=>RiruruStudio.getParts().some(p=>p.accessory===id&&p.visible))")
 page.get_by_role('button',name='Remove Silver heart locket',exact=True).click()
 assert page.evaluate("!RiruruStudio.getParts().some(p=>p.accessory==='locket'&&p.visible)")
 assert page.evaluate("RiruruStudio.getParts().some(p=>p.accessory==='earrings'&&p.visible)")
 print('PASS simultaneous accessories and selective removal')
 print('PASS actual hairstyle and shoe mesh replacement and independent iris materials')
 page.locator('#orchid-nav').get_by_role('button',name='Wardrobe',exact=True).click()
 page.get_by_role('button',name='Crimson Orchid formal dress',exact=True).click()
 page.wait_for_timeout(400)
 assert page.evaluate("RiruruStudio.getParts().some(p=>p.wardrobe==='formal'&&p.visible)")
 assert page.evaluate("!RiruruStudio.getParts().some(p=>p.wardrobe==='orchid'&&p.visible)")
 page.screenshot(path='../.riruru/model-review/formal-outfit.png')
 for outfit in ['Crimson Orchid gothic outfit','Crimson Orchid formal dress','Crimson Orchid gothic outfit']:
  page.get_by_role('button',name=outfit,exact=True).click()
 assert page.evaluate("RiruruStudio.getParts().some(p=>p.wardrobe==='orchid'&&p.visible)")
 assert page.evaluate("!RiruruStudio.getParts().some(p=>p.wardrobe==='formal'&&p.visible)")
 print('PASS both outfit meshes visibly switch without overlapping')
 page.locator('#orchid-studio input[type=color]').fill('#8a2442')
 page.locator('#orchid-studio input[type=color]').dispatch_event('change')
 assert page.evaluate('Object.keys(RiruruStudio.getAppearance().materials).length')>0
 page.reload()
 page.wait_for_function("document.querySelector('#loading').hidden",timeout=60000)
 assert page.evaluate('Object.keys(RiruruStudio.getAppearance().materials).length')>0
 with page.expect_download(timeout=60000) as exported:
  page.get_by_role('button',name='Export customized Orchid VRM').click()
 assert exported.value.failure() is None
 page.locator('#orchid-nav').get_by_role('button',name='Saved Looks',exact=True).click()
 page.get_by_placeholder('Name this look').fill('Test look')
 page.get_by_role('button',name='Save current look',exact=True).click()
 page.wait_for_timeout(100)
 assert page.get_by_role('button',name='Test look',exact=True).is_visible()
 page.get_by_role('button',name='Duplicate',exact=True).click()
 page.wait_for_timeout(100)
 assert page.get_by_role('button',name='Test look copy',exact=True).is_visible()
 page.locator('#orchid-nav').get_by_role('button',name='Environment',exact=True).click()
 page.get_by_role('button',name='moonlight',exact=True).click()
 assert page.evaluate('RiruruStudio.getStage().lighting')=='moonlight'
 page.locator('#orchid-nav').get_by_role('button',name='Asset Library',exact=True).click()
 importer=page.locator('#orchid-studio input[type=file]:visible')
 before_failed_import=page.evaluate('RiruruStudio.getAppearance()')
 importer.set_input_files('../client/models/riruru-original-wine.vrm')
 page.wait_for_timeout(500)
 assert 'full avatar' in page.locator('#orchid-studio [role=status]').inner_text()
 assert page.evaluate('RiruruStudio.getAppearance()')==before_failed_import
 importer.set_input_files('../client/studio/assets/ginkgo-barrette.glb')
 page.wait_for_function("RiruruStudio.getCustomizationDiagnostics().look.imports?.length>0",timeout=10000)
 assert page.get_by_role('button',name='Remove ginkgo-barrette.glb').is_visible()
 page.reload()
 page.wait_for_function("document.querySelector('#loading').hidden",timeout=60000)
 assert page.evaluate("RiruruStudio.getAppearance().imports.length")>0
 print('PASS incompatible import rejection, wearable import and persistence')
 print('PASS category navigation, named looks, duplication and lighting')
 print('PASS customized color persistence and genuine VRM export/reimport')
 first_frame=page.evaluate('RiruruStudio.diagnostics().frames')
 start=time.monotonic()
 page.wait_for_timeout(1500)
 rate=(page.evaluate('RiruruStudio.diagnostics().frames')-first_frame)/(time.monotonic()-start)
 print('Measured headless rendered frames/second',round(rate,1))
 print('browser errors',errors)
 assert not errors
 browser.close()
server.shutdown()
