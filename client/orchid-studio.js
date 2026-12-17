import { createOrchidImports } from './orchid-imports.js';
import { buildWorkspace } from './orchid-workspace.js';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { VRMLoaderPlugin, VRMUtils } from '@pixiv/three-vrm';
import { unpack, newDocument } from './studio/export-model.js';

const KEY = 'riruru.orchid.studio.v1';
function pack(doc) {
  const json = structuredClone(doc.json), chunks = [], encoder = new TextEncoder();
  let offset = 0;
  for (let i=0;i<doc.blocks.length;i++) {
    const block=doc.blocks[i], padding=(4-offset%4)%4;
    if(padding) chunks.push(new Uint8Array(padding));
    offset+=padding;
    json.bufferViews[i]={...json.bufferViews[i],buffer:0,byteOffset:offset,byteLength:block.length};
    chunks.push(block); offset+=block.length;
  }
  json.buffers=[{byteLength:offset}];
  let text=encoder.encode(JSON.stringify(json));
  const padded=new Uint8Array(Math.ceil(text.length/4)*4);padded.fill(32);padded.set(text);text=padded;
  const binary=new Uint8Array(Math.ceil(offset/4)*4);
  let cursor=0;for(const chunk of chunks){binary.set(chunk,cursor);cursor+=chunk.length;}
  const result=new Uint8Array(28+text.length+binary.length), view=new DataView(result.buffer);
  [0x46546c67,2,result.length,text.length,0x4e4f534a].forEach((v,i)=>view.setUint32(i*4,v,true));
  result.set(text,20);view.setUint32(20+text.length,binary.length,true);view.setUint32(24+text.length,0x004e4942,true);
  result.set(binary,28+text.length);return result.buffer;
}
export async function mountOrchidStudio({gltf,buffer,vrm,stage,settings,performance,speech,world}) {
  const source=unpack(buffer), rows=[], originals=new Map();
  gltf.scene.traverse(object=>{
    if(!object.isMesh)return;
    const association=gltf.parser.associations.get(object);
    if(association?.meshes==null || association.primitives==null)return;
    const primitive=source.json.meshes[association.meshes].primitives[association.primitives];
    const material=Array.isArray(object.material)?object.material[0]:object.material;
    if(!material||primitive.material==null)return;
    let ancestor=object, wardrobe, hair, footwear, accessory;
    while(ancestor){
      accessory??=ancestor.userData.orchidAccessory;
      wardrobe??=ancestor.userData.orchidWardrobe;
      hair??=ancestor.userData.orchidHair;
      footwear??=ancestor.userData.orchidFootwear;
      ancestor=ancestor.parent;
    }
    if([8,9].includes(primitive.material))hair='original';
    if(!accessory&&/Accessory_Glasses/.test(material.name))accessory='glasses';
    if(!accessory&&[12,13,14,15].includes(primitive.material))accessory='rose';
    if(!accessory&&/22.Hair_Accs/.test(material.name))accessory='ornament';
    if(!footwear&&([4,5].includes(primitive.material)||/Shoes_01_CLOTH/.test(material.name)))footwear='original';
    rows.push({wardrobe,hair,footwear,accessory,object,material,index:primitive.material,mesh:association.meshes,primitive:association.primitives,
      geometry:object.geometry,visible:object.visible});
    object.material=material.clone();
    rows[rows.length-1].material=object.material;
    if(!originals.has(primitive.material))originals.set(primitive.material,material.clone());
  });
  const imports=createOrchidImports(gltf,source);
  const importFailures=await imports.restore();
  const head=vrm.humanoid.getRawBoneNode('head'), headScale=head.scale.clone();
  let look={materials:{},hairLength:1,hairVolume:1,headSize:1}, undo=[], redo=[];
  const panel=document.createElement('details');
  panel.open=true;panel.id='orchid-studio';
  panel.style.cssText='position:fixed;z-index:60;right:12px;top:110px;width:min(320px,85vw);max-height:70vh;overflow:auto;padding:15px;background:#211b25f5;color:#f2dce7;border:1px solid #765064;border-radius:12px;font:13px system-ui';
  panel.innerHTML='<summary style="cursor:pointer;font-size:19px">Crimson Orchid studio</summary><p>Appearance</p>';
  const body=document.createElement('div');body.style.cssText='display:grid;gap:12px';panel.append(body);
  const status=document.createElement('p');status.role='status';panel.append(status);document.body.append(panel);
  const select=document.createElement('select');select.setAttribute('aria-label','Editable material');
  const names=[...originals.keys()];
  for(const index of names){
    const raw=source.json.materials[index].name||'';
    const readable=raw.replace(/_MATCAP.*$/i,'').replace(/\s*\(instance\)/gi,'')
      .replace(/^\d+[._]+/,'').replace(/_/g,' ').replace(/\s+/g,' ').trim();
    const option=new Option((readable||'Material')+' · '+index,index);
    option.title=raw;
    select.add(option);
  }
  body.append(select);
  function field(label,input){const row=document.createElement('label');row.style.cssText='display:grid;gap:5px';row.append(document.createTextNode(label),input);body.append(row);return input;}
  const color=field('Color',Object.assign(document.createElement('input'),{type:'color'}));
  const visible=field('Visible',Object.assign(document.createElement('input'),{type:'checkbox',checked:true}));
  const roughness=field('Surface roughness',Object.assign(document.createElement('input'),{type:'range',min:'.05',max:'1',step:'.01'}));
  const hairLength=field('Hair length',Object.assign(document.createElement('input'),{type:'range',min:'.85',max:'1.15',step:'.01',value:'1'}));
  const hairVolume=field('Hair volume',Object.assign(document.createElement('input'),{type:'range',min:'.94',max:'1.08',step:'.01',value:'1'}));
  const headSize=field('Head size',Object.assign(document.createElement('input'),{type:'range',min:'.94',max:'1.06',step:'.01',value:'1'}));
  const isHair=row=>!!row.hair;
  const irisTextures=new Map();
  let appliedHairLength, appliedHairVolume;
  function neutralIris(row) {
    if(irisTextures.has(row.index))return irisTextures.get(row.index);
    const base=originals.get(row.index), image=base.map?.image;
    if(!image)return null;
    const canvas=document.createElement('canvas');canvas.width=image.width;canvas.height=image.height;
    const context=canvas.getContext('2d',{willReadFrequently:true});context.drawImage(image,0,0);
    const data=context.getImageData(0,0,canvas.width,canvas.height);
    for(let i=0;i<data.data.length;i+=4){
      const light=Math.max(data.data[i],data.data[i+1],data.data[i+2]);
      data.data[i]=data.data[i+1]=data.data[i+2]=light;
    }
    context.putImageData(data,0,0);
    const texture=base.map.clone();texture.image=canvas;texture.needsUpdate=true;
    irisTextures.set(row.index,texture);return texture;
  }
  function apply() {
    const reshapeHair=appliedHairLength!==look.hairLength||appliedHairVolume!==look.hairVolume;
    const importedSlots=imports.slots(look.imports||[]);
    imports.apply(look.imports||[]);
    for(const row of rows) {
      const change=look.materials[row.index]||{}, base=originals.get(row.index);
      row.object.visible=(change.visible??row.visible)&&(!row.wardrobe||row.wardrobe===(look.outfit??'orchid'))&&(!row.hair||row.hair===(look.hairstyle??'original'))&&(!row.footwear||row.footwear===(look.footwear??'original'));
      if(row.accessory)row.object.visible&&=look.accessories?.[row.accessory]??!['locket','earrings','rings'].includes(row.accessory);
      if(importedSlots.has('hair')&&row.hair)row.object.visible=false;
      if(importedSlots.has('footwear')&&row.footwear)row.object.visible=false;
      if(importedSlots.has('dress')&&(/Tops_01_CLOTH|opaque bodice lining/.test(row.material.name)||row.wardrobe==='formal'&&!/Skin|hada/i.test(row.material.name)))row.object.visible=false;
      row.material.color?.copy(change.color?new THREE.Color(change.color):base.color);
      if('roughness' in row.material)row.material.roughness=change.roughness??base.roughness;
      if(row.material.shadeColorFactor?.isColor) {
        row.material.shadeColorFactor.copy(change.color?new THREE.Color(change.color).multiplyScalar(.65):base.shadeColorFactor);
      }
      if(isHair(row)||/Riruru (Left|Right) Iris/.test(row.material.name)){
        const nextMap=change.color?(neutralIris(row)||base.map):base.map;
        if(row.material.map!==nextMap||'shadeMultiplyTexture' in row.material&&row.material.shadeMultiplyTexture!==nextMap){
          row.material.map=nextMap;
          if('shadeMultiplyTexture' in row.material)row.material.shadeMultiplyTexture=nextMap;
          row.material.needsUpdate=true;
        }
      }
      if(isHair(row)&&reshapeHair){
        let geometry=row.geometry;
        if(look.hairLength!==1||look.hairVolume!==1){
          geometry=row.geometry.clone();
          const position=geometry.attributes.position;
          for(let i=0;i<position.count;i++){
            position.setXYZ(i,position.getX(i)*look.hairVolume,1.62+(position.getY(i)-1.62)*look.hairLength,position.getZ(i)*look.hairVolume);
          }
          geometry.computeVertexNormals();geometry.computeBoundingSphere();
        }
        if(row.object.geometry!==row.geometry)row.object.geometry.dispose();
        row.object.geometry=geometry;
      }
    }
    appliedHairLength=look.hairLength;
    appliedHairVolume=look.hairVolume;
    head.scale.copy(headScale).multiplyScalar(look.headSize??1);
    localStorage.setItem(KEY,JSON.stringify(look));
  }
  function refresh(){
    const index=Number(select.value), base=originals.get(index), change=look.materials[index]||{};
    color.value=change.color||'#'+base.color.getHexString();
    visible.checked=change.visible??true;
    roughness.disabled=!('roughness' in base);roughness.value=change.roughness??base.roughness??.7;
    hairLength.value=look.hairLength;hairVolume.value=look.hairVolume;headSize.value=look.headSize??1;
  }
  let lastOperation={status:'ready'};
  function commit(update){
    const previous=structuredClone(look);
    try{
      update();validate(look);apply();
      undo.push(previous);undo=undo.slice(-40);redo=[];
      lastOperation={status:'applied',time:new Date().toISOString()};
      refresh();return true;
    }catch(error){
      look=previous;
      try{apply();refresh();}catch(restoreError){status.textContent=restoreError.message;}
      lastOperation={status:'failed',error:error.message,time:new Date().toISOString()};
      status.textContent=error.message;return false;
    }
  }
  select.onchange=refresh;
  for(const [input,key] of [[color,'color'],[visible,'visible'],[roughness,'roughness']])input.onchange=()=>commit(()=>{
    const index=select.value;look.materials[index]={...look.materials[index],[key]:key==='visible'?input.checked:key==='roughness'?Number(input.value):input.value};
  });
  headSize.onchange=()=>commit(()=>look.headSize=Number(headSize.value));
  hairLength.onchange=()=>commit(()=>look.hairLength=Number(hairLength.value));
  hairVolume.onchange=()=>commit(()=>look.hairVolume=Number(hairVolume.value));
  function button(label,action){const b=document.createElement('button');b.textContent=label;b.style.cssText='padding:8px;background:#563545;color:#ffe9f3;border:1px solid #94647a;border-radius:6px';b.onclick=()=>Promise.resolve().then(action).catch(e=>status.textContent=e.message);body.append(b);return b;}
  button('Undo',()=>{if(undo.length){redo.push(structuredClone(look));look=undo.pop();apply();refresh();}});
  button('Redo',()=>{if(redo.length){undo.push(structuredClone(look));look=redo.pop();apply();refresh();}});
  button('Reset selected material',()=>commit(()=>delete look.materials[select.value]));
  button('Reset Crimson Orchid',()=>commit(()=>look={materials:{},hairLength:1,hairVolume:1}));
  function download(blob,name){const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
  button('Save look JSON',()=>download(new Blob([JSON.stringify({format:'riruru-orchid',version:1,look},null,2)],{type:'application/json'}),'riruru-orchid-look.json'));
  function validate(candidate){
    if(!candidate||typeof candidate.materials!=='object'||!Number.isFinite(candidate.hairLength)||candidate.hairLength<.85||candidate.hairLength>1.15||!Number.isFinite(candidate.hairVolume)||candidate.hairVolume<.94||candidate.hairVolume>1.08)throw Error('Invalid Orchid look.');
    imports.validate(candidate.imports||[]);
    if(candidate.accessories!==undefined&&(!candidate.accessories||typeof candidate.accessories!=='object'||Object.entries(candidate.accessories).some(([key,value])=>!['locket','earrings','rings','glasses','rose','ornament'].includes(key)||typeof value!=='boolean')))throw Error('Invalid accessory selection.');
    if(candidate.hairstyle!==undefined&&!['original','bob'].includes(candidate.hairstyle))throw Error('Unknown hairstyle.');
    if(candidate.footwear!==undefined&&!['original','sneakers'].includes(candidate.footwear))throw Error('Unknown footwear.');
    if(candidate.outfit!==undefined&&!['orchid','formal'].includes(candidate.outfit))throw Error('Unknown outfit.');
    if(candidate.headSize!==undefined&&(!Number.isFinite(candidate.headSize)||candidate.headSize<.94||candidate.headSize>1.06))throw Error('Invalid head size.');
    for(const [key,value] of Object.entries(candidate.materials)){
      if(!names.includes(Number(key))||!value||typeof value!=='object')throw Error('Unknown material.');
      if(value.color!==undefined&&!/^#[0-9a-f]{6}$/i.test(value.color))throw Error('Invalid color.');
      if(value.visible!==undefined&&typeof value.visible!=='boolean')throw Error('Invalid visibility.');
      if(value.roughness!==undefined&&(!Number.isFinite(value.roughness)||value.roughness<.05||value.roughness>1))throw Error('Invalid surface roughness.');
    }return candidate;
  }
  const file=field('Load look JSON',Object.assign(document.createElement('input'),{type:'file',accept:'.json'}));
  file.onchange=async()=>{try{
    if(!file.files[0]||file.files[0].size>20000)throw Error('Choose a look JSON under 20 KB.');
    const data=JSON.parse(await file.files[0].text());
    if(data.format!=='riruru-orchid'||data.version!==1)throw Error('Choose an Orchid look.');
    const next=validate(data.look);commit(()=>look=next);
  }catch(e){status.textContent=e.message;}};
  async function exportModel(){
    const doc=newDocument(source), json=doc.json;
    const headIndex=gltf.parser.associations.get(head)?.nodes;
    if(headIndex!=null)json.nodes[headIndex].scale=head.scale.toArray();
    for(const [index,change] of Object.entries(look.materials)){
      const material=json.materials[index];
      if(change.color){const c=new THREE.Color(change.color);material.pbrMetallicRoughness??={};material.pbrMetallicRoughness.baseColorFactor=[c.r,c.g,c.b,1];
        const legacy=json.extensions.VRM.materialProperties[index];if(legacy)legacy.vectorProperties._Color=[c.r,c.g,c.b,1];}
      const iris=irisTextures.get(Number(index));
      if(change.color&&iris){
        const blob=await new Promise(resolve=>iris.image.toBlob(resolve,'image/png'));
        if(!blob)throw Error('Could not encode iris texture.');
        const imageIndex=json.images.push({mimeType:'image/png',bufferView:doc.block(new Uint8Array(await blob.arrayBuffer()))})-1;
        const originalTexture=json.textures[material.pbrMetallicRoughness.baseColorTexture.index];
        const textureIndex=json.textures.push({...originalTexture,source:imageIndex})-1;
        material.pbrMetallicRoughness.baseColorTexture.index=textureIndex;
        const legacy=json.extensions.VRM.materialProperties[index];
        if(legacy){legacy.textureProperties._MainTex=textureIndex;legacy.textureProperties._ShadeTexture=textureIndex;}
      }
      if(change.roughness!=null){material.pbrMetallicRoughness??={};material.pbrMetallicRoughness.roughnessFactor=change.roughness;}
    }
    for(const row of rows)if(isHair(row)){
      const attributes=row.object.geometry.attributes;
      const values=new Float32Array(attributes.position.count*3);
      for(let i=0;i<attributes.position.count;i++)values.set([attributes.position.getX(i),attributes.position.getY(i),attributes.position.getZ(i)],i*3);
      json.meshes[row.mesh].primitives[row.primitive].attributes.POSITION=doc.positions(values);
      if(attributes.normal){
        const normals=new Float32Array(attributes.normal.count*3);
        for(let i=0;i<attributes.normal.count;i++)normals.set([attributes.normal.getX(i),attributes.normal.getY(i),attributes.normal.getZ(i)],i*3);
        json.meshes[row.mesh].primitives[row.primitive].attributes.NORMAL=doc.positions(normals,false);
      }
    }
    for(const row of rows)if(!row.object.visible){
      const primitive=json.meshes[row.mesh].primitives[row.primitive],indices=new Uint16Array([0,0,0]);
      primitive.indices=json.accessors.push({bufferView:doc.block(new Uint8Array(indices.buffer),34963),componentType:5123,count:3,type:'SCALAR',min:[0],max:[0]})-1;
    }
    // Preserve primitive indices used by the facial expressions. Empty indices hide a part.
    for(const mesh of json.meshes)for(const primitive of mesh.primitives){
      if(look.materials[primitive.material]?.visible===false){
        const bytes=new Uint16Array([0,0,0]);
        primitive.indices=json.accessors.push({bufferView:doc.block(new Uint8Array(bytes.buffer),34963),componentType:5123,count:3,type:'SCALAR',min:[0],max:[0]})-1;
      }
    }
    imports.export(doc,look.imports||[]);
    const output=pack(doc);
    const check=await new GLTFLoader().register(p=>new VRMLoaderPlugin(p)).parseAsync(output,'');
    try{if(!check.userData.vrm?.humanoid)throw Error('Export lost its humanoid rig.');}finally{VRMUtils.deepDispose(check.scene);}
    return new Blob([output],{type:'model/gltf-binary'});
  }
  button('Export customized Orchid VRM',async()=>{status.textContent='Validating VRM…';download(await exportModel(),'Riruru-Crimson-Orchid-Custom.vrm');status.textContent='VRM exported and reopened successfully.';});
  try{const saved=localStorage.getItem(KEY);if(saved)look=validate(JSON.parse(saved));apply();}catch(e){status.textContent=e.message;}
  buildWorkspace({panel,body,status,select,source,vrm,settings,stage,world,
    getLook:()=>structuredClone(look),
    setLook:value=>commit(()=>look=validate(structuredClone(value))),
    refresh,
    assets:()=>imports.list(),
    importAsset:async(file,slot,bone)=>{
      const asset=await imports.import(file,slot,bone);
      commit(()=>{
        const selected=(look.imports||[]).filter(id=>slot==='accessory'||imports.list().find(a=>a.option===id)?.slot!==slot);
        look.imports=[...new Set([...selected,asset.option])];
      });
      return asset;
    }});
  if(importFailures.length)status.textContent=importFailures.join(' / ');
  refresh();
  function setAppearance(value){
    if(!commit(()=>look=validate(structuredClone(value))))throw Error(lastOperation.error);
  }
  function equip(slot,value){
    const next=structuredClone(look);
    if(slot==='hair')next.hairstyle=value==='long-wine'?'original':value;
    else if(slot==='footwear')next.footwear=value;
    else if(slot==='outfit')next.outfit=value;
    else throw Error('That equipment slot needs a compatible imported asset.');
    setAppearance(next);
  }
  function setColor(slot,color){
    if(!/^#[0-9a-f]{6}$/i.test(color))throw Error('Invalid color.');
    const next=structuredClone(look),matching=rows.filter(row=>slot==='hair'?isHair(row):slot==='eyes'?/Riruru (Left|Right) Iris/.test(row.material.name):false);
    if(!matching.length)throw Error('This color target is unavailable.');
    for(const row of matching)next.materials[row.index]={...next.materials[row.index],color};
    setAppearance(next);
  }
  function accessorize(id,enabled){
    const next=structuredClone(look);
    next.accessories={...next.accessories,[id]:enabled};
    setAppearance(next);
  }
  return {setAppearance,equip,setColor,accessorize,getCustomizationDiagnostics:()=>({lastOperation,imports:imports.list().map(a=>({id:a.option,slot:a.slot,label:a.label})),look:structuredClone(look),visibleMeshes:rows.filter(r=>r.object.visible).map(r=>r.object.name)}),getParts:()=>rows.map(row=>({name:row.object.name,material:row.material.name,color:row.material.color?.getHexString(),accessory:row.accessory,wardrobe:row.wardrobe,hair:row.hair,footwear:row.footwear,visible:row.object.visible})),getAppearance:()=>structuredClone(look),exportModel,reset:()=>{look={materials:{},hairLength:1,hairVolume:1};apply();refresh();}};
}
