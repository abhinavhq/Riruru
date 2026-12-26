import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { VRMLoaderPlugin, VRMUtils } from '@pixiv/three-vrm';
import { setupHud } from './hud.js';
import { createPerformance } from './studio/performance.js';
import { createStage } from './studio/stage.js';
import { connectSpeech } from './studio/speech.js';
import { setupCompanion } from './companion.js';
import { createCharacterDirector } from './character-director.js';
import { createBehavior, mountBehaviorStudio } from './behavior.js';
import { mountDesktopCompanion } from './desktop-companion.js';
import { createWorld } from './world.js';

const sources = {
  composite: 'models/riruru-composite.vrm',
  'model-1':'models/riruru-imported-1.vrm', 'model-2':'models/riruru-imported-2.vrm', 'model-3':'models/riruru-imported-3.vrm',
  studio: 'models/riruru-composite.vrm', 'classic-studio': 'models/riruru-studio.vrm', 'silver-ginkgo': 'models/riruru-studio.vrm',
  'original-wine': 'models/riruru-studio.vrm', 'ginkgo-classic': 'models/riruru-silver-ginkgo.vrm',
  'wine-jacket': 'models/riruru-original-wine.vrm', riruru: 'models/riruru-nocturne.vrm', riko: 'models/riruru-nocturne.vrm'
};
async function resource(url, type) {
  const res = await fetch(url);
  if (!res.ok) throw new Error('Could not load ' + url + ' (HTTP ' + res.status + ').');
  return res[type]();
}

export async function startAvatar() {
  const viewport = document.querySelector('#viewport');
  const loading = document.querySelector('#loading');
  const params = new URLSearchParams(location.search);
  const lite = params.get('lite') === '1';
  const canvas = document.querySelector('#avatar-canvas');
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: lite ? 'low-power' : 'default' });
  renderer.xr.enabled = true;
  renderer.xr.setReferenceSpaceType('local-floor');
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  const hud = setupHud(canvas);
  const loader = new GLTFLoader().register(parser => new VRMLoaderPlugin(parser));
  const url = sources[params.get('preview')] ?? 'avatar.vrm';
  const [buffer, moods] = await Promise.all([resource(url, 'arrayBuffer'), resource('studio/emotions.json', 'json')]);
  loading.textContent = 'Preparing Riruru’s rig…';
  const gltf = await loader.parseAsync(buffer, new URL('.', location.href).href);
  const vrm = gltf.userData.vrm;
  if (!vrm?.humanoid) throw Error('The configured avatar needs a VRM humanoid rig.');
  VRMUtils.rotateVRM0(vrm);
  const isComposite = Boolean(gltf.parser.json.asset.extras?.riruruComposite);
  if (isComposite) {
    vrm.scene.traverse(object => {
      if (!object.isMesh) return;
      if (/gothic/.test(object.name)) { object.geometry.computeVertexNormals(); object.geometry.normalizeNormals(); }
      for (const material of Array.isArray(object.material) ? object.material : [object.material]) {
        material.emissive?.setRGB(.005,.005,.005);
        if (material.shadeColorFactor && /Body|SKIN|Skin|hada/.test(material.name)) material.shadeColorFactor.setRGB(.62,.52,.54);
        if (material.rimLightingMixFactor !== undefined) material.rimLightingMixFactor = .15;
        if (material.shadingShiftFactor !== undefined) material.shadingShiftFactor = -.05;
        if (material.matcapFactor) material.matcapFactor.setRGB(.1,.1,.1);
        if (/Body|Tops|Shoes/.test(material.name)) {
          material.transparent = false;
          material.opacity = 1;
          material.depthWrite = true;
        }
      }
    });
  }
  const scene = new THREE.Scene();
  scene.add(vrm.scene);
  scene.updateMatrixWorld(true);
  const camera = new THREE.PerspectiveCamera(30, 1, .025, 40);
  const stage = createStage(vrm, scene, renderer, camera, viewport, lite);
  window.addEventListener('riruru:thumbnail',event=>{renderer.render(scene,camera);event.detail(canvas.toDataURL('image/webp',.65));});
  window.addEventListener('riruru:screenshot',()=>{
    renderer.render(scene,camera);
    canvas.toBlob(blob=>{
      if(!blob)return;
      const url=URL.createObjectURL(blob),link=document.createElement('a');
      link.href=url;link.download='riruru-portrait.png';link.click();
      setTimeout(()=>URL.revokeObjectURL(url),1000);
    },'image/png');
  });
  const isStudio = gltf.parser.json.asset.extras?.riruruStudioCatalog === 1;
  const armAngle = isStudio || /Nocturne|Silver Ginkgo/.test(vrm.meta.name) ? .81 : 1.30;
  const behavior=createBehavior(vrm,moods);
  const performance = createPerformance(vrm, moods, camera, canvas, armAngle,behavior);
  const speech = connectSpeech(document.querySelector('#voice'), document.querySelector('#start'), performance, hud);
  let settings = { view: 'full', emotion: 'auto', motion: 'idle', eyeContact: true, lighting: 'studio', background: '#24222b' };
  let director;
  let fiber, studio, engine;
  let renderedFrames = 0;
  const world = createWorld(scene, bytes => loader.parseAsync(bytes, ''));
  function resize() {
    const width = Math.max(1, viewport.clientWidth), height = Math.max(1, viewport.clientHeight);
    stage.resize(width, height);
    fiber?.resize(width, height);
  }
  resize();
  if (isStudio) {
    const [{createStudioEngine}, {mountStudio, mountScene}, catalog] = await Promise.all([
      import('./studio/engine.js'), import('./studio/dist/studio.js'), resource('studio/assets/catalog.json','json')
    ]);
    engine = createStudioEngine(gltf, buffer);
    for (const entry of await engine.restoreWearables()) {
      catalog.slots[entry.slot]?.push({ id: entry.option, label: entry.label });
    }
    fiber = await mountScene(canvas, renderer, scene, camera, { width: viewport.clientWidth, height: viewport.clientHeight });
    studio = mountStudio(document.getElementById('studio-root'), {
      catalog, apply: engine.apply, exportModel: engine.exportModel, importWearable: engine.importWearable,
      importEnvironment: world.importRoom, clearEnvironment: world.clear, worldSnapshot: world.snapshot,
      saveEnvironment: world.saveRoom, restoreEnvironment: world.restoreRoom, forgetEnvironment: world.forgetRoom,
      stage(next) {
        settings = next; stage.apply(settings);
        document.querySelector('#theme-color').value = next.background;
      },
      onMount() {
        const dock = document.querySelector('#companion-dock');
        dock.append(document.querySelector('#hud'), document.querySelector('#start'));
        setupCompanion(dock);
        resize();
      }
    });
    // Every edit uses the same store as the inspector, including validation, persistence and undo.
    const api = {
      getPreset: studio.getPreset, getAppearance: studio.getAppearance, setAppearance: studio.setAppearance, setPreset: studio.setPreset,
      getStage: studio.getStage, setStage: studio.setStage, exportModel: engine.exportModel,
      async importWearable(file, options) {
        const item = await engine.importWearable(file, options);
        catalog.slots[item.slot].push({ id: item.option, label: item.label });
        api.equip(item.slot, item.option);
        return item;
      },
      options: () => structuredClone(catalog.slots),
      importEnvironment: world.importRoom,
      clearEnvironment: world.clear,
      worldSnapshot: world.snapshot,
      saveEnvironment: world.saveRoom,
      restoreEnvironment: world.restoreRoom,
      forgetEnvironment: world.forgetRoom,
      equip(slot, option) {
        if (slot === 'accessory') return api.accessorize(option, { enabled: true });
        const look = studio.getAppearance();
        look.parts[slot] = option;
        studio.setAppearance(look);
      },
      accessorize(option, changes) {
        const look = studio.getAppearance();
        look.accessories[option] = { enabled: true, ...look.accessories[option], ...changes };
        studio.setAppearance(look);
      },
      state(value = null) { performance.state(value); },
      lipSync: speech.lipSync,
      greet: performance.greet
    };
    api.diagnostics = () => ({
      visemes: Object.fromEntries(['aa','ee','ih','oh','ou'].map(name => [name, vrm.expressionManager.getValue(name)])),
      speaking: !document.querySelector('#voice').paused,
      humanoidBones: Object.keys(vrm.humanoid.humanBones).length,
      triangles: renderer.info.render.triangles,
      frames: renderedFrames, audio: speech.diagnostics(), hidden: document.hidden
    });
    window.RiruruStudio = Object.freeze(api);
    let commandRevision = 0;
    let commandSession;
    addEventListener('riruru:hud', ({ detail }) => {
      const session = detail.companion?.session;
      if (session !== commandSession) {
        commandSession = session;
        commandRevision = 0;
        try {
          const saved = JSON.parse(localStorage.getItem('riruru.avatar-command') || '{}');
          if (saved.session === session) commandRevision = saved.revision || 0;
        } catch {}
      }
      const command = detail.companion?.avatar;
      if (!command || command.revision <= commandRevision) return;
      commandRevision = command.revision;
      try {localStorage.setItem('riruru.avatar-command', JSON.stringify({session,revision:commandRevision}));} catch {}
      if (command.action === 'preset') api.setPreset(command.value);
      if (command.action === 'stage') api.setStage(command.value);
      if (command.action === 'equip') api.equip(command.slot, command.value);
      if (command.action === 'accessory') api.accessorize(command.value, { enabled: command.enabled });
      if (command.action === 'vision') void hud.analyze(command.value);
      if (command.action === 'collection') {
        const look = api.getAppearance(), outfit = catalog.collections[command.value];
        for (const [slot, value] of Object.entries(outfit)) {
          if (slot === 'accessory') look.accessories = Object.fromEntries(value.map(id => [id, {enabled:true}]));
          else look.parts[slot] = value;
        }
        api.setAppearance(look);
      }
    });
    document.querySelector('#theme-color').addEventListener('input', e => studio.setStage({ background: e.target.value }));
    dispatchEvent(new CustomEvent('riruru:ready', { detail: api }));
  }
  if (!isStudio) {
    const dock = document.createElement('details');
    dock.id = 'classic-companion-dock';
    dock.style.cssText = 'position:fixed;right:12px;top:65px;z-index:30;width:min(310px,80vw);max-height:75vh;overflow:auto;background:#241e29;padding:10px;border-radius:10px;color:white';
    const summary = document.createElement('summary');summary.textContent='Companion tools';dock.append(summary);
    document.body.append(dock);setupCompanion(dock);
    const motionBar = document.createElement('div');
    motionBar.id = 'classic-motion-bar';
    motionBar.style.cssText='position:fixed;bottom:18px;left:12px;z-index:40;display:flex;gap:6px;flex-wrap:wrap;max-width:85vw';
    const change = update => { if(update.motion)director?.manual(update.motion);Object.assign(settings, update);stage.apply(settings); };
    for (const [label, update] of [['Full body',{view:'full'}],['Face',{view:'portrait'}],['Idle',{motion:'idle'}],['Walk',{motion:'walk'}],['Sit',{motion:'sit'}],['Dance',{motion:'dance'}],['Bow',{motion:'bow'}]]) {
      const button=document.createElement('button');button.textContent=label;
      button.style.cssText='padding:8px;background:#342632;color:white;border:1px solid #ac748e;border-radius:6px';
      button.onclick=()=>change(update);motionBar.append(button);
    }
    const rotate=document.createElement('button');rotate.textContent='360° rotation';
    rotate.setAttribute('aria-pressed','false');
    rotate.onclick=()=>{change({autoRotate:!settings.autoRotate});rotate.setAttribute('aria-pressed',String(settings.autoRotate));};
    motionBar.append(rotate);document.body.append(motionBar);
    const {mountOrchidStudio}=await import('./orchid-studio.js');
    const orchid=isComposite
      ? await mountOrchidStudio({gltf,buffer,vrm,stage,settings,performance,speech,world})
      : {};
    window.RiruruStudio={...orchid,getPreset:()=> 'crimson-orchid',
      setStage:change,getStage:()=>({...settings}),
      importEnvironment:world.importRoom,clearEnvironment:world.clear,worldSnapshot:world.snapshot,
      saveEnvironment:world.saveRoom,restoreEnvironment:world.restoreRoom,forgetEnvironment:world.forgetRoom,
      diagnostics:()=>({
        frames:renderedFrames,
        visemes:Object.fromEntries(['aa','ee','ih','oh','ou'].map(name=>[name,vrm.expressionManager.getValue(name)])),
        speaking:!document.querySelector('#voice').paused,
        humanoidBones:Object.keys(vrm.humanoid.humanBones).length,
        triangles:renderer.info.render.triangles,
        audio:speech.diagnostics(),hidden:document.hidden,
        camera:camera.position.toArray(),
        hips:vrm.humanoid.getRawBoneNode('hips').quaternion.toArray(),
        leg:vrm.humanoid.getRawBoneNode('leftUpperLeg').quaternion.toArray(),
        head:vrm.humanoid.getRawBoneNode('head').quaternion.toArray()
      })
    };
  }
  if(!isStudio){
    let commandToken='';
    addEventListener('riruru:hud',({detail})=>{
      const command=detail.companion?.avatar;
      if(!command)return;
      const token=detail.companion.session+':'+command.revision;
      if(token===commandToken)return;
      commandToken=token;
      const api=window.RiruruStudio;
      try{
        if(command.action==='stage')api.setStage(command.value);
        else if(command.action==='color')api.setColor(command.slot,command.value);
        else if(command.action==='equip')api.equip(command.slot,command.value);
        else if(command.action==='accessory')api.accessorize(command.value,command.enabled);
        else if(command.action==='preset'&&command.value==='crimson-orchid')api.reset();
        else if(command.action==='collection'&&['gothic','formal'].includes(command.value))api.equip('outfit',command.value==='gothic'?'orchid':'formal');
        else if(command.action!=='vision')throw Error('Choose an available Orchid asset in the studio.');
      }catch(error){document.querySelector('#control-result').textContent=error.message;}
    });
    dispatchEvent(new CustomEvent('riruru:ready',{detail:window.RiruruStudio}));
  }
  const voiceElement = document.querySelector('#voice');
  director = createCharacterDirector(motion => {
    if(isStudio)window.RiruruStudio.setStage({motion});
    else{settings.motion=motion;stage.apply(settings);}
  });
  addEventListener('riruru:manual-motion',({detail})=>director.manual(detail.motion));
  addEventListener('riruru:hud', ({detail}) => director.ingest({
    activity: detail.companion?.activity, status: detail.status,
    voicePlaying: !voiceElement.paused && !voiceElement.ended
  }));
  for (const event of ['play','pause','ended']) voiceElement.addEventListener(event, () =>
    director.ingest({voicePlaying: !voiceElement.paused && !voiceElement.ended}));
  window.RiruruCharacterDirector = Object.freeze({snapshot: director.snapshot});
  window.RiruruBehavior={...behavior,performance:performance.diagnostics,stop:speech.stop,
    morphs:()=>{const result=[];vrm.scene.traverse(o=>{if(o.morphTargetInfluences)result.push({name:o.name,weights:[...o.morphTargetInfluences]});});return result;},
    inventory:()=>({expressions:behavior.supported,bones:Object.keys(vrm.humanoid.humanBones),
      morphs:gltf.parser.json.meshes.flatMap(m=>m.extras?.targetNames||[]),animations:gltf.animations.map(a=>a.name),
      springJoints:vrm.springBoneManager?.joints.size||0})};
  mountBehaviorStudio(behavior,performance,speech,stage,value=>window.RiruruStudio.setStage(value));
  const chooser = document.createElement('select');
  chooser.setAttribute('aria-label','Riruru avatar model');
  chooser.style.cssText='position:fixed;z-index:100;top:10px;left:10px;max-width:230px;padding:8px;background:#281f2b;color:white;border:1px solid #ac748e;border-radius:8px';
  for (const [id,label] of [['composite','Riruru · Crimson Orchid'],['model-1','Avatar 1 · Myxaq'],['model-2','Avatar 2 · 美兎'],['model-3','Avatar 3 · Worldian'],['studio','Crimson Orchid studio']]) chooser.add(new Option(label,id));
  if (!params.has('preview')) chooser.add(new Option('Configured avatar','configured'));
  chooser.value=params.get('preview')||'configured';
  chooser.onchange=()=>{const url=new URL(location.href);if(chooser.value==='configured')url.searchParams.delete('preview');else url.searchParams.set('preview',chooser.value);location.href=url.href;};
  document.body.append(chooser);
  if (isComposite) {
    const download=document.createElement('a');
    download.href=params.has('preview')?'models/riruru-composite.vrm':'avatar.vrm';download.download='Riruru-Crimson-Orchid.vrm';
    download.textContent='Download Riruru VRM';
    download.style.cssText='position:fixed;top:48px;left:12px;z-index:100;color:#efbdd2;font:13px system-ui';
    document.body.append(download);
  }
  stage.apply(settings);
  const home = vrm.scene.position.clone();
  renderer.xr.addEventListener('sessionstart', () => {vrm.scene.position.set(0,0,-2);});
  renderer.xr.addEventListener('sessionend', () => {vrm.scene.position.copy(home);});
  addEventListener('riruru:vr', async () => {
    try {
      if (!navigator.xr || !await navigator.xr.isSessionSupported('immersive-vr')) throw Error('A supported WebXR headset is required.');
      const session = await navigator.xr.requestSession('immersive-vr', {optionalFeatures:['local-floor']});
      await renderer.xr.setSession(session);
    } catch (error) {
      document.querySelector('#control-result').textContent = error.message;
    }
  });
  if (params.get('floating') === '1') {
    stage.setDesktop(true);
    mountDesktopCompanion();
    document.querySelector('a[download="Riruru-Crimson-Orchid.vrm"]')?.remove();
    resize();
    stage.frame();
  }
  new ResizeObserver(resize).observe(viewport);
  loading.hidden = true;
  let previous = -1;
  let nextFrame = 0;
  let performanceSeconds=0, performanceFrames=0, performanceScale=1;
  function animate(now) {
    if (!renderer.xr.isPresenting && document.hidden) { previous=-1;nextFrame=0;return; }
    if (lite && !renderer.xr.isPresenting) {
      if (now < nextFrame) return;
      nextFrame = Math.max(nextFrame + 1000/30, now);
    }
    const dt = previous < 0 ? .016 : Math.min(.1, (now - previous) / 1000);
    previous = now;
    const sound = speech.sample();
    hud.voiceLevel.value = Math.min(1, sound.level > .005 ? sound.level * 6 : hud.micLevel || 0);
    // A local image/video replaces the canvas; keep audio feedback but suspend
    // VRM pose, spring physics, camera updates and rendering until it returns.
    if (hud.mediaVisible) return;
    if(lite && !document.hidden && !renderer.xr.isPresenting){
      performanceSeconds+=dt;performanceFrames++;
      if(performanceSeconds>=4){
        const fps=performanceFrames/performanceSeconds;
        performanceScale=fps<23?Math.max(.55,performanceScale-.1):fps>28?Math.min(1,performanceScale+.05):performanceScale;
        stage.setPerformanceScale(performanceScale);
        performanceSeconds=0;performanceFrames=0;
      }
    }
    renderedFrames += 1;
    performance.pose(dt, settings, hud, sound);
    stage.update(dt);
    if (fiber) fiber.render(now);
    else renderer.render(scene, camera);
  }
  renderer.setAnimationLoop(animate);
}
