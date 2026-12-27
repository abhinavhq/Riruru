/** Category navigation and versioned named looks for the existing Orchid editor. */
import {createCharacterCard, parseCharacterCard} from './character-card.js';
export function buildWorkspace({panel,body,status,select,source,vrm,settings,stage,world,getLook,setLook,refresh,assets,importAsset}) {
  const style=document.createElement('style');
  style.textContent=`
    #orchid-nav[hidden],#orchid-studio[hidden]{display:none!important}
    #orchid-studio [hidden]{display:none!important}
    #orchid-studio{top:90px!important;max-height:78vh!important;border-color:#62506f!important}
    #orchid-studio input,#orchid-studio select,#orchid-studio button{font:inherit;min-width:0}
    #orchid-nav{position:fixed;left:12px;top:100px;z-index:55;width:125px;max-height:65vh;overflow:auto;display:grid;gap:6px}
    #orchid-nav button{padding:9px;text-align:left;border:1px solid #62506f;border-radius:7px;background:#251f2c;color:#eaddeb}
    #orchid-nav button[aria-current=true]{background:#63405c}
    #orchid-studio .orchid-grid{display:grid;grid-template-columns:1fr 1fr;gap:7px}
    #orchid-studio .orchid-card{padding:10px;border-radius:8px;border:1px solid #72536b;background:#332735;color:#f4deee;text-align:left;overflow-wrap:anywhere}
    @media(max-width:900px), (max-height:600px){
      #orchid-nav{top:102px;left:8px;right:8px;width:auto;height:42px;max-height:none;display:flex;gap:5px;overflow-x:auto;overflow-y:hidden;scrollbar-width:thin}
      #orchid-nav button{flex:0 0 auto;white-space:nowrap;padding:6px 10px}
      #orchid-studio{top:auto!important;left:0!important;right:0!important;bottom:52px!important;width:auto!important;max-height:36dvh!important;box-sizing:border-box;border-radius:14px 14px 0 0!important}
      #orchid-studio:not([open]){padding:7px 12px!important;max-height:none!important}
      body:has(#orchid-studio:not([open])) #start{left:auto;right:12px;bottom:62px;transform:none;font-size:15px}
      #classic-motion-bar{left:0!important;right:0!important;bottom:0!important;max-width:none!important;flex-wrap:nowrap!important;overflow-x:auto;padding:5px;background:#201b26e8;box-sizing:border-box}
      #classic-motion-bar button{flex:0 0 auto;white-space:nowrap}
      #classic-companion-dock{top:55px!important;right:8px!important;width:min(220px,60vw)!important;max-height:60dvh!important;box-sizing:border-box}
      #behavior-studio{left:8px!important;bottom:calc(36dvh + 65px)!important;width:min(290px,calc(100vw - 16px))!important}
      body:has(#orchid-studio:not([open])) #behavior-studio{bottom:105px!important;width:max-content!important;max-width:calc(100vw - 16px)!important}
      #start{bottom:calc(36dvh + 70px);z-index:65}
    }
    @media(max-width:480px){
      #classic-motion-bar{flex-wrap:wrap!important;overflow-x:hidden!important;justify-content:center;gap:4px;padding:4px 6px}
      #classic-motion-bar button{padding:5px 7px!important;font-size:12px}
      #orchid-studio{bottom:76px!important;max-height:calc(36dvh - 24px)!important}
      body:has(#orchid-studio:not([open])) #start{bottom:86px}
    }
  `;document.head.append(style);
  // In a compact window, show the character first and keep editing one tap away.
  if (matchMedia('(max-width:900px), (max-height:600px)').matches) panel.open=false;
  panel.querySelector('summary').textContent='Riruru Studio';
  const search=document.createElement('input');search.placeholder='Find a material or part';search.type='search';body.prepend(search);
  const grid=document.createElement('div');grid.className='orchid-grid';body.insertBefore(grid,select);
  const extras=document.createElement('section');extras.style.cssText='display:grid;gap:10px';body.insertBefore(extras,grid);
  const originalControls=[...body.children].filter(n=>![search,grid,extras].includes(n));
  const options=[...select.options].map(o=>({id:o.value,label:o.textContent,raw:source.json.materials[Number(o.value)]?.name||''}));
  let category='Character';
  function group(option){
    const name=option.raw;
    if(/Hair_Accs|glasses|ornament|rose|hairpin|umou|sha|chintama/i.test(name))return 'Accessories';
    if(/Hair|17\._|18\._sph/i.test(name))return 'Hair';
    if(/Eye|Iris|shirome|matsuge|\.me\b/i.test(name))return 'Eyes';
    if(/Face|Skin|hada|Body/i.test(name))return 'Body';
    if(/Shoes/i.test(name))return 'Footwear';
    return 'Wardrobe';
  }
  function action(label,fn,target=extras){
    const button=document.createElement('button');button.textContent=label;button.className='orchid-card';
    button.onclick=()=>Promise.resolve().then(fn).catch(e=>status.textContent=e.message);target.append(button);return button;
  }
  function changeStage(value){
    if(value.motion)dispatchEvent(new CustomEvent('riruru:manual-motion',{detail:{motion:value.motion}}));
    Object.assign(settings,value);stage.apply(settings);
  }
  function render(){
    extras.replaceChildren();grid.replaceChildren();
    const editing=['Character','Body','Hair','Eyes','Wardrobe','Footwear','Accessories','Face','Makeup'].includes(category);
    for(const control of originalControls)control.hidden=!editing;
    search.hidden=grid.hidden=select.hidden=!editing;
    if(editing){
      const query=search.value.toLowerCase();
      const matches=options.filter(o=>(category==='Character'||group(o)===category||['Face','Makeup'].includes(category)&&/men|mayu|kouzetsu|Skin/i.test(o.raw))&&(o.label.toLowerCase().includes(query)||o.raw.toLowerCase().includes(query)));
      if(matches.length&&!matches.some(o=>o.id===select.value)){select.value=matches[0].id;refresh();}
      for(const option of matches){
        const button=action('Edit '+option.label,()=>{select.value=option.id;refresh();},grid);
        button.style.borderLeft='6px solid '+(getLook().materials[option.id]?.color||'#866078');
      }
      if(!matches.length)extras.textContent='No matching parts are present in this model.';
      if(['Face','Makeup'].includes(category)) {
        const text=document.createElement('p');text.textContent='This model currently supports material editing. Detailed facial morphs and painted makeup require compatible morph targets or UV textures.';extras.append(text);
      }
    }
    if(category==='Wardrobe'){
      for(const [id,label] of [['orchid','Crimson Orchid gothic outfit'],['formal','Crimson Orchid formal dress']]){
        const button=action(label,()=>{const look=getLook();look.outfit=id;setLook(look);status.textContent='Wearing '+label;render();});
        button.setAttribute('aria-pressed',String((getLook().outfit??'orchid')===id));
      }
    }
    if(category==='Accessories'){
      for(const [id,label] of [['locket','Silver heart locket'],['earrings','Garnet earrings'],['rings','Silver signet ring'],['glasses','Round glasses'],['rose','Rose headpiece'],['ornament','Orchid hair ornament']]){
        const equipped=getLook().accessories?.[id]??!['locket','earrings','rings'].includes(id);
        action((equipped?'Remove ':'Wear ')+label,()=>{const look=getLook();look.accessories={...look.accessories,[id]:!equipped};setLook(look);render();});
      }
    }
    if(category==='Hair'){
      for(const [id,label] of [['original','Original Orchid hair'],['bob','Silver bob']])action(label,()=>{const look=getLook();look.hairstyle=id;setLook(look);status.textContent='Equipped '+label;});
      for(const [label,color] of [['Wine red','#852940'],['Silver white','#e3dfe8'],['Jet black','#18151e']])action(label,()=>{
        const look=getLook();
        for(const option of options.filter(o=>group(o)==='Hair'))look.materials[option.id]={...look.materials[option.id],color};
        setLook(look);
      });
    }
    if(category==='Footwear'){
      for(const [id,label] of [['original','Outfit footwear'],['sneakers','Canvas sneakers']])action(label,()=>{const look=getLook();look.footwear=id;setLook(look);status.textContent='Equipped '+label;});
    }
    if(category==='Eyes'){
      for(const side of ['Left','Right']){
        const option=options.find(o=>o.label.includes('Riruru '+side+' Iris'));
        if(!option)continue;
        const row=document.createElement('label');row.textContent=side+' iris';
        const color=document.createElement('input');color.type='color';color.value=getLook().materials[option.id]?.color||'#a16bdb';
        color.onchange=()=>{const look=getLook();look.materials[option.id]={...look.materials[option.id],color:color.value};setLook(look);};row.append(color);extras.append(row);
      }
    }
    if(category==='Expressions'){
      for(const [label,emotion] of [['Neutral','neutral'],['Happy','happiness'],['Excited','excitement'],['Shy','shyness'],['Sad','sadness'],['Angry','anger'],['Surprised','surprise'],['Curious','curiosity'],['Sleepy','sleepiness']])action(label,()=>changeStage({emotion}));
    }
    if(category==='Animations'){
      for(const motion of ['idle','walk','sit'])action(motion,()=>changeStage({motion}));
      const text=document.createElement('p');text.textContent='Additional animation clips need compatible retargeted assets.';extras.append(text);
    }
    if(category==='Environment'){
      const room=document.createElement('input');room.type='file';room.accept='.glb,model/gltf-binary';room.setAttribute('aria-label','Import static room GLB');
      room.onchange=async()=>{
        const file=room.files?.[0];if(!file)return;
        room.disabled=true;status.textContent='Loading room geometry…';
        try{const loaded=await world.importRoom(file);status.textContent=`Loaded ${loaded.name}: ${loaded.meshes} meshes.`;}
        catch(error){status.textContent=error.message;}
        finally{room.disabled=false;room.value='';}
      };
      extras.append(document.createTextNode('Static room GLB, up to 32 MB. Furniture interaction and navigation are not available yet.'),room);
      action('Clear imported room',()=>{world.clear();status.textContent='Imported room cleared.';});
      action('Save current room on this browser',async()=>{const saved=await world.saveRoom();status.textContent=`Saved ${saved.name} in this browser.`;});
      action('Restore saved room',async()=>{const loaded=await world.restoreRoom();status.textContent=`Restored ${loaded.name}.`;});
      action('Forget saved room',async()=>{await world.forgetRoom();status.textContent='Saved room deleted from this browser.';});
      for(const lighting of ['studio','moonlight','warm','neutral','sunset','neon','overcast','candlelight'])action(lighting,()=>changeStage({lighting}));
      const color=document.createElement('input');color.type='color';color.value=settings.background; color.oninput=()=>changeStage({background:color.value});extras.append(color);
      for(const quality of ['low','medium','high','ultra'])action(quality+' resolution',()=>changeStage({quality}));
      action('Fullscreen',()=>document.documentElement.requestFullscreen());
      action('Screenshot',()=>dispatchEvent(new Event('riruru:screenshot')));
    }
    if(category==='Saved Looks')renderLibrary();
    if(category==='Asset Library'){
      const slot=document.createElement('select');
      for(const id of ['accessory','hair','dress','footwear'])slot.add(new Option(id,id));
      const bone=document.createElement('select');
      for(const id of Object.keys(vrm.humanoid.humanBones))bone.add(new Option(id,id));
      bone.value='head';
      const file=document.createElement('input');file.type='file';file.accept='.glb';
      const instructions=document.createElement('p');instructions.textContent='Import a wardrobe-only GLB fitted to the exported Orchid rig in metres. Rigid accessories use the selected bone’s local coordinates.';
      extras.append(instructions,slot,bone,file);
      file.onchange=async()=>{
        if(!file.files[0])return;
        file.disabled=true;status.textContent='Checking and fitting wearable…';
        try{const asset=await importAsset(file.files[0],slot.value,bone.value);status.textContent='Equipped '+asset.label;render();}
        catch(error){status.textContent=error.message;}
        finally{file.disabled=false;}
      };
      for(const asset of assets()){
        const enabled=(getLook().imports||[]).includes(asset.option);
        action((enabled?'Remove ':'Equip ')+asset.label,()=>{
          const look=getLook();
          if(enabled)look.imports=(look.imports||[]).filter(id=>id!==asset.option);
          else{
            look.imports=(look.imports||[]).filter(id=>asset.slot==='accessory'||assets().find(a=>a.option===id)?.slot!==asset.slot);
            look.imports.push(asset.option);
          }
          setLook(look);render();
        });
      }

      const inventory={materials:source.json.materials.map(m=>m.name),meshes:source.json.meshes.map(m=>m.name),bones:Object.keys(vrm.humanoid.humanBones),
        expressions:Object.keys(vrm.expressionManager.expressionMap),version:vrm.meta.metaVersion};
      const pre=document.createElement('pre');pre.style.cssText='white-space:pre-wrap;overflow-wrap:anywhere';pre.textContent=JSON.stringify(inventory,null,2);extras.append(pre);
    }
    if(category==='Voice')action('Open companion voice controls',()=>{document.querySelector('#companion-controls')?.closest('details')?.setAttribute('open','');});
  }
  const libraryKey='riruru.orchid.looks.v1';
  const read=()=>JSON.parse(localStorage.getItem(libraryKey)||'[]');
  const write=rows=>localStorage.setItem(libraryKey,JSON.stringify(rows));
  function renderLibrary(){
    const name=document.createElement('input');name.placeholder='Name this look';name.maxLength=70;extras.append(name);
    action('Save current look',()=>{
      if(!name.value.trim())throw Error('Enter a name.');
      let thumbnail='';dispatchEvent(new CustomEvent('riruru:thumbnail',{detail:value=>thumbnail=value}));
      const rows=read();rows.push({id:crypto.randomUUID(),name:name.value.trim(),version:1,look:getLook(),favorite:false,thumbnail});
      write(rows);render();
    });
    action('Export appearance card',()=>{
      const card=createCharacterCard(name.value||'Riruru',getLook());
      const blob=new Blob([JSON.stringify(card,null,2)],{type:'application/json'});
      const url=URL.createObjectURL(blob),link=document.createElement('a');
      link.href=url;link.download='riruru-character-card.json';link.click();
      setTimeout(()=>URL.revokeObjectURL(url),1000);
      status.textContent='Appearance card exported. It contains no memories or credentials.';
    });
    const importLabel=document.createElement('label');importLabel.textContent='Import appearance card';
    const importInput=document.createElement('input');importInput.type='file';importInput.accept='.json,application/json';importInput.setAttribute('aria-label','Import appearance card');
    importLabel.append(importInput);extras.append(importLabel);
    importInput.onchange=async()=>{
      const file=importInput.files?.[0];if(!file)return;
      try{
        if(file.size>20000)throw Error('Choose a card under 20 KB.');
        const card=parseCharacterCard(JSON.parse(await file.text()));
        setLook(card.appearance);
        status.textContent='Applied '+card.name+' appearance. Review it before saving.';
      }catch(error){status.textContent=error.message;}
      finally{importInput.value='';}
    };
    for(const row of read()){
      const card=document.createElement('div');card.className='orchid-grid';extras.append(card);
      if(row.thumbnail){const image=document.createElement('img');image.src=row.thumbnail;image.alt=row.name;image.style.cssText='width:100%;max-height:150px;object-fit:contain';card.append(image);}
      action(row.name,()=>setLook(row.look),card);
      const rename=document.createElement('input');rename.value=row.name;rename.maxLength=70;rename.setAttribute('aria-label','Rename '+row.name);card.append(rename);
      action('Rename',()=>{if(!rename.value.trim())throw Error('Enter a name.');write(read().map(r=>r.id===row.id?{...r,name:rename.value.trim()}:r));render();},card);
      action(row.favorite?'★ Favorite':'☆ Favorite',()=>{write(read().map(r=>r.id===row.id?{...r,favorite:!r.favorite}:r));render();},card);
      action('Duplicate',()=>{const rows=read();rows.push({...row,id:crypto.randomUUID(),name:row.name+' copy'});write(rows);render();},card);
      action('Delete',()=>{write(read().filter(r=>r.id!==row.id));render();},card);
    }
  }
  search.oninput=render;
  const nav=document.createElement('nav');nav.id='orchid-nav';nav.setAttribute('aria-label','Studio categories');document.body.append(nav);
  for(const name of ['Character','Face','Eyes','Hair','Body','Makeup','Wardrobe','Footwear','Accessories','Expressions','Animations','Voice','Environment','Saved Looks','Asset Library']){
    const button=action(name,()=>{
      category=name;search.value='';for(const b of nav.children)b.setAttribute('aria-current',String(b===button));
      changeStage({view:['Face','Eyes','Makeup'].includes(name)?'portrait':name==='Hair'?'hair':'full'});render();
    },nav);
  }
  const toolbar=document.createElement('div');panel.append(toolbar);
  const companion=document.querySelector('#companion-controls')?.closest('details');
  const syncNavigation=()=>{nav.hidden=!panel.open||Boolean(companion?.open);};
  panel.addEventListener('toggle',syncNavigation);
  if(companion)companion.addEventListener('toggle',()=>{
    panel.hidden=companion.open;
    syncNavigation();
  });
  syncNavigation();
  action('Return to companion',()=>{
    if(companion)companion.open=true;
    else status.textContent='Companion controls are unavailable.';
  },toolbar);
  render();
}
