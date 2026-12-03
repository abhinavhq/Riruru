// Keep the VRM document authoritative. A scene-only Three.js exporter loses humanoid,
// expression, and spring-bone bindings. All node indices remain stable while editing.
const JSON_CHUNK = 0x4e4f534a;
const BIN_CHUNK = 0x004e4942;
const align = n => Math.ceil(n / 4) * 4;
const clone = value => structuredClone(value);
export function unpack(bytes) {
  const view = new DataView(bytes);
  if (view.byteLength < 28 || view.getUint32(0, true) !== 0x46546c67 ||
      view.getUint32(4, true) !== 2 || view.getUint32(8, true) !== bytes.byteLength ||
      view.getUint32(16, true) !== JSON_CHUNK) throw Error('Expected a binary glTF 2 file.');
  const n = view.getUint32(12, true);
  if (28 + n > bytes.byteLength || view.getUint32(24+n, true) !== BIN_CHUNK ||
      view.getUint32(20+n, true) !== bytes.byteLength-28-n) throw Error('Missing or damaged binary chunk.');
  const json = JSON.parse(new TextDecoder().decode(new Uint8Array(bytes, 20, n)));
  if (json.asset?.version !== '2.0' || json.buffers?.length !== 1 || json.buffers[0].uri ||
      json.images?.some(img => img.uri != null)) throw Error('Use a self-contained GLB with embedded textures.');
  return {json, bin:new Uint8Array(bytes, 28+n)};
}

function textureInfos(obj, cb) {
  if (!obj || typeof obj !== 'object') return;
  for (const [key, value] of Object.entries(obj)) {
    if (key.endsWith('Texture') && value && Number.isInteger(value.index)) cb(value);
    else if (typeof value === 'object') textureInfos(value, cb);
  }
}

export function newDocument(source) {
  const json = clone(source.json);
  const blocks = json.bufferViews.map(view => source.bin.subarray(view.byteOffset || 0, (view.byteOffset || 0) + view.byteLength));
  function block(bytes, target) {
    const index = blocks.push(bytes) - 1;
    json.bufferViews.push({buffer:0, byteLength:bytes.byteLength, ...(target ? {target} : {})});
    return index;
  }
  function positions(array, bounds = true) {
    const entry = {componentType:5126, type:'VEC3', count:array.length/3,
      bufferView:block(new Uint8Array(array.buffer,array.byteOffset,array.byteLength),34962)};
    if (bounds) {
      entry.min = [Infinity,Infinity,Infinity]; entry.max = [-Infinity,-Infinity,-Infinity];
      for (let i=0; i<array.length; i++) {
        const c=i%3; entry.min[c]=Math.min(entry.min[c],array[i]); entry.max[c]=Math.max(entry.max[c],array[i]);
      }
    }
    return json.accessors.push(entry)-1;
  }
  return {json, blocks, block, positions};
}

// Imported mesh data use their own index spaces. Only the wearable's meshes and
// skins are transferred; the user's rig, expressions, metadata and physics win.
export function appendWearable(doc, imported) {
  const src = imported.source.json, out = doc.json;
  const offset = {};
  for (const key of ['bufferViews','accessors','images','textures','samplers','materials','meshes','skins']) {
    out[key] ??= []; offset[key]=out[key].length;
  }
  for (const v of src.bufferViews) {
    const start=v.byteOffset||0;
    doc.blocks.push(imported.source.bin.subarray(start,start+v.byteLength));
    out.bufferViews.push({...v,buffer:0});
  }
  for (const a of clone(src.accessors)) {
    if (a.bufferView != null) a.bufferView+=offset.bufferViews;
    if (a.sparse) for (const p of [a.sparse.indices,a.sparse.values]) p.bufferView+=offset.bufferViews;
    out.accessors.push(a);
  }
  out.samplers.push(...clone(src.samplers || []));
  for (const i of clone(src.images || [])) out.images.push({...i,bufferView:i.bufferView+offset.bufferViews});
  for (const t of clone(src.textures || [])) {
    if (t.source != null) t.source+=offset.images;
    if (t.sampler != null) t.sampler+=offset.samplers;
    out.textures.push(t);
  }
  for (const m of clone(src.materials || [])) {
    textureInfos(m, t=>{t.index+=offset.textures;}); out.materials.push(m);
  }
  for (const m of clone(src.meshes)) {
    for (const p of m.primitives) {
      for (const group of [p.attributes,...(p.targets||[])]) for (const key of Object.keys(group)) group[key]+=offset.accessors;
      if (p.indices != null) p.indices+=offset.accessors;
      if (p.material != null) p.material+=offset.materials;
    }
    out.meshes.push(m);
  }
  for (const [i,s] of (src.skins || []).entries()) {
    const skin = {joints:imported.joints[i]};
    if (s.inverseBindMatrices!=null) skin.inverseBindMatrices=s.inverseBindMatrices+offset.accessors;
    out.skins.push(skin);
  }
  const nodeMap=new Map();
  for (const n of imported.roots) {
    const node=clone(src.nodes[n.index]);
    delete node.translation;delete node.rotation;delete node.scale;delete node.children;
    node.matrix=n.matrix; node.mesh+=offset.meshes;
    if (node.skin != null) node.skin+=offset.skins;
    delete node.extensions;
    const index=out.nodes.push(node)-1;
    const children=n.parent==null ? out.scenes[out.scene||0].nodes : (out.nodes[n.parent].children??=[]);
    children.push(index);nodeMap.set(n.index,index);
  }
  out.extensionsUsed=Array.from(new Set([...(out.extensionsUsed||[]),...(src.extensionsUsed||[]).filter(x=>x.startsWith('KHR_materials_')||x==='KHR_texture_transform')]));
  return nodeMap;
}

function compact(doc) {
  const m=doc.json;
  // Relabel a referenced table and remove entries with no live references.
  function table(key,refs) {
    const used=[...new Set(refs.map(([o,k])=>o[k]).filter(v=>v!=null))].sort((a,b)=>a-b);
    const remap=new Map(used.map((old,i)=>[old,i]));
    for (const [o,k] of refs) if (o[k]!=null) o[k]=remap.get(o[k]);
    const old=m[key]||[];m[key]=used.map(i=>old[i]);
    return used;
  }
  const refs=(array,key)=>array.filter(v=>v[key]!=null).map(v=>[v,key]);
  const active=new Set();
  const walk=i=>{if(active.has(i))return;active.add(i);for(const c of m.nodes[i].children||[])walk(c);};
  for(const scene of m.scenes)for(const node of scene.nodes)walk(node);
  for(const [i,n] of m.nodes.entries()) if(!active.has(i)) {delete n.mesh;delete n.skin;}
  table('meshes',refs(m.nodes,'mesh'));table('skins',refs(m.nodes,'skin'));
  const prim=m.meshes.flatMap(mesh=>mesh.primitives);
  repairVertexStreams(doc,prim);
  const matRefs=refs(prim,'material'), activeMats=new Set(matRefs.map(([p,k])=>p[k]));
  for(const list of Object.values(m.extensions?.VRMC_vrm?.expressions||{}))for(const exp of Object.values(list)) {
    for(const type of ['materialColorBinds','textureTransformBinds']) if(exp[type]){
      exp[type]=exp[type].filter(b=>activeMats.has(b.material));
      matRefs.push(...refs(exp[type],'material'));
    }
  }
  table('materials',matRefs);
  const tex=[];
  for(const mat of m.materials) textureInfos(mat,t=>tex.push([t,'index']));
  table('textures',tex);
  const images=refs(m.textures,'source'), meta=m.extensions?.VRMC_vrm?.meta;
  if(meta?.thumbnailImage!=null)images.push([meta,'thumbnailImage']);
  table('images',images);table('samplers',refs(m.textures,'sampler'));
  const accessors=refs(prim,'indices').concat(refs(m.skins,'inverseBindMatrices'));
  for(const p of prim) for(const a of [p.attributes,...(p.targets||[])]) for(const k of Object.keys(a))accessors.push([a,k]);
  for(const animation of m.animations||[]) for(const s of animation.samplers) accessors.push([s,'input'],[s,'output']);
  table('accessors',accessors);
  const views=refs(m.images,'bufferView').concat(refs(m.accessors,'bufferView'));
  for(const a of m.accessors) if(a.sparse) views.push([a.sparse.indices,'bufferView'],[a.sparse.values,'bufferView']);
  const order=table('bufferViews',views);
  let length=0;
  for(const v of m.bufferViews){length=align(length);v.byteOffset=length;length+=v.byteLength;}
  const binary=new Uint8Array(align(length));
  for(const [i,v] of m.bufferViews.entries())binary.set(doc.blocks[order[i]],v.byteOffset);
  m.buffers=[{byteLength:binary.byteLength}];
  for(const key of ['images','textures','samplers','materials','skins']) if(!m[key].length)delete m[key];
  return binary;
}

const widths={5120:1,5121:1,5122:2,5123:2,5125:4,5126:4};
const components={SCALAR:1,VEC2:2,VEC3:3,VEC4:4};
const methods={5120:'getInt8',5121:'getUint8',5122:'getInt16',5123:'getUint16',5125:'getUint32',5126:'getFloat32'};
function repairVertexStreams(doc,primitives){
  const m=doc.json, normalized=new Map(), allocated=new Map();
  function reader(id){
    const a=m.accessors[id],v=m.bufferViews[a.bufferView],bytes=doc.blocks[a.bufferView];
    if(!v||a.sparse)throw Error('Export requires dense skin influences.');
    const dv=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength),n=widths[a.componentType];
    return (i,j)=>dv[methods[a.componentType]]((a.byteOffset||0)+i*(v.byteStride||4*n)+j*n,true)/
      (a.normalized?({5121:255,5123:65535}[a.componentType]||1):1);
  }
  function influenceAttributes(p){
    const ids=p.attributes, ji=ids.JOINTS_0, wi=ids.WEIGHTS_0;
    if(ji==null||wi==null)return;
    const key=ji+','+wi;
    if(!normalized.has(key)){
      const count=m.accessors[ji].count,joint=reader(ji),weight=reader(wi);
      const js=new Uint16Array(count*4),ws=new Float32Array(count*4);
      let changed=false;
      for(let i=0;i<count;i++){
        const offset=4*i;
        let used=0,total=0;
        for(let c=0;c<4;c++){
          const w=weight(i,c),j=joint(i,c);
          if(!Number.isFinite(w)||w<0)throw Error('Invalid skin weight in export.');
          if(!w)continue;
          let found=0;while(found<used&&js[offset+found]!==j)found++;
          if(found===used){js[offset+used]=j;used++;}
          ws[offset+found]+=w;total+=w;
        }
        if(total===0){js[offset]=joint(i,0);ws[offset]=1;total=1;}
        for(let c=0;c<4;c++){
          ws[offset+c]/=total;
          if(js[offset+c]!==joint(i,c)||Math.abs(ws[offset+c]-weight(i,c))>1e-7)changed=true;
        }
      }
      let fixed=[ji,wi];
      if(changed)fixed=[js,ws].map((a,i)=>m.accessors.push({bufferView:doc.block(new Uint8Array(a.buffer),34962),
        componentType:i?5126:5123,count,type:'VEC4'})-1);
      normalized.set(key,fixed);
    }
    [ids.JOINTS_0,ids.WEIGHTS_0]=normalized.get(key);
  }
  function stream(id,target){
    const a=m.accessors[id];
    if(a?.bufferView==null)return;
    const v=m.bufferViews[a.bufferView],width=widths[a.componentType]*components[a.type];
    const stride=target===34962?(v.byteStride||width):0;
    const key=[a.bufferView,target,stride].join('/');
    if(!allocated.has(key)){
      const c={...v,target};
      if(stride&&stride%4===0)c.byteStride=stride;else delete c.byteStride;
      const view=m.bufferViews.push(c)-1;doc.blocks.push(doc.blocks[a.bufferView]);allocated.set(key,view);
    }
    a.bufferView=allocated.get(key);
  }
  for(const p of primitives)influenceAttributes(p);
  const attrs=new Set(),indices=new Set();
  for(const p of primitives){
    if(p.indices!=null)indices.add(p.indices);
    for(const group of [p.attributes,...(p.targets||[])])for(const id of Object.values(group))attrs.add(id);
  }
  for(const i of attrs)stream(i,34962);
  for(const i of indices)stream(i,34963);
  for(const skin of m.skins||[]){
    const accessor=m.accessors[skin.inverseBindMatrices];
    if(accessor?.bufferView!=null){
      const view=m.bufferViews[accessor.bufferView];delete view.target;delete view.byteStride;
    }
  }
}

export function pack(doc, format) {
  const m=doc.json;
  if(format!=='vrm' && format!=='glb')throw Error('Choose VRM or GLB.');
  const vrm=m.extensions?.VRMC_vrm;
  const visibleNode = i=>m.nodes[i]?.mesh != null;
  if(vrm?.firstPerson?.meshAnnotations)vrm.firstPerson.meshAnnotations=vrm.firstPerson.meshAnnotations.filter(v=>visibleNode(v.node));
  if(vrm?.expressions) for(const map of Object.values(vrm.expressions)) for(const expr of Object.values(map)) {
    if(expr.morphTargetBinds) expr.morphTargetBinds=expr.morphTargetBinds.filter(b=>visibleNode(b.node));
  }
  if(format==='glb') {
    if(m.extensions) for(const k of Object.keys(m.extensions))if(k.startsWith('VRMC_'))delete m.extensions[k];
    for(const node of m.nodes)if(node.extensions){
      for(const k of Object.keys(node.extensions))if(k.startsWith('VRMC_'))delete node.extensions[k];
      if(!Object.keys(node.extensions).length)delete node.extensions;
    }
    for(const mat of m.materials) if(mat.extensions?.VRMC_materials_mtoon){
      delete mat.extensions.VRMC_materials_mtoon;
      mat.pbrMetallicRoughness.metallicFactor=0;
    }
    for(const field of ['extensionsUsed','extensionsRequired']) if(m[field])m[field]=m[field].filter(k=>!k.startsWith('VRMC_'));
  }
  const bin=compact(doc);
  const json=new TextEncoder().encode(JSON.stringify(m)), n=align(json.length);
  const ab=new ArrayBuffer(28+n+bin.length), v=new DataView(ab), bytes=new Uint8Array(ab);
  for(const [i,k] of [0x46546c67,2,ab.byteLength,n,JSON_CHUNK].entries())v.setUint32(i*4,k,true);
  bytes.fill(32,20,20+n); bytes.set(json,20);
  v.setUint32(20+n,bin.length,true);v.setUint32(24+n,BIN_CHUNK,true);bytes.set(bin,28+n);
  validateAvatar(unpack(ab),format);
  return ab;
}

export function validateAvatar({json:m,bin},format){
  const valid=(arr,i)=>Number.isInteger(i)&&i>=0&&i<(arr?.length||0);
  function check(ok,msg){if(!ok)throw Error('Model validation: '+msg);}
  check(valid(m.scenes,m.scene||0),'missing scene');
  const nodes=m.nodes,visiting=new Set(),reachable=new Set();
  function visit(i){
    check(valid(nodes,i)&&!visiting.has(i),'invalid scene hierarchy');
    if(reachable.has(i))return;
    visiting.add(i);reachable.add(i);
    for(const c of nodes[i].children||[])visit(c);
    visiting.delete(i);
  }
  for(const n of m.scenes[m.scene||0].nodes)visit(n);
  for(const v of m.bufferViews)check(v.buffer===0&&v.byteLength>0&&(v.byteOffset||0)+v.byteLength<=bin.length,'invalid buffer bounds');
  const size={5120:1,5121:1,5122:2,5123:2,5125:4,5126:4};
  const cols={SCALAR:1,VEC2:2,VEC3:3,VEC4:4,MAT2:4,MAT3:9,MAT4:16};
  for(const a of m.accessors){
    check(a.count>0&&size[a.componentType]&&cols[a.type],'invalid geometry accessor');
    if(a.bufferView!=null){
      const v=m.bufferViews[a.bufferView],unit=size[a.componentType]*cols[a.type];
      check(v&&(a.byteOffset||0)+(a.count-1)*(v.byteStride||unit)+unit<=v.byteLength,'accessor exceeds buffer');
    }
    if(a.sparse) for(const p of [a.sparse.indices,a.sparse.values])check(valid(m.bufferViews,p.bufferView),'broken sparse morph');
  }
  for(const n of nodes) {
    if(n.mesh!=null)check(valid(m.meshes,n.mesh),'missing mesh');
    if(n.skin!=null)check(valid(m.skins,n.skin),'missing skin');
  }
  for(const mesh of m.meshes)for(const p of mesh.primitives){
    const pos=m.accessors[p.attributes.POSITION];check(pos?.type==='VEC3','missing positions');
    for(const a of Object.values(p.attributes))check(m.accessors[a]?.count===pos.count,'incompatible vertex attributes');
    if(p.material!=null)check(valid(m.materials,p.material),'missing material');
    if(p.indices!=null)check(valid(m.accessors,p.indices)&&m.accessors[p.indices].type==='SCALAR','missing triangle indices');
    for(const target of p.targets||[])for(const a of Object.values(target)) check(m.accessors[a]?.count===pos.count,'incompatible morph target');
  }
  for(const skin of m.skins||[]){
    check(skin.joints.length&&skin.joints.every(j=>reachable.has(j)),'detached skin joint');
    if(skin.inverseBindMatrices!=null)check(m.accessors[skin.inverseBindMatrices]?.count===skin.joints.length,'inverse-bind count');
  }
  for(const image of m.images||[])check(valid(m.bufferViews,image.bufferView),'missing texture image');
  if(format!=='vrm')return;
  const vrm=m.extensions?.VRMC_vrm;
  check(vrm?.specVersion==='1.0'&&vrm.meta?.name,'missing VRM 1.0 metadata');
  for(const key of ['hips','spine','head','leftUpperArm','rightUpperArm','leftLowerArm','rightLowerArm','leftHand','rightHand','leftUpperLeg','rightUpperLeg','leftLowerLeg','rightLowerLeg','leftFoot','rightFoot'])
    check(reachable.has(vrm.humanoid?.humanBones?.[key]?.node),'missing humanoid bone '+key);
  for(const list of Object.values(vrm.expressions||{}))for(const e of Object.values(list))for(const b of e.morphTargetBinds||[])
    check(reachable.has(b.node)&&m.meshes[nodes[b.node].mesh]?.primitives.some(p=>p.targets?.[b.index]),'invalid expression bind');
  const physics=m.extensions.VRMC_springBone;
  for(const s of physics?.springs||[]){
    check(s.joints.every(j=>reachable.has(j.node)),'invalid spring joint');
    check((s.colliderGroups||[]).every(i=>valid(physics.colliderGroups,i)),'unresolved spring collider group');
  }
  for(const c of physics?.colliders||[])check(reachable.has(c.node),'detached collider');
}
