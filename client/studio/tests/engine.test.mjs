import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { VRMLoaderPlugin } from '@pixiv/three-vrm';
import { createStudioEngine } from '../engine.js';
import { unpack } from '../export-model.js';
import { loadWearable } from '../import-wearable.js';

// Three.js can parse real geometry, rigging, and materials in Node. Image decoding
// needs a browser. These tests don't sample texture pixels or render a frame.
globalThis.self??=globalThis;
globalThis.createImageBitmap??=async()=>({width:512,height:512,close(){}});
globalThis.ProgressEvent??=class {constructor(type,init){Object.assign(this,init,{type});}};
const folder=new URL('../',import.meta.url);
const catalog=JSON.parse(fs.readFileSync(new URL('assets/catalog.json',folder)));
const file=fs.readFileSync(new URL('../models/riruru-studio.vrm',folder));
const raw=file.buffer.slice(file.byteOffset,file.byteOffset+file.byteLength);
const read=buffer=>new GLTFLoader().register(p=>new VRMLoaderPlugin(p)).parseAsync(buffer,'');
const load=async()=>{const gltf=await read(raw);return {gltf,engine:createStudioEngine(gltf,raw)};};
function look(preset,extras={}){
  const parts=catalog.presets[preset];
  return {parts,accessories:Object.fromEntries(parts.accessory.map(id=>[id,{enabled:true}])),...extras};
}
test('VRM export contains exactly the selected wardrobe and reloads with rig, bindings and spring colliders',async()=>{
  const {engine}=await load();
  for(const preset of Object.keys(catalog.presets)){
    const value=look(preset,{hair:{physics:.76,length:1.1,color:'#885667'},
      face:{eyeSize:1.06,irisLeft:'#997766',irisRight:'#3f76bb'}});
    engine.apply(value);
    const blob=await engine.exportModel('vrm'), data=await blob.arrayBuffer();
    const avatar=unpack(data).json, visible=avatar.nodes.filter(n=>n.mesh!=null&&n.extras?.studio);
    for(const {extras:{studio}} of visible) assert.ok(studio.slot==='accessory'?
      value.accessories[studio.option]?.enabled:value.parts[studio.slot]===studio.option);
    for(const o of value.parts.accessory)assert.ok(visible.some(n=>n.extras.studio.option===o));
    const iris=avatar.materials.filter(m=>m.name.startsWith('EyeIris'));
    assert.equal(iris.length,2);
    assert.notDeepEqual(iris[0].pbrMetallicRoughness.baseColorFactor,iris[1].pbrMetallicRoughness.baseColorFactor);
    const loaded=(await read(data)).userData.vrm;
    assert.equal(Object.keys(loaded.humanoid.humanBones).length,54);
    for(const name of ['blink','happy','aa','ee','oh'])assert.ok(loaded.expressionManager.getExpression(name));
    assert.ok(loaded.springBoneManager.colliderGroups.length);
    assert.ok(data.byteLength<raw.byteLength);
  }
  engine.dispose();
});
test('plain GLB reopens and hair physics switch preserves clothing springs',async()=>{
  const {gltf,engine}=await load();
  const hairOff=look('gothic-automata',{hair:{physics:0}});
  const before=gltf.userData.vrm.springBoneManager.joints.size;
  engine.apply(hairOff);
  assert.ok(gltf.userData.vrm.springBoneManager.joints.size<before);
  const stopped=unpack(await(await engine.exportModel('vrm')).arrayBuffer()).json.extensions.VRMC_springBone;
  assert.ok(stopped.springs.length);assert.ok(stopped.springs.every(s=>s.name!=='Hair'));
  engine.apply(look('crimson-noir'));
  assert.equal(gltf.userData.vrm.springBoneManager.joints.size,before);
  const data=await(await engine.exportModel('glb')).arrayBuffer();
  const plain=await new GLTFLoader().parseAsync(data,'');
  assert.ok(plain.scene.getObjectByProperty('isSkinnedMesh',true));
  assert.equal(unpack(data).json.extensions?.VRMC_vrm,undefined);
  await assert.rejects(loadWearable(raw,{slot:'accessory',bone:'head'}, {},null,new Map()),/full avatar/);
  engine.dispose();
});

test('facial sculpt is visible on the rig and baked into exports without losing expressions',async()=>{
  const {gltf,engine}=await load();
  const source=unpack(raw).json;
  const controls=source.meshes[1].extras.studioFaceControls;
  assert.equal(Object.keys(controls).length,9);
  engine.apply(look('crimson-noir',{face:{jaw:.8,eyeSpacing:-.5,irisSize:.3},hair:{volume:1.08}}));
  gltf.userData.vrm.update(.016);
  assert.equal(gltf.userData.vrm.expressionManager.getValue('studio_jaw_positive'),.8);
  const out=await(await engine.exportModel('vrm')).arrayBuffer();
  const loaded=await read(out),document=unpack(out).json;
  const originalFace=source.meshes[source.nodes[1].mesh];
  const newFace=document.meshes[document.nodes[1].mesh];
  assert.notDeepEqual(document.accessors[newFace.primitives[0].attributes.POSITION].min,
    source.accessors[originalFace.primitives[0].attributes.POSITION].min);
  assert.ok(loaded.userData.vrm.expressionManager.getExpression('blink'));
  assert.ok(loaded.userData.vrm.expressionManager.getExpression('aa'));
  assert.ok(newFace.primitives.every(p=>p.targets.length===75));
  engine.dispose();
});
