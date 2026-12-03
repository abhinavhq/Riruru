import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { VRMLoaderPlugin, VRMUtils } from '@pixiv/three-vrm';
import { appendWearable, newDocument, pack, unpack } from './export-model.js';
import { loadWearable, savedWearables } from './import-wearable.js';

const validColor = s => typeof s === 'string' && /^#[0-9a-f]{6}$/i.test(s);
const number = (v,f,min,max) => Number.isFinite(v) ? THREE.MathUtils.clamp(v,min,max) : f;
const colorVector = c => [c.r,c.g,c.b];
function vertexArray(attribute) {
  const a=new Float32Array(attribute.count*3);
  for(let i=0;i<attribute.count;i++) {a[i*3]=attribute.getX(i);a[i*3+1]=attribute.getY(i);a[i*3+2]=attribute.getZ(i);}
  return a;
}

// Paint in the existing facial UV atlas so freckles, lips and blush follow all expressions.
function makeupCanvas(image, face) {
  const canvas=document.createElement('canvas');
  canvas.width=image.width;canvas.height=image.height;
  const c=canvas.getContext('2d');
  c.drawImage(image,0,0);c.scale(canvas.width,canvas.height);
  function spot(x,y,rx,ry,color,opacity) {
    c.save();c.translate(x,y);c.scale(rx,ry);c.globalAlpha=opacity;
    const g=c.createRadialGradient(0,0,0,0,0,1);g.addColorStop(0,color);g.addColorStop(1,color+'00');
    c.fillStyle=g;c.fillRect(-1,-1,2,2);c.restore();
  }
  const intensity=number(face.makeup,0,0,1);
  const blush=number(face.blush,intensity,0,1);
  for(const side of [-1,1]){
    spot(.5+side*.164,.615,.097,.044,'#ce5269',blush*.43);
    spot(.5+side*.159,.50,.067,.021,face.eyeshadow||'#9b6577',intensity*.29);
  }
  if(validColor(face.lips)){
    spot(.5,.761,.063,.009,face.lips,.74);
    spot(.5,.750,.052,.0065,face.lips,.62);
    spot(.497,.763,.027,.0017,'#fff1eb',.35);
  }
  if(face.freckles){
    let seed=175;const rand=()=>{seed=(1664525*seed+1013904223)>>>0;return seed/4294967296;};
    for(let i=0;i<64;i++){
      const x=(i%2?1:-1)*(.055+rand()*.148), y=.603+rand()*.041-(Math.abs(x)-.09)*.12;
      const r=.0011+rand()*.0018;spot(.5+x,y,r,r*.7,'#834b40',.38+rand()*.21);
    }
  }
  if(face.beautyMark)spot(.663,.652,.004,.003,'#492d32',.9);
  return canvas;
}

function makeRows(object, parser, meshDef, source, owned) {
  const rows=[];
  let next=0;
  function scan(node){
    if(node!==object&&(parser.associations.get(node)||{}).nodes!=null)return;
    if(node.isMesh){
      const a=parser.associations.get(node)||{};
      const pi=a.primitives??next;
      const p=meshDef.primitives[pi];
      if(!p)return;
      next=pi+1;
      const old=Array.isArray(node.material)?node.material:[node.material];
      const mats=old.map(m=>{const c=m.clone();owned.add(c);return c;});
      node.material=Array.isArray(node.material)?mats:mats[0];
      const material=source.materials?.[p.material];
      rows.push({node,pi,p,material,name:material?.name||'',mats,old,
        base:node.geometry,geometryKey:'',materialKey:'',changedGeometry:false,changedMaterial:false});
    }
    node.children.forEach(scan);
  }
  scan(object);return rows;
}
function rowAppearance(row, part, state) {
  const hair=state.hair||{},face=state.face||{},acc=part?.slot==='accessory' ? state.accessories?.[part.option] : null;
  const isHair=/HAIR$/.test(row.name)||part?.slot==='hair'||part?.slot==='bangs';
  const iris=/EyeIris/i.test(row.name);
  const skin=/_SKIN$/.test(row.name);
  const liner=/Eyeline/i.test(row.name);
  let tint;
  if(acc && validColor(acc.color))tint=acc.color;
  else if(isHair)tint=hair.color;
  else if(iris)tint=/Right/i.test(row.name)?face.irisRight:face.irisLeft;
  else if(skin)tint=face.skin;
  else if(liner)tint=face.eyeliner;
  else if(/FaceBrow/.test(row.name))tint=face.eyebrowColor;
  else if(part?.slot!=='accessory'&&part?.slot!=='hair'&&part?.slot!=='bangs')tint=state.wardrobe?.[part?.slot]?.color;
  const garment=state.wardrobe?.[part?.slot]||{};
  const paint=/^Face_\d+_SKIN/i.test(row.name) && (face.makeup>0||face.blush>0||face.freckles||face.beautyMark||validColor(face.lips));
  return {tint:validColor(tint)?tint:null,highlight:isHair&&validColor(hair.highlight)?hair.highlight:null,
    shine:isHair?number(hair.shine,.35,0,1):null,
    roughness:garment.roughness,metallic:garment.metallic,
    paint:paint?{makeup:face.makeup||0,blush:face.blush,eyeshadow:face.eyeshadow,freckles:!!face.freckles,beautyMark:!!face.beautyMark,lips:face.lips||null}:null};
}
function setMaterial(row, edit) {
  const key=JSON.stringify(edit);
  if(row.materialKey===key)return;
  const previous=row.edit;row.materialKey=key;row.edit=edit;
  row.changedMaterial=!!(edit.tint||edit.highlight||edit.paint||edit.shine!=null||edit.roughness!=null||edit.metallic!=null);
  if(JSON.stringify(previous?.paint)!==JSON.stringify(edit.paint)) {
    row.painted?.dispose();row.painted=null;
    const map=row.old[0].map;
    if(edit.paint&&map?.image){
      const canvas=makeupCanvas(map.image,edit.paint),t=new THREE.CanvasTexture(canvas);
      for(const k of ['colorSpace','flipY','wrapS','wrapT','magFilter','minFilter','anisotropy','channel'])t[k]=map[k];
      t.matrix.copy(map.matrix);t.needsUpdate=true;row.painted=t;
    }
  }
  for(const [i,mat] of row.mats.entries()){
    const orig=row.old[i];
    if(mat.color&&orig.color){
      mat.color.copy(orig.color);
      if(edit.tint)mat.color.set(edit.tint);
    }
    if(mat.shadeColorFactor?.isColor) {
      mat.shadeColorFactor.copy(edit.tint ? mat.color : orig.shadeColorFactor);
      if(edit.tint)mat.shadeColorFactor.multiplyScalar(.64);
    }
    if(edit.shine!=null){
      if('roughness' in mat)mat.roughness=.83-edit.shine*.65;
      if(mat.parametricRimColorFactor?.isColor){
        mat.parametricRimColorFactor.set(edit.highlight||'#d0cbd6').multiplyScalar(.025+edit.shine*.28);
        mat.parametricRimFresnelPowerFactor=3.5-edit.shine;
      }
    }
    if ('roughness' in mat) mat.roughness=edit.roughness??(edit.shine!=null?.83-edit.shine*.65:orig.roughness);
    if ('metalness' in mat) mat.metalness=edit.metallic??orig.metalness;
    mat.map=row.painted||orig.map;
    if('shadeMultiplyTexture' in mat)mat.shadeMultiplyTexture=row.painted||orig.shadeMultiplyTexture;
    mat.needsUpdate=true;
  }
}

function shapeFor(row,part,state){
  const hair=state.hair||{},face=state.face||{};
  if(part?.slot==='hair'||part?.slot==='bangs')return {type:'hair',length:part.slot==='bangs'?
    number(hair.bangs,1,.65,1.4):number(hair.length,1,.6,1.55),volume:number(hair.volume,1,.9,1.12),pivot:part.slot==='bangs'?1.54:1.497};
  if(/Eye(Iris|White|Highlight|Cornea)|FaceEyeline|^Face_\d+_SKIN/i.test(row.name))return {type:'eyes',
    size:number(face.eyeSize,1,.85,1.17),shape:number(face.eyeShape,1,.8,1.25),
    lashes:/FaceEyeline/i.test(row.name)?number(face.lashes,1,.75,1.35):1,skin:/_SKIN$/.test(row.name)};
  if(part?.slot==='accessory'){
    const a=state.accessories?.[part.option]||{};
    return {type:'accessory',x:number(a.x,0,-.5,.5),y:number(a.y,0,-.5,.5),z:number(a.z,0,-.5,.5),
      rx:number(a.rx,0,-180,180),ry:number(a.ry,0,-180,180),rz:number(a.rz,0,-180,180),scale:number(a.scale,1,.1,4)};
  }
  return {};
}
function setGeometry(row,shape,pivot) {
  const key=JSON.stringify(shape);if(row.geometryKey===key)return;row.geometryKey=key;
  const eye=shape.type==='eyes'&&(shape.size!==1||shape.shape!==1||shape.lashes!==1);
  const strand=shape.type==='hair'&&(shape.length!==1||shape.volume!==1);
  const attachment=shape.type==='accessory'&&(shape.x||shape.y||shape.z||shape.rx||shape.ry||shape.rz||shape.scale!==1);
  row.changedGeometry=!!(eye||strand||attachment);
  if(!row.changedGeometry){row.node.geometry=row.base;return;}
  // Keep the original morph dictionary, skin weights and all UVs shared. Only changed
  // attributes get private buffers, including on multiple garments sharing a base mesh.
  if(!row.geometry){
    const g=new THREE.BufferGeometry();
    g.setIndex(row.base.index);Object.assign(g.attributes,row.base.attributes);
    g.morphAttributes={...row.base.morphAttributes};g.morphTargetsRelative=row.base.morphTargetsRelative;
    g.groups=row.base.groups.map(s=>({...s}));g.drawRange={...row.base.drawRange};
    row.geometry=g;
    row.origPos=vertexArray(row.base.attributes.position);
    if(row.base.attributes.normal)row.origNorm=vertexArray(row.base.attributes.normal);
    g.setAttribute('position',new THREE.BufferAttribute(row.origPos.slice(),3));
    if(row.origNorm)g.setAttribute('normal',new THREE.BufferAttribute(row.origNorm.slice(),3));
  }
  const g=row.geometry,positions=g.attributes.position.array,normals=g.attributes.normal?.array;
  const v=new THREE.Vector3(),n=new THREE.Vector3(), rot=new THREE.Quaternion();
  if(attachment)rot.setFromEuler(new THREE.Euler(...[shape.rx,shape.ry,shape.rz].map(THREE.MathUtils.degToRad)));
  for(let i=0;i<positions.length;i+=3){
    v.fromArray(row.origPos,i);
    if(normals)n.fromArray(row.origNorm,i);
    if(strand&&v.y<shape.pivot){
      v.y=shape.pivot+(v.y-shape.pivot)*shape.length;
      if(normals){n.y/=shape.length;n.normalize();}
    }
    if(strand){
      v.x*=shape.volume;v.z=-.02+(v.z+.02)*shape.volume;
      if(normals){n.x/=shape.volume;n.z/=shape.volume;n.normalize();}
    }
    if(eye){
      const centerX=(v.x>=0?1:-1)*.041,centerY=1.445;
      const influence=shape.skin ? Math.exp(-(((v.x-centerX)/.038)**2+((v.y-centerY)/.022)**2)*1.5)*THREE.MathUtils.smoothstep(v.z,.013,.045) : 1;
      v.x+=(v.x-centerX)*(shape.size-1)*influence;
      v.y+=(v.y-centerY)*(shape.size*shape.shape*shape.lashes-1)*influence;
    }
    if(attachment){
      v.sub(pivot).multiplyScalar(shape.scale).applyQuaternion(rot).add(pivot);
      v.x+=shape.x;v.y+=shape.y;v.z+=shape.z;
      if(normals)n.applyQuaternion(rot);
    }
    v.toArray(positions,i);if(normals)n.toArray(normals,i);
  }
  g.attributes.position.needsUpdate=true;if(normals)g.attributes.normal.needsUpdate=true;
  g.computeBoundingBox();g.computeBoundingSphere();row.node.geometry=g;
}

function mapNodeObjects(gltf) {
  const nodes=new Map();
  gltf.scene.traverse(obj=>{
    const a=gltf.parser.associations.get(obj);
    if(a?.nodes!=null)nodes.set(a.nodes,obj);
  });
  return nodes;
}
export function createStudioEngine(gltf,buffer){
  const source=unpack(buffer),json=source.json,vrm=gltf.userData.vrm;
  if(!vrm||json.extensions?.VRMC_vrm?.specVersion!=='1.0')throw Error('The studio needs Riruru’s VRM 1.0 template.');
  const nodes=mapNodeObjects(gltf), items=[],owned=new Set(),imports=[],joints=[];
  let state={},disposed=false;
  const identity=json.meshes[1].extras?.studioFaceControls||{};
  function item(object,index,doc,parser,part,hidden,imported){
    const mesh=doc.meshes[doc.nodes[index].mesh], rows=makeRows(object,parser,mesh,doc,owned);
    const box=new THREE.Box3();
    for(const row of rows){row.base.computeBoundingBox();box.union(row.base.boundingBox);}
    return {object,index,rows,part,hidden,imported,pivot:box.isEmpty()?new THREE.Vector3():box.getCenter(new THREE.Vector3())};
  }
  for(const [i,object] of nodes){
    const n=json.nodes[i];
    if(n.mesh!=null)items.push(item(object,i,json,gltf.parser,n.extras?.studio,n.extras?.studioHideWhen));
  }
  const hairChain=chain=>/hair|fringe|ponytail|bang/i.test(chain.name||'');
  const hairBones=new Set((json.extensions.VRMC_springBone?.springs||[]).filter(hairChain)
    .flatMap(chain=>chain.joints.map(j=>nodes.get(j.node))));
  for(const joint of vrm.springBoneManager?.joints||[]){
    if(hairBones.has(joint.bone))joints.push({joint,drag:joint.settings.dragForce,stiff:joint.settings.stiffness,
      gravity:joint.settings.gravityPower,active:true});
  }
  function spring(drag,stiff,gravity,strength){
    return {dragForce:1-(1-(drag??.4))*strength,stiffness:(stiff??1)*(2-strength),gravityPower:(gravity??0)*strength};
  }
  function apply(next){
    state=next||{};
    for(const control of Object.keys(identity)){
      const value=number(state.face?.[control],0,-1,1);
      vrm.expressionManager.setValue('studio_'+control+'_positive',Math.max(0,value));
      vrm.expressionManager.setValue('studio_'+control+'_negative',Math.max(0,-value));
    }
    for(const obj of items){
      const {part,hidden,rows}=obj;
      const equipped=!part||(part.slot==='accessory'?!!state.accessories?.[part.option]?.enabled:state.parts?.[part.slot]===part.option);
      const occluded=Object.entries(hidden||{}).some(([slot,options])=>options.includes(state.parts?.[slot]));
      obj.object.visible=equipped&&!occluded;
      if(!obj.object.visible)continue;
      for(const row of rows){
        setMaterial(row,rowAppearance(row,part,state));setGeometry(row,shapeFor(row,part,state),obj.pivot);
      }
    }
    const strength=number(state.hair?.physics,1,0,1);
    for(const j of joints){
      if(j.active!==(strength>0)){
        j.joint.reset();j.active=strength>0;
        if(j.active)vrm.springBoneManager.addJoint(j.joint);
        else vrm.springBoneManager.deleteJoint(j.joint);
      }
      Object.assign(j.joint.settings,spring(j.drag,j.stiff,j.gravity,strength));
    }
  }
  async function install(record){
    if(disposed)throw Error('The studio is closed.');
    const existing=imports.find(i=>i.config.option===record.option);
    if(existing)return existing.config;
    const {bytes,...config}=record;
    const asset=await loadWearable(bytes,config,json,gltf.scene,nodes);
    for(const r of asset.roots){
      items.push(item(r.object,r.index,asset.source.json,asset.gltf.parser,{slot:config.slot,option:config.option},null,asset));
    }
    imports.push(asset);apply(state);return config;
  }
  async function importWearable(file,opts){
    if(!file||file.size>32*1024*1024)throw Error('Choose a wearable GLB up to 32 MB.');
    if(!['hair','bangs','top','jacket','bottom','dress','footwear','gloves','stockings','accessory'].includes(opts?.slot))throw Error('Choose a wardrobe slot.');
    const bytes=await file.arrayBuffer(),bone=opts.slot==='accessory'?(opts.bone||'head'):'';
    const digest=new Uint8Array(await crypto.subtle.digest('SHA-256',bytes));
    const id=Array.from(digest.subarray(0,16),b=>b.toString(16).padStart(2,'0')).join('');
    const option=['local',id,opts.slot,bone].filter(Boolean).join('-');
    const existing=imports.find(i=>i.config.option===option);
    if(existing)return existing.config;
    const record={slot:opts.slot,option,label:file.name.replace(/\.glb$/i,'').slice(0,80),bone,bytes};
    const result=await install(record);
    try{await savedWearables(record);}
    catch(e){
      const asset=imports.find(i=>i.config===result);
      for(let i=items.length-1;i>=0;i--)if(items[i].imported===asset){items[i].object.removeFromParent();items.splice(i,1);}
      imports.splice(imports.indexOf(asset),1);throw e;
    }
    return result;
  }
  async function restoreWearables(){
    let saved;
    try{saved=await savedWearables();}catch(e){console.warn('Local wardrobe storage unavailable.',e);return [];}
    const restored=[];
    for(const record of saved)try{restored.push(await install(record));}catch(e){console.warn('Could not restore '+record.label,e);}
    return restored;
  }
  async function exportModel(format='vrm'){
    const doc=newDocument(source),m=doc.json, maps=new Map(), paints=[];
    m.extensions.VRMC_vrm.meta.name='Riruru';
    delete m.extensions.VRMC_vrm.meta.thumbnailImage;
    for(const asset of imports)if(items.some(i=>i.imported===asset&&i.object.visible))maps.set(asset,appendWearable(doc,asset));
    const materialCache=new Map(),paintCache=new Map();
    for(const obj of items){
      const nodeIndex=obj.imported?maps.get(obj.imported)?.get(obj.index):obj.index;
      if(nodeIndex==null)continue;
      const n=m.nodes[nodeIndex];
      if(!obj.object.visible){delete n.mesh;delete n.skin;continue;}
      const identityActive=!obj.imported&&obj.index===1&&Object.keys(identity).some(k=>state.face?.[k]);
      const custom=obj.rows.filter(r=>r.changedMaterial||r.changedGeometry||identityActive);
      if(!custom.length)continue;
      const mesh=structuredClone(m.meshes[n.mesh]);n.mesh=m.meshes.push(mesh)-1;
      for(const row of custom){
        const p=mesh.primitives[row.pi];
        if(row.changedGeometry||identityActive){
          const positions=vertexArray(row.node.geometry.attributes.position);
          if(identityActive){
            for(const [control,indices] of Object.entries(identity)){
              const value=number(state.face?.[control],0,-1,1);
              if(!value)continue;
              const target=row.node.geometry.morphAttributes.position?.[indices[value>0?0:1]];
              if(!target)continue;
              const delta=vertexArray(target);
              for(let i=0;i<positions.length;i++)positions[i]+=delta[i]*Math.abs(value);
            }
          }
          p.attributes.POSITION=doc.positions(positions);
          if(row.node.geometry.attributes.normal)p.attributes.NORMAL=doc.positions(vertexArray(row.node.geometry.attributes.normal),false);
        }
        if(!row.changedMaterial||p.material==null)continue;
        const key=p.material+row.materialKey;
        if(materialCache.has(key)){p.material=materialCache.get(key);continue;}
        const oldMat=m.materials[p.material],mat=structuredClone(oldMat),runtime=row.mats[0];
        const pbr=mat.pbrMetallicRoughness??={},toon=mat.extensions?.VRMC_materials_mtoon;
        if(row.edit.roughness!=null)pbr.roughnessFactor=row.edit.roughness;
        if(row.edit.metallic!=null)pbr.metallicFactor=row.edit.metallic;
        if(row.edit.tint){
          pbr.baseColorFactor=[...colorVector(runtime.color),oldMat.pbrMetallicRoughness?.baseColorFactor?.[3]??1];
          if(toon&&runtime.shadeColorFactor)toon.shadeColorFactor=colorVector(runtime.shadeColorFactor);
        }
        if(row.edit.shine!=null){
          pbr.roughnessFactor=.83-row.edit.shine*.65;
          if(toon&&runtime.parametricRimColorFactor){
            toon.parametricRimColorFactor=colorVector(runtime.parametricRimColorFactor);
            toon.parametricRimFresnelPowerFactor=runtime.parametricRimFresnelPowerFactor;
          }
        }
        if(row.painted){
          const imageIndex=m.textures[pbr.baseColorTexture.index].source;
          if(!paintCache.has(imageIndex)){
            const canvas=row.painted.image;
            const result=new Promise((resolve,reject)=>canvas.toBlob(b=>b?resolve(b.arrayBuffer()):reject(Error('Could not encode the makeup texture.')),'image/png'));
            paints.push(result.then(bytes=>{m.images[imageIndex].bufferView=doc.block(new Uint8Array(bytes));m.images[imageIndex].mimeType='image/png';}));
            paintCache.set(imageIndex,true);
          }
        }
        p.material=m.materials.push(mat)-1;materialCache.set(key,p.material);
      }
    }
    const physics=number(state.hair?.physics,1,0,1);
    const springBone=m.extensions.VRMC_springBone;
    if(springBone){
      springBone.springs=springBone.springs.filter(chain=>physics>0||!hairChain(chain));
      for(const chain of springBone.springs.filter(hairChain))for(const j of chain.joints)Object.assign(j,spring(j.dragForce,j.stiffness,j.gravityPower,physics));
    }
    await Promise.all(paints);
    const bytes=pack(doc,format);
    // Reopen the actual output before offering a successful download.
    const reopened=await new GLTFLoader().register(p=>new VRMLoaderPlugin(p)).parseAsync(bytes,'');
    try {
      if(!reopened.scene.getObjectByProperty('isSkinnedMesh',true))throw Error('Export lost its skinned character.');
      if(format==='vrm'&&!reopened.userData.vrm?.humanoid.getRawBoneNode('head'))throw Error('Export lost its VRM humanoid rig.');
    } finally { VRMUtils.deepDispose(reopened.scene); }
    return new Blob([bytes],{type:'model/gltf-binary'});
  }
  function dispose(){
    disposed=true;
    for(const obj of items){
      if(obj.imported)obj.object.removeFromParent();
      for(const row of obj.rows){row.painted?.dispose();row.geometry?.dispose();row.node.geometry=row.base;row.node.material=row.old.length===1?row.old[0]:row.old;}
    }
    for(const mat of owned)mat.dispose();
  }
  return {apply,importWearable,restoreWearables,exportModel,dispose};
}
