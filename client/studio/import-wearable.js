import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { unpack, validateAvatar } from './export-model.js';

function database() {
  return new Promise((resolve,reject)=>{
    const open=indexedDB.open('riruru-studio-wearables',1);
    open.onupgradeneeded=()=>open.result.createObjectStore('files',{keyPath:'option'});
    open.onsuccess=()=>resolve(open.result);
    open.onerror=()=>reject(open.error);
  });
}
export async function savedWearables(record) {
  const db=await database();
  try{
    return await new Promise((resolve,reject)=>{
      const tx=db.transaction('files',record?'readwrite':'readonly');
      const files=tx.objectStore('files'), request=record?files.put(record):files.getAll();
      tx.oncomplete=()=>resolve(request.result);
      tx.onabort=tx.onerror=()=>reject(tx.error||Error('Could not save the wearable locally.'));
    });
  }finally{db.close();}
}
function restWorlds(json) {
  const parents=new Map();
  json.nodes.forEach((node,i)=>(node.children||[]).forEach(c=>parents.set(c,i)));
  const cache=new Map();
  function world(i){
    if(cache.has(i))return cache.get(i);
    const n=json.nodes[i],local=n.matrix?new THREE.Matrix4().fromArray(n.matrix):
      new THREE.Matrix4().compose(new THREE.Vector3().fromArray(n.translation||[0,0,0]),
        new THREE.Quaternion().fromArray(n.rotation||[0,0,0,1]),new THREE.Vector3().fromArray(n.scale||[1,1,1]));
    if(parents.has(i))local.premultiply(world(parents.get(i)));
    cache.set(i,local);return local;
  }
  return world;
}

export async function loadWearable(buffer, config, base, scene, nodeMap) {
  const source=unpack(buffer), src=source.json;
  if(src.extensions?.VRMC_vrm||src.extensions?.VRM)throw Error('Import a wardrobe-only GLB. A full avatar includes a second body and skeleton.');
  if(!src.meshes?.length || !src.nodes?.length)throw Error('This wearable has no mesh.');
  validateAvatar(source,'glb');
  if((src.extensionsUsed||[]).some(k=>!k.startsWith('KHR_materials_')&&k!=='KHR_texture_transform'))
    throw Error('Export the wearable as an uncompressed GLB with standard PBR materials.');
  if(src.animations?.length)throw Error('Remove animation clips from the wearable. Clothing uses Riruru’s skeleton.');
  if(src.meshes.some(m=>m.primitives.some(p=>p.mode!=null&&p.mode!==4)))throw Error('Wearables must use triangle geometry.');
  const names=new Map(base.nodes.map((n,i)=>[n.name,i]));
  const human=base.extensions.VRMC_vrm?.humanoid.humanBones
    ?? Object.fromEntries((base.extensions.VRM?.humanoid.humanBones||[]).map(b=>[b.bone,{node:b.node}]));
  for(const [key,n] of Object.entries(human))names.set(key,n.node);
  const avatarWorld=restWorlds(base),wearWorld=restWorlds(src);
  const joints=(src.skins||[]).map(s=>s.joints.map(j=>{
    const from=src.nodes[j], to=names.get(from?.name);
    if(to==null||!nodeMap.has(to))throw Error('Unmatched skeleton joint: '+(from?.name||j));
    const a=avatarWorld(to).elements,b=wearWorld(j).elements;
    if(a.some((v,k)=>Math.abs(v-b[k])>.015))throw Error('The rest pose differs at '+from.name+'. Bind the piece to the exported Riruru rig in metres.');
    return to;
  }));
  const active=new Set();
  function walk(i){if(active.has(i))return;active.add(i);(src.nodes[i].children||[]).forEach(walk);}
  src.scenes?.[src.scene||0]?.nodes.forEach(walk);
  const entries=Array.from(active).filter(i=>src.nodes[i].mesh!=null);
  if(!entries.length)throw Error('No visible wearable meshes in the GLB scene.');
  const attach=human[config.bone]?.node;
  if(entries.some(i=>src.nodes[i].skin==null)&&(config.slot!=='accessory'||attach==null))
    throw Error('Clothing needs the shared skin. Import rigid jewellery in Accessories and select an attachment bone.');
  const gltf=await new GLTFLoader().parseAsync(buffer,'');
  const roots=[];
  try{
    for(const index of entries) {
      const n=src.nodes[index],group=await gltf.parser.getDependency('node',index);
      const parent=n.skin==null?attach:null;
      const matrix=wearWorld(index).toArray();
      roots.push({index,parent,matrix,object:group,skin:n.skin});
    }
    for(const r of roots){
      const srcSkin=src.skins?.[r.skin];
      // Preserve accessory-local transforms. Avoid adding old armatures to the avatar.
      for(const child of [...r.object.children])if((gltf.parser.associations.get(child)||{}).nodes!=null)r.object.remove(child);
      if(srcSkin){
        r.object.traverse(mesh=>{
          if(mesh.isSkinnedMesh){
            const old=mesh.skeleton;
            const replacement=new THREE.Skeleton(joints[r.skin].map(j=>nodeMap.get(j)),old.boneInverses.map(m=>m.clone()));
            mesh.bind(replacement,mesh.bindMatrix.clone());
          }
        });
      }
      (r.parent==null?scene:nodeMap.get(r.parent)).add(r.object);
      new THREE.Matrix4().fromArray(r.matrix).decompose(r.object.position,r.object.quaternion,r.object.scale);
      r.object.visible=false;
    }
  }catch(e){for(const r of roots)r.object.removeFromParent();throw e;}
  return {source,roots,joints,gltf,config};
}
