/** Read-only local VRM render check using installed Edge and Chrome DevTools. */
import { spawn } from 'node:child_process';
import { createServer } from 'node:net';
import { mkdtemp, mkdir, readFile, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { once } from 'node:events';
import { setTimeout as wait } from 'node:timers/promises';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const edge = process.env.CHROMIUM_PATH || path.join(process.env['ProgramFiles(x86)'] || 'C:\\Program Files (x86)', 'Microsoft', 'Edge', 'Application', 'msedge.exe');
const python = path.join(root, '.venv', 'Scripts', 'python.exe');
const output = path.join(root, '.riruru', 'perfection', 'real-viewer.png');
const port = await new Promise((resolve, reject) => {
  const server = createServer(); server.once('error', reject);
  server.listen(0, '127.0.0.1', () => { const value=server.address().port; server.close(() => resolve(value)); });
});
const profile = await mkdtemp(path.join(tmpdir(), 'riruru-real-viewer-'));
const backend = spawn(python, ['-u', '-c', 'import sys; from riko import viewer; viewer.PORT=int(sys.argv[1]); viewer.serve_studio(False)', String(port)],
  {cwd:root,windowsHide:true,stdio:['ignore','pipe','pipe']});
const browser = spawn(edge, ['--headless=new','--no-first-run','--disable-extensions','--disable-background-networking',
  '--disable-gpu','--remote-debugging-port=0','--user-data-dir='+profile,'about:blank'],
  {windowsHide:true,stdio:['ignore','pipe','pipe']});
let ws;
let failed;
let backendOutput='';
let browserOutput='';
const redact=s=>s.replace(/session=[^\s&]+/g,'session=[redacted]');
for(const stream of [backend.stdout,backend.stderr]) stream.on('data',bytes=>backendOutput=(backendOutput+bytes.toString()).slice(-2000));
for(const stream of [browser.stdout,browser.stderr]) stream.on('data',bytes=>browserOutput=(browserOutput+bytes.toString()).slice(-2000));
async function until(check, limit=90000) {
  const end=Date.now()+limit;
  while(Date.now()<end) {
    const result=await check(); if(result) return result;
    if(backend.exitCode!==null)
      throw Error(`Viewer (${backend.exitCode}) or Edge (${browser.exitCode}) stopped before loading. ${redact(backendOutput)} ${browserOutput}`);
    await wait(100);
  }
  throw Error('Timed out waiting for the real viewer.');
}
try {
  const privateUrl=await until(()=>backendOutput.match(/\[studio\] (http:\/\/\S+)/)?.[1]);
  const devPort=await until(async()=>{try{return (await readFile(path.join(profile,'DevToolsActivePort'),'utf8')).split(/\r?\n/)[0];}catch{return null;}},15000);
  const pages=await (await fetch(`http://127.0.0.1:${devPort}/json/list`)).json();
  ws=new WebSocket(pages.find(page=>page.type==='page').webSocketDebuggerUrl);
  await once(ws,'open');
  let id=0;
  const pending=new Map();
  ws.addEventListener('message',event=>{
    const message=JSON.parse(event.data); const item=pending.get(message.id); if(!item)return;
    pending.delete(message.id); message.error?item.reject(Error(message.error.message)):item.resolve(message.result);
  });
  const call=(method,params={})=>new Promise((resolve,reject)=>{
    const key=++id; pending.set(key,{resolve,reject}); ws.send(JSON.stringify({id:key,method,params}));
    setTimeout(()=>{if(pending.delete(key))reject(Error('DevTools call timed out: '+method+'; Edge exit='+browser.exitCode+'; '+browserOutput.slice(-500)))},30000).unref();
  });
  const evaluate=async expression=>{
    const result=await call('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});
    if(result.exceptionDetails)throw Error(result.exceptionDetails.text);
    return result.result.value;
  };
  await call('Page.navigate',{url:privateUrl});
  await until(async()=>await evaluate('!!window.RiruruStudio').catch(()=>false));
  const diagnostics=await evaluate('window.RiruruStudio.diagnostics()');
  if(!diagnostics || diagnostics.humanoidBones<10 || diagnostics.frames<1) throw Error('Avatar did not render a humanoid frame.');
  if(await evaluate(`!document.querySelector('#orchid-studio').open && !document.querySelector('#orchid-nav').hidden`) )
    throw Error('Compact studio navigation covers the avatar while the editor is closed.');
  await call('Performance.enable');
  const metrics=async()=>Object.fromEntries((await call('Performance.getMetrics')).metrics.map(row=>[row.name,row.value]));
  const before=await metrics();
  const frameBefore=await evaluate('window.RiruruStudio.diagnostics().frames');
  const sampleStart=performance.now();
  await wait(2000);
  const elapsed=(performance.now()-sampleStart)/1000;
  const frameAfter=await evaluate('window.RiruruStudio.diagnostics().frames');
  const after=await metrics();
  const sample={seconds:Math.round(elapsed*100)/100,
    frames:frameAfter-frameBefore,
    fps:Math.round((frameAfter-frameBefore)/elapsed*10)/10,
    taskMs:Math.round((after.TaskDuration-before.TaskDuration)*1000),
    jsHeapMiB:Math.round(after.JSHeapUsedSize/1048576)};
  await mkdir(path.dirname(output),{recursive:true});
  const shot=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});
  await writeFile(output,Buffer.from(shot.data,'base64'));
  await evaluate(`(()=>{
    document.querySelector('#orchid-studio').open=true;
    [...document.querySelectorAll('#orchid-nav button')].find(button=>button.textContent==='Wardrobe').click();
    return true;
  })()`);
  await until(async()=>await evaluate(`!document.querySelector('#orchid-nav').hidden`).catch(()=>false),3000);
  await until(async()=>await evaluate(`[...document.querySelectorAll('#orchid-studio button')].some(button=>button.textContent==='Crimson Orchid formal dress')`).catch(()=>false),10000);
  await evaluate(`[...document.querySelectorAll('#orchid-studio button')].find(button=>button.textContent==='Crimson Orchid formal dress').click()`);
  await until(async()=>await evaluate(`window.RiruruStudio.getParts().some(part=>part.wardrobe==='formal'&&part.visible)`).catch(()=>false),10000);
  if(await evaluate(`window.RiruruStudio.getParts().some(part=>part.wardrobe==='orchid'&&part.visible)`))
    throw Error('Original outfit still overlaps the formal dress.');
  await evaluate(`[...document.querySelectorAll('#orchid-nav button')].find(button=>button.textContent==='Saved Looks').click()`);
  await until(async()=>await evaluate(`[...document.querySelectorAll('#orchid-studio button')].some(button=>button.textContent==='Export appearance card')`).catch(()=>false),10000);
  await call('Page.setDownloadBehavior',{behavior:'allow',downloadPath:profile});
  await evaluate(`(()=>{
    document.querySelector('#orchid-studio input[placeholder="Name this look"]').value='Aura test';
    [...document.querySelectorAll('#orchid-studio button')].find(button=>button.textContent==='Export appearance card').click();
    return true;
  })()`);
  const exported=await until(async()=>{try{return JSON.parse(await readFile(path.join(profile,'riruru-character-card.json'),'utf8'));}catch{return null;}},10000);
  if(exported.name!=='Aura test'||exported.appearance.outfit!=='formal')throw Error('Exported appearance card does not match the viewer.');
  if('privateMemory' in exported || 'permissions' in exported)throw Error('Export included private fields.');
  await evaluate(`(()=>{
    const input=document.querySelector('input[aria-label="Import appearance card"]');
    const transfer=new DataTransfer();transfer.items.add(new File(['{"format":"invalid"}'],'bad-card.json',{type:'application/json'}));
    input.files=transfer.files;input.dispatchEvent(new Event('change'));return true;
  })()`);
  await until(async()=>await evaluate(`document.querySelector('#orchid-studio [role="status"]')?.textContent?.includes('Unsupported character card') || [...document.querySelectorAll('#orchid-studio *')].some(element=>element.textContent==='Unsupported character card or avatar base.')`).catch(()=>false),10000);
  if(await evaluate(`window.RiruruStudio.getAppearance().outfit!=='formal'`))throw Error('Invalid card changed the avatar.');
  await evaluate(`(async()=>{
    const {createCharacterCard}=await import('./character-card.js');
    const look=window.RiruruStudio.getAppearance();look.outfit='orchid';
    const card=createCharacterCard('Local test',look);
    const input=document.querySelector('input[aria-label="Import appearance card"]');
    const transfer=new DataTransfer();transfer.items.add(new File([JSON.stringify(card)],'test-card.json',{type:'application/json'}));
    input.files=transfer.files;input.dispatchEvent(new Event('change'));return true;
  })()`);
  await until(async()=>await evaluate(`window.RiruruStudio.getAppearance().outfit==='orchid'`).catch(()=>false),10000);
  await evaluate(`[...document.querySelectorAll('#orchid-studio button')].find(button=>button.textContent==='Undo').click()`);
  await until(async()=>await evaluate(`window.RiruruStudio.getAppearance().outfit==='formal'`).catch(()=>false),10000);
  await call('Page.reload',{ignoreCache:true});
  await until(async()=>await evaluate(`!!window.RiruruStudio && window.RiruruStudio.getAppearance().outfit==='formal'`).catch(()=>false),30000);
  await evaluate(`dispatchEvent(new CustomEvent('riruru:hud',{detail:{status:'Ready',companion:{activity:{active:true,pose:'walking',motion:'walk'}}}}))`);
  await until(async()=>await evaluate(`window.RiruruStudio.getStage().motion==='walk'`).catch(()=>false),10000);
  await evaluate(`dispatchEvent(new CustomEvent('riruru:hud',{detail:{status:'Speaking',companion:{activity:{active:true,pose:'walking',motion:'walk'}}}}))`);
  await until(async()=>await evaluate(`window.RiruruStudio.getStage().motion==='idle'`).catch(()=>false),10000);
  await evaluate(`dispatchEvent(new CustomEvent('riruru:hud',{detail:{status:'Ready',companion:{activity:{active:true,pose:'walking',motion:'walk'}}}}))`);
  await until(async()=>await evaluate(`window.RiruruStudio.getStage().motion==='walk'`).catch(()=>false),10000);
  await evaluate(`dispatchEvent(new CustomEvent('riruru:hud',{detail:{status:'Ready',companion:{activity:{active:false}}}}))`);
  await until(async()=>await evaluate(`window.RiruruStudio.getStage().motion==='idle'`).catch(()=>false),10000);
  const savedRoom=await evaluate(`(async()=>{
    const response=await fetch('/studio/assets/ginkgo-barrette.glb');
    if(!response.ok)throw Error('Room test GLB unavailable');
    const file=new File([await response.blob()],'local-room.glb',{type:'model/gltf-binary'});
    await RiruruStudio.importEnvironment(file);
    await RiruruStudio.saveEnvironment();
    RiruruStudio.clearEnvironment();
    if(RiruruStudio.worldSnapshot())throw Error('Room did not clear');
    const restored=await RiruruStudio.restoreEnvironment();
    await RiruruStudio.forgetEnvironment();
    RiruruStudio.clearEnvironment();
    return restored.name==='local-room.glb';
  })()`);
  if(!savedRoom)throw Error('Saved room did not restore.');
  await evaluate(`(()=>{
    const input=document.querySelector('#local-image');
    const bytes=Uint8Array.from(atob('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jR9sAAAAASUVORK5CYII='),c=>c.charCodeAt(0));
    const files=new DataTransfer(); files.items.add(new File([bytes],'local-test.png',{type:'image/png'}));
    input.files=files.files; input.dispatchEvent(new Event('change')); return true;
  })()`);
  await until(async()=>await evaluate(`!document.querySelector('#media-stage').hidden`).catch(()=>false),10000);
  const mediaBefore=await metrics();
  const mediaFrameBefore=await evaluate('window.RiruruStudio.diagnostics().frames');
  await wait(2000);
  const mediaAfter=await metrics();
  const mediaFrameAfter=await evaluate('window.RiruruStudio.diagnostics().frames');
  const mediaSample={frames:mediaFrameAfter-mediaFrameBefore,
    taskMs:Math.round((mediaAfter.TaskDuration-mediaBefore.TaskDuration)*1000)};
  if(mediaSample.frames!==0) throw Error('Avatar kept rendering behind local media.');
  await evaluate(`document.querySelector('#show-avatar').click()`);
  await until(async()=>await evaluate(`window.RiruruStudio.diagnostics().frames>${mediaFrameAfter}`).catch(()=>false),10000);
  console.log(JSON.stringify({result:'passed',humanoidBones:diagnostics.humanoidBones,triangles:diagnostics.triangles,sample,mediaSample,wardrobe:'formal mesh replaces original',card:'export, malformed import, valid import, undo and reload passed',activity:'walk, speech hold, resume, disable passed with synthetic HUD events',room:'import, save, clear, restore, forget passed',screenshot:output}));
} catch(error) { failed=error; console.error(error); }
finally {
  if(ws) ws.close();
  for(const child of [browser,backend]) if(child.exitCode===null) child.kill();
  const resolved=path.resolve(profile);
  if(path.dirname(resolved)===path.resolve(tmpdir()) && path.basename(resolved).startsWith('riruru-real-viewer-')) {
    try { await Promise.race([rm(resolved,{recursive:true,force:true,maxRetries:4,retryDelay:200}),wait(3000)]); }
    catch(error) { if(!['EBUSY','EPERM'].includes(error.code)) console.warn('Profile cleanup:',error.message); }
  }
}
process.exit(failed?1:0);
