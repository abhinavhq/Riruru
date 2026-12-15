import { loadWearable, savedWearables } from './studio/import-wearable.js';
import { appendWearable } from './studio/export-model.js';
import { VRMUtils } from '@pixiv/three-vrm';

export function createOrchidImports(gltf,source) {
  const nodeMap=new Map(),assets=new Map();
  gltf.scene.traverse(object=>{const index=gltf.parser.associations.get(object)?.nodes;if(index!=null)nodeMap.set(index,object);});
  let ticket=0;
  let queue=Promise.resolve();
  function dispose(asset){for(const root of asset.roots){root.object.removeFromParent();VRMUtils.deepDispose(root.object);}}
  async function install(record){
    if(assets.has(record.option))return assets.get(record.option);
    const asset=await loadWearable(record.bytes,record,source.json,gltf.scene,nodeMap);
    assets.set(record.option,asset);return asset;
  }
  return {
    async restore(){
      const failures=[];
      for(const record of await savedWearables()){
        try{await install(record);}catch(error){failures.push(record.label+': '+error.message);}
      }return failures;
    },
    async import(file,slot,bone){
      const current=++ticket;
      if(!file||file.size>32*1024*1024)throw Error('Choose a self-contained wearable GLB under 32 MB.');
      if(!['hair','dress','footwear','accessory'].includes(slot))throw Error('Choose a supported equipment slot.');
      const previous=queue;
      let release;
      queue=new Promise(resolve=>release=resolve);
      await previous;
      try {
      const bytes=await file.arrayBuffer();
      const hash=new Uint8Array(await crypto.subtle.digest('SHA-256',bytes));
      const option='orchid-'+[...hash.subarray(0,12)].map(n=>n.toString(16).padStart(2,'0')).join('')+'-'+slot+'-'+bone;
      const existed=assets.has(option);
      const asset=await install({option,bytes,slot,bone,label:file.name});
      if(current!==ticket){if(!existed){assets.delete(option);dispose(asset);}throw Error('A newer import replaced this request.');}
      try{await savedWearables(asset.config);}catch(error){if(!existed){assets.delete(option);dispose(asset);}throw error;}
      return asset.config;
      } finally { release(); }
    },
    list(){return [...assets.values()].map(a=>a.config);},
    apply(ids=[]){
      const enabled=new Set(ids);
      for(const [id,asset] of assets)for(const root of asset.roots)root.object.visible=enabled.has(id);
    },
    slots(ids=[]){return new Set(ids.map(id=>assets.get(id)?.config.slot).filter(Boolean));},
    validate(ids=[]){
      if(!Array.isArray(ids)||new Set(ids).size!==ids.length||ids.some(id=>typeof id!=='string'||!assets.has(id)))throw Error('Import the look’s compatible wearable files first.');
      const occupied=new Set();
      for(const id of ids){const slot=assets.get(id).config.slot;if(slot==='accessory')continue;
        if(occupied.has(slot))throw Error('Choose one imported item per equipment slot.');occupied.add(slot);
      }
    },
    export(doc,ids=[]){for(const id of ids){const asset=assets.get(id);if(asset)appendWearable(doc,asset);}}
  };
}
