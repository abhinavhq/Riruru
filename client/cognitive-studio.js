/** Explicit, local character identity and approved-memory tools. */
export function mountCognitiveStudio(parent,controller){
  const root=document.createElement('details');root.id='cognitive-studio';
  root.innerHTML=`<summary>Cognitive & Character Studio</summary>
    <button type="button" data-action="refresh">Load character & memories</button>
    <p data-status role="status"></p>
    <details><summary>Fictional identity & privacy</summary><form id="cognitive-settings">
      <p>Preferences describe a fictional character, not real experiences.</p><div data-preferences></div>
      <label>Fictional backstory<textarea name="backstory" maxlength="500"></textarea></label>
      <label><input type="checkbox" name="recognition">Interpret emotional text cues</label>
      <label><input type="checkbox" name="memory_enabled">Retrieve approved memories</label>
      <label><input type="checkbox" name="store_transcripts">Store full conversation transcripts (opt-in)</label>
      <label><input type="checkbox" name="initiative">Allow optional project/topic initiative (also requires check-ins enabled)</label>
      <label><input type="checkbox" name="development_frozen">Freeze character development</label>
      <label>Maximum approved development step<input type="number" name="development_step" min=".005" max=".05" step=".005"></label>
      <button>Save cognitive settings</button></form></details>
    <details><summary>Personality presets & profiles</summary>
      <label>Preset<select data-preset><option>gentle</option><option>witty</option><option>focused</option><option>curious</option></select></label>
      <button type="button" data-action="preset">Apply personality preset</button>
      <label>Profile name<input data-profile-name maxlength="70"></label><button type="button" data-action="profile-save">Save current character profile</button>
      <label>Saved profiles<select data-profiles></select></label><button type="button" data-action="profile-select">Use character profile</button><button type="button" data-action="profile-delete">Delete character profile</button>
    </details>
    <details><summary>Approved memories & plans</summary><p>Only save information you want remembered. Proposed memories are not saved automatically. Plans here are context; use reminder commands for scheduled notifications.</p>
      <form id="cognitive-memory-form">
      <label>Category<select name="category"><option>episodic</option><option>semantic</option><option>relationship</option><option>prospective</option><option>character</option></select></label>
      <label>Subject<input name="subject" maxlength="100" required></label><label>Approved memory<textarea name="content" maxlength="1000" required></textarea></label>
      <label>Importance<input name="importance" type="number" min="0" max="1" step=".1" value=".5"></label>
      <label>Expiry (optional)<input name="expiry" type="datetime-local"></label>
      <label><input type="checkbox" name="replace">Replace conflicting memory for this subject</label><button>Save approved memory</button></form>
      <button type="button" data-action="new-memory">New memory</button><div data-memories></div>
      <h4>Suggested memories awaiting approval</h4><div data-candidates></div>
    </details>
    <details><summary>Character development</summary><p>Changes require your approval and explicit unfreezing. Each trait stays within 0.15 of its initial development baseline.</p>
      <label>Trait<select data-trait></select></label><button type="button" data-action="develop-up">Approve small increase</button><button type="button" data-action="develop-down">Approve small decrease</button>
      <button type="button" data-action="development-reset">Reset approved development</button><pre data-development></pre>
    </details>
    <details><summary>Cognitive diagnostics</summary><p>User emotion estimates and simulated character mood are separate. Reflection is a limited computational check.</p><pre id="cognitive-diagnostics" style="white-space:pre-wrap;overflow-wrap:anywhere"></pre></details>`;
  parent.append(root);
  const status=root.querySelector('[data-status]'),form=root.querySelector('#cognitive-settings'),memoryForm=root.querySelector('#cognitive-memory-form');
  let settings={},selectedId=null;
  async function call(path,body){const response=await fetch(path,body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{});const data=await response.json();if(!response.ok)throw Error(data.error||'Request failed');return data;}
  async function run(action){try{await action();status.textContent='Saved or loaded successfully.';}catch(error){status.textContent=error.message;}}
  function editMemory(row){selectedId=row.id||null;for(const k of ['category','subject','content','importance'])memoryForm.elements[k].value=row[k]??'';memoryForm.elements.expiry.value=row.expires?new Date(row.expires*1000-new Date().getTimezoneOffset()*60000).toISOString().slice(0,16):'';memoryForm.elements.replace.checked=false;}
  async function refresh(){
    const data=await call('/api/cognitive');settings=data.settings;
    const prefs=root.querySelector('[data-preferences]');prefs.replaceChildren();
    for(const [name,value]of Object.entries(settings.preferences)){
      const label=document.createElement('label'),input=document.createElement('textarea');label.textContent=name;input.dataset.preference=name;input.value=value;input.maxLength=500;label.append(input);prefs.append(label);
    }
    for(const key of ['backstory','recognition','memory_enabled','store_transcripts','initiative','development_frozen','development_step']){
      const input=form.elements[key];if(input.type==='checkbox')input.checked=settings[key];else input.value=settings[key];
    }
    const list=root.querySelector('[data-memories]');list.replaceChildren();
    for(const row of data.memories){const card=document.createElement('p');card.textContent=`${row.category} · ${row.subject}: ${row.content} `;
      const edit=document.createElement('button');edit.type='button';edit.textContent='Edit';edit.onclick=()=>editMemory(row);
      const del=document.createElement('button');del.type='button';del.textContent='Delete';del.onclick=()=>run(async()=>{await call('/api/cognitive/memory/delete',{id:row.id});await refresh();});card.append(edit,del);list.append(card);}
    const candidates=root.querySelector('[data-candidates]');candidates.replaceChildren();
    for(const row of data.current.candidates||[]){const b=document.createElement('button');b.textContent='Review suggestion: '+row.subject;b.type='button';b.onclick=()=>editMemory(row);candidates.append(b);}
    const profiles=root.querySelector('[data-profiles]');profiles.replaceChildren();for(const p of data.profiles)profiles.add(new Option(p.name,p.name));
    root.querySelector('[data-development]').textContent=JSON.stringify(data.development,null,2);
    root.querySelector('#cognitive-diagnostics').textContent=JSON.stringify(data.current,null,2);
  }
  for(const trait of Object.keys(controller.options.traits))root.querySelector('[data-trait]').add(new Option(trait,trait));
  async function syncBehavior(){const state=await call('/api/state');dispatchEvent(new CustomEvent('riruru:behavior-settings',{detail:state.settings.behavior}));}
  const handlers={refresh,
    'new-memory':()=>{selectedId=null;memoryForm.reset();},
    preset:async()=>{await call('/api/cognitive/profile',{action:'preset',name:root.querySelector('[data-preset]').value});await syncBehavior();},
    'profile-save':async()=>{await call('/api/settings',{behavior:controller.options});await call('/api/cognitive/profile',{action:'save',name:root.querySelector('[data-profile-name]').value});await refresh();},
    'profile-select':async()=>{await call('/api/cognitive/profile',{action:'select',name:root.querySelector('[data-profiles]').value});await syncBehavior();await refresh();},
    'profile-delete':async()=>{await call('/api/cognitive/profile',{action:'delete',name:root.querySelector('[data-profiles]').value});await refresh();},
    'develop-up':()=>develop(1),'develop-down':()=>develop(-1),
    'development-reset':async()=>{await call('/api/cognitive/development',{action:'reset'});await syncBehavior();await refresh();},
  };
  async function develop(direction){await call('/api/cognitive/development',{action:'apply',trait:root.querySelector('[data-trait]').value,direction});await syncBehavior();await refresh();}
  for(const button of root.querySelectorAll('[data-action]'))button.onclick=()=>run(handlers[button.dataset.action]);
  form.onsubmit=e=>{e.preventDefault();void run(async()=>{
    const next={...settings,preferences:{...settings.preferences}};
    for(const input of root.querySelectorAll('[data-preference]'))next.preferences[input.dataset.preference]=input.value;
    for(const key of ['backstory','recognition','memory_enabled','store_transcripts','initiative','development_frozen','development_step']){const i=form.elements[key];next[key]=i.type==='checkbox'?i.checked:i.type==='number'?Number(i.value):i.value;}
    await call('/api/settings',{cognitive:next});await refresh();
  });};
  memoryForm.onsubmit=e=>{e.preventDefault();void run(async()=>{
    const data=Object.fromEntries(new FormData(memoryForm));data.importance=Number(data.importance);data.replace=memoryForm.elements.replace.checked;
    data.expires=data.expiry?new Date(data.expiry).getTime()/1000:null;delete data.expiry;
    if(selectedId)data.id=selectedId;
    await call('/api/cognitive/memory/save',data);await refresh();
  });};
  let loaded=false;
  root.addEventListener('toggle',()=>{if(root.open&&!loaded){loaded=true;void run(refresh);}});
  addEventListener('riruru:hud',({detail})=>{if(root.open)root.querySelector('#cognitive-diagnostics').textContent=JSON.stringify(detail.companion?.cognitive||{},null,2);});
}
