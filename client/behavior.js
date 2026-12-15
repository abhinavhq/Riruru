import { VRMExpression, VRMExpressionMorphTargetBind } from '@pixiv/three-vrm';
import { mountCognitiveStudio } from './cognitive-studio.js';
import { captureSession } from './capture-session.js';
// Capability-filtered expression blends; these are variations, not invented morph targets.
export const expressionLibrary = {
  neutral:{},gentle_smile:{happy:.25},happy_smile:{happy:.6},bright_smile:{happy:.85},
  closed_eye_smile:{happy:.65,blink:.8},shy_smile:{happy:.3,sad:.12},playful_grin:{happy:.6,relaxed:.12},
  affectionate:{happy:.35,relaxed:.3},excited:{happy:.6,surprised:.25},proud:{happy:.4,relaxed:.08},
  relieved:{relaxed:.55,happy:.16},laughing:{happy:.8,blink:.45},giggling:{happy:.55,blink:.25},
  smirking:{happy:.22,angry:.08},winking:{happy:.3,blinkLeft:.9},pleasant_surprise:{happy:.3,surprised:.4},
  sad:{sad:.6},disappointed:{sad:.4,relaxed:.18},concerned:{sad:.25,surprised:.12},
  worried:{sad:.35,surprised:.2},frustrated:{angry:.4,sad:.12},annoyed:{angry:.3,relaxed:.15},
  angry:{angry:.65},confused:{surprised:.2,sad:.15},nervous:{sad:.2,surprised:.25},
  fearful:{surprised:.5,sad:.2},embarrassed:{happy:.2,sad:.23},pouting:{angry:.15,sad:.25},
  uncertain:{sad:.12,surprised:.15},tired:{relaxed:.65,sad:.1},uncomfortable:{sad:.2,angry:.12},
  relaxed:{relaxed:.4},curious:{happy:.1,surprised:.2},thoughtful:{relaxed:.15,sad:.06},
  focused:{angry:.06,relaxed:.07},listening:{happy:.08,relaxed:.05},thinking:{relaxed:.2,surprised:.08},
  daydreaming:{relaxed:.4,happy:.08},sleepy:{relaxed:.8},bored:{relaxed:.5,sad:.05},
  distracted:{surprised:.1,relaxed:.25},serious:{angry:.12},confident:{happy:.2,angry:.04},
  skeptical:{angry:.17,surprised:.08},questioning:{surprised:.28},
  subtle_brow_raise:{browRaise:.12},subtle_furrow:{browFurrow:.1},mouth_corner_lift:{mouthCornerLift:.1},
  lip_press:{lipPress:.1},soft_narrowing:{relaxed:.12},relaxed_lids:{relaxed:.22},
  brief_widening:{surprised:.18},soft_cheeks:{happy:.15,relaxed:.05},
  hopeful:{happy:.25,surprised:.06},calm:{relaxed:.3,happy:.05},
};
export const behaviorDefaults = {
  intensity:.65,transition:5,responsiveness:.65,persistence:90,blink:1,eye_contact:.8,
  gesture_frequency:.6,gesture_intensity:.6,idle:.6,breathing:.6,lip_sensitivity:1,jaw:.8,voice:.6,micro:.35,
  acoustic:false,emotional_memory:false,dnd:false,quiet_start:22,quiet_end:8,checkin_minutes:30,quality:'lightweight',baseline:'calm',
  traits:{cuteness:.55,playfulness:.55,humor:.5,shyness:.25,confidence:.65,curiosity:.7,warmth:.8,formality:.25,
    expressiveness:.65,talkativeness:.4,seriousness:.4,proactivity:.15,emotional_sensitivity:.7,energy:.55,creativity:.6,
    openness:.7,conscientiousness:.7,extraversion:.5,agreeableness:.7,emotional_reactivity:.4,empathy:.8,sarcasm:.15},
};
const clamp=(n,a=0,b=1)=>Math.max(a,Math.min(b,n));
export function createBehavior(vrm,presets){
  // The Orchid face has an authored surprise morph, but its VRM0 preset group
  // is absent. Bind that existing geometry non-destructively; never fabricate it.
  for(const [key,label]of Object.entries({surprised:'びっくり',browRaise:'上',browFurrow:'真面目',mouthCornerLift:'口角上げ',lipPress:'ん'})){
    if(vrm.expressionManager.getExpression(key)?.binds.length)continue;
    const expression=vrm.expressionManager.getExpression(key)||new VRMExpression(key);
    vrm.scene.traverse(mesh=>{for(const[name,index]of Object.entries(mesh.morphTargetDictionary||{})){
      if(name===label||name.endsWith('.'+label))expression.addBind(new VRMExpressionMorphTargetBind({primitives:[mesh],index,weight:1}));
    }});
    if(expression.binds.length&&!vrm.expressionManager.getExpression(key))vrm.expressionManager.registerExpression(expression);
  }
  let options=structuredClone(behaviorDefaults),backend={},preview=null,gesture=null,revision=-1;
  const supported=new Set(vrm.expressionManager.expressions.filter(e=>e.binds.length).map(e=>e.expressionName));
  const catalog=Object.fromEntries(Object.entries(expressionLibrary).filter(([,weights])=>Object.keys(weights).every(k=>supported.has(k))));
  let age=0,previewUntil=0,presenceUntil=0,gazeUntil=0;
  function configure(value){
    if(!value||typeof value!=='object')throw Error('Use behavior settings.');
    const next={...options,...value,traits:{...options.traits,...value.traits}};
    for(const [k,v] of Object.entries(next)){
      if(!(k in behaviorDefaults))throw Error('Unknown behavior setting: '+k);
      if(k==='traits'){for(const [name,n]of Object.entries(v))if(!(name in behaviorDefaults.traits)||!Number.isFinite(n)||n<0||n>1)throw Error('Invalid personality trait.');}
      else if(typeof behaviorDefaults[k]==='number'){
        const bounds={transition:[.5,15],persistence:[5,600],blink:[.2,3],lip_sensitivity:[.25,2],quiet_start:[0,23],quiet_end:[0,23],checkin_minutes:[5,180]}[k]||[0,1];
        if(!Number.isFinite(v)||v<bounds[0]||v>bounds[1])throw Error('Invalid '+k);
      }else if(typeof behaviorDefaults[k]==='boolean'&&typeof v!=='boolean')throw Error('Invalid '+k);
      else if(k==='quality'&&!['lightweight','balanced','high'].includes(v))throw Error('Invalid quality');
      else if(k==='baseline'&&!['neutral','calm','joy'].includes(v))throw Error('Invalid baseline mood');
    }
    options=next;return structuredClone(options);
  }
  return {
    supported:[...supported],catalog,
    configure,
    get options(){return options;},
    ingest(value){
      if(!value)return;
      backend=value;
      if(value.options)configure(value.options);
      if(value.revision!==revision){revision=value.revision;gazeUntil=age+6;const g=value.instruction?.gesture;if(g&&g!=='none')gesture={name:g,until:age+2.4};}
    },
    preview(name){if(!(name in catalog))throw Error('This expression is not supported by this model.');preview=name;previewUntil=age+8;},
    gesture(name){if(!['none','nod','shake','wave','shrug','think','celebrate'].includes(name))throw Error('Unsupported gesture.');gesture={name,until:age+2.4};},
    auto(){preview=null;gesture=null;},
    presence(){presenceUntil=age+3;},
    frame(dt){
      age+=dt;
      if(age>previewUntil)preview=null;
      if(gesture&&age>gesture.until)gesture=null;
      const face={};
      if(preview!==null)Object.assign(face,catalog[preview]);
      else for(const[name,weight]of Object.entries(backend.mood||{}))for(const[key,value]of Object.entries(presets[name]?.[0]||{}))face[key]=(face[key]||0)+value*weight;
      if(preview===null&&age<gazeUntil)for(const[key,value]of Object.entries(backend.instruction?.face||{})){
        if(supported.has(key)&&Number.isFinite(value))face[key]=clamp(value,0,.85);
      }
      const traits=options.traits;
      const posture=Array(5).fill(0);
      for(const[name,weight]of Object.entries(backend.mood||{}))for(let i=0;i<5;i++)posture[i]+=(presets[name]?.[i+1]||0)*weight;
      const gain=options.intensity*(.35+traits.expressiveness)*(.7+traits.emotional_sensitivity*.3);
      for(const key of Object.keys(face))face[key]=clamp(face[key]*gain,0,.85);
      return {face,posture,manual:preview!==null,hasFace:preview!==null||Object.keys(face).length>0,gesture:gesture?.name||'none',
        gestureAge:gesture?2.4-(gesture.until-age):0,options,traits,gaze:age<presenceUntil||age>gazeUntil?'user':backend.instruction?.gaze||'user'};
    },
    diagnostics:()=>({supported:[...supported],variations:Object.keys(catalog),preview,gesture:gesture?.name||'none',
      simulated:true,backend,options:structuredClone(options),missing:['Validated F/V and tongue-contact visemes','Nose motion','Isolated cheek controls','Asymmetric mouth corners']})
  };
}

export function mountBehaviorStudio(controller,performance,speech,stage,setStage){
  const panel=document.createElement('details');panel.id='behavior-studio';
  panel.innerHTML='<summary>Cognitive & Emotion Studio</summary><div class="behavior-content"><p>Simulated character emotions. Interpretations are uncertain cues, not facts.</p><div id="behavior-controls"></div><p id="behavior-result" role="status"></p></div>';
  const css=document.createElement('style');css.textContent=`#behavior-studio{position:fixed;left:12px;bottom:70px;z-index:101;background:#211c25;color:#f3dce6;border:1px solid #875066;border-radius:10px;font:13px system-ui;width:min(340px,calc(100vw - 24px))}#behavior-studio summary{cursor:pointer;padding:12px}.behavior-content{padding:12px;max-height:65vh;overflow:auto}#behavior-studio label{display:block;margin:10px 0}#behavior-studio select,#behavior-studio input:not([type=checkbox]),#behavior-studio textarea{width:100%;box-sizing:border-box}#behavior-studio button{background:#552b40;color:#fff;border:1px solid #9b667d;border-radius:5px;padding:7px;margin:4px}#behavior-diagnostics{white-space:pre-wrap;overflow-wrap:anywhere;font-size:11px}#awareness-video{width:100%;max-height:170px}`;
  document.head.append(css);document.body.append(panel);
  const controls=panel.querySelector('#behavior-controls'),result=panel.querySelector('#behavior-result');
  function section(title){const d=document.createElement('details');const s=document.createElement('summary');s.textContent=title;d.append(s);controls.append(d);return d;}
  async function call(path,body){const r=await fetch(path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});const data=await r.json();if(!r.ok)throw Error(data.error||'Request failed');return data;}
  function button(parent,label,action){const b=document.createElement('button');b.type='button';b.textContent=label;b.onclick=async()=>{try{await action();result.textContent=label+' applied.';}catch(e){result.textContent=e.message;}};parent.append(b);return b;}
  const inputs=new Map();
  mountCognitiveStudio(controls,controller);
  function slider(parent,key,label,min=0,max=1,step=.05,trait=false){
    const l=document.createElement('label'),input=document.createElement('input'),out=document.createElement('output');
    l.textContent=label+' ';input.type='range';input.min=min;input.max=max;input.step=step;
    input.value=trait?controller.options.traits[key]:controller.options[key];out.value=input.value;
    input.setAttribute('aria-label',label);l.append(out,input);parent.append(l);inputs.set((trait?'traits.':'')+key,{input,out});
    input.oninput=()=>{const value=Number(input.value);out.value=value;controller.configure(trait?{traits:{[key]:value}}:{[key]:value});applyQuality();};
  }
  function toggle(parent,key,label){const l=document.createElement('label'),i=document.createElement('input');i.type='checkbox';i.checked=controller.options[key];l.append(i,document.createTextNode(label));parent.append(l);inputs.set(key,{input:i});i.onchange=()=>controller.configure({[key]:i.checked});}
  function applyQuality(){setStage({quality:{lightweight:'low',balanced:'medium',high:'high'}[controller.options.quality]});}
  const emotion=section('Emotional Intelligence & Mood');
  const baseline=document.createElement('select');baseline.setAttribute('aria-label','Baseline mood');for(const name of ['calm','neutral','joy'])baseline.add(new Option(name,name));emotion.append(baseline);baseline.onchange=()=>controller.configure({baseline:baseline.value});
  slider(emotion,'responsiveness','Emotional responsiveness');slider(emotion,'persistence','Mood persistence (seconds)',5,600,5);
  const personality=section('Personality');for(const key of Object.keys(behaviorDefaults.traits))slider(personality,key,key.replaceAll('_',' '),0,1,.05,true);
  const face=section('Facial Expressions & Micro-Expressions'),select=document.createElement('select');select.id='behavior-expression';
  for(const name of Object.keys(controller.catalog))select.add(new Option(name.replaceAll('_',' '),name));face.append(select);
  button(face,'Preview expression',()=>controller.preview(select.value));button(face,'Return to automatic',()=>{controller.auto();setStage({emotion:'auto'});});
  slider(face,'intensity','Expression intensity');slider(face,'transition','Transition speed',.5,15,.5);slider(face,'micro','Micro-expression intensity');
  const eye=section('Eye Behavior');slider(eye,'blink','Blink frequency',.2,3,.1);slider(eye,'eye_contact','Eye contact intensity');
  const body=section('Body Language & Listening');
  slider(body,'gesture_frequency','Gesture frequency');slider(body,'gesture_intensity','Gesture intensity');
  for(const g of ['nod','shake','wave','shrug','think','celebrate'])button(body,g,()=>controller.gesture(g));
  for(const state of ['idle','listening','understanding','thinking','responding','interrupted','reflecting','focused','relaxed','resting'])button(body,state,()=>performance.state(state));
  button(body,'Automatic conversation state',()=>performance.state(null));
  const lips=section('Lip Synchronization & Voice');
  slider(lips,'lip_sensitivity','Lip-sync sensitivity',.25,2,.05);slider(lips,'jaw','Jaw movement strength');slider(lips,'voice','Voice expressiveness');
  const text=document.createElement('textarea');text.id='behavior-speech-text';text.value='Maybe blue violets will bloom beautifully in the morning.';text.maxLength=500;lips.append(text);
  button(lips,'Speak test text',()=>call('/api/announce',{text:text.value}));
  button(lips,'Stop speech',()=>{speech.stop();return call('/api/interrupt',{});});
  const idle=section('Idle Behavior & Performance');slider(idle,'idle','Idle movement intensity');slider(idle,'breathing','Breathing intensity');
  const quality=document.createElement('select');quality.setAttribute('aria-label','Behavior performance mode');for(const q of ['lightweight','balanced','high'])quality.add(new Option(q,q));idle.append(quality);quality.onchange=()=>{controller.configure({quality:quality.value});applyQuality();};
  toggle(idle,'dnd','Do not disturb');slider(idle,'quiet_start','Quiet hours start',0,23,1);slider(idle,'quiet_end','Quiet hours end',0,23,1);slider(idle,'checkin_minutes','Check-in interval (minutes)',5,180,5);
  const memory=section('Emotional Memory');toggle(memory,'emotional_memory','Save inferred cue summaries locally for 24 hours (opt-in)');
  const memories=document.createElement('pre');memory.append(memories);button(memory,'Review emotional memories',()=>{memories.textContent=JSON.stringify(controller.diagnostics().backend.memories||[],null,2);});
  button(memory,'Delete emotional memories',()=>call('/api/behavior-memory/clear',{}));
  const memoryIndex=document.createElement('input');memoryIndex.type='number';memoryIndex.min=0;memoryIndex.value=0;memoryIndex.setAttribute('aria-label','Memory index (zero based)');memory.append(memoryIndex);
  const correction=document.createElement('select');correction.setAttribute('aria-label','Correct emotional cue');
  for(const name of ['happiness','sadness','excitement','anger','frustration','loneliness','anxiety','nervousness','embarrassment','confusion','disappointment','stress','exhaustion','boredom','curiosity','affection','gratitude','surprise','fear','confidence','pride','relief','hopefulness','nostalgia','playfulness','motivation','calmness','uncertainty'])correction.add(new Option(name,name));memory.append(correction);
  button(memory,'Correct saved cue',()=>call('/api/behavior-memory/correct',{index:Number(memoryIndex.value),name:correction.value}));
  const mic=section('Microphone Awareness');toggle(mic,'acoustic','Analyze energy and pauses in command recordings locally');
  mic.append(document.createTextNode('This does not activate the microphone or diagnose emotions. Pause mic in Companion tools to stop recording. No audio is saved by this analysis.'));
  const camera=section('Webcam Awareness');
  camera.append(document.createTextNode('Off by default. Optional local face presence only; no identity recognition, recording or emotional diagnosis.'));
  const video=document.createElement('video');video.id='awareness-video';video.muted=true;video.playsInline=true;camera.append(video);
  const indicator=document.createElement('p');indicator.textContent='Camera off';indicator.setAttribute('role','status');camera.append(indicator);
  let stream=null,timer=null,cameraRequest=0;
  const presenceCapture=captureSession();
  function stopCamera(){cameraRequest++;clearTimeout(timer);void presenceCapture.stop();stream?.getTracks().forEach(t=>t.stop());stream=null;video.srcObject=null;indicator.textContent='Camera off';}
  button(camera,'Enable camera presence',async()=>{
    stopCamera();const request=cameraRequest;
    const selected=await navigator.mediaDevices.getUserMedia({video:{width:320,height:240},audio:false});
    if(request!==cameraRequest){selected.getTracks().forEach(t=>t.stop());return;}
    stream=selected;video.srcObject=stream;
    try{await presenceCapture.start('presence',stopCamera);}catch(e){if(stream===selected)stopCamera();else selected.getTracks().forEach(t=>t.stop());throw e;}
    if(request!==cameraRequest){selected.getTracks().forEach(t=>t.stop());return;}
    try{await video.play();}catch(e){if(stream===selected)stopCamera();throw e;}
    const detector='FaceDetector'in window?new FaceDetector({fastMode:true,maxDetectedFaces:1}):null;
    const canvas=document.createElement('canvas');canvas.width=240;canvas.height=180;
    const inspect=async()=>{if(stream!==selected)return;try{
      let present;
      if(detector)present=(await detector.detect(video)).length>0;
      else{canvas.getContext('2d').drawImage(video,0,0,240,180);present=(await call('/api/behavior-presence',{image:canvas.toDataURL('image/jpeg',.3).split(',')[1],capture:presenceCapture.token})).present;}
      if(stream===selected)indicator.textContent=present?'Camera ON · face present (local only)':'Camera ON · no face detected';
      if(present&&stream===selected)controller.presence?.();
    }catch(e){if(stream===selected){stopCamera();result.textContent=e.message;}return;}if(stream===selected)timer=setTimeout(inspect,controller.options.quality==='lightweight'?2000:1000);};inspect();
    selected.getVideoTracks()[0].onended=()=>{if(stream===selected)stopCamera();};
  });button(camera,'Disable camera',stopCamera);addEventListener('pagehide',stopCamera);
  const diagnostics=section('Animation Testing & Behavior Diagnostics'),pre=document.createElement('pre');pre.id='behavior-diagnostics';diagnostics.append(pre);
  button(diagnostics,'Refresh diagnostics',()=>{pre.textContent=JSON.stringify({...performance.diagnostics(),behavior:controller.diagnostics(),audio:speech.diagnostics()},null,2);});
  button(controls,'Save behavior & personality',async()=>{await call('/api/settings',{behavior:controller.options});result.textContent='Saved across sessions.';});
  let initial=false;
  addEventListener('riruru:behavior-settings',({detail})=>{
    if(!detail)return;controller.configure(detail);applyQuality();
    baseline.value=controller.options.baseline;quality.value=controller.options.quality;
    for(const[key,{input,out}]of inputs){const val=key.startsWith('traits.')?controller.options.traits[key.slice(7)]:controller.options[key];if(input.type==='checkbox')input.checked=val;else input.value=val;if(out)out.value=val;}
  });
  addEventListener('riruru:hud',({detail})=>{
    const value=detail.companion?.behavior;if(!value)return;
    if(initial&&panel.open){controller.ingest({...value,options:null});return;}
    controller.ingest(value);initial=true;applyQuality();
    for(const[key,{input,out}]of inputs){const val=key.startsWith('traits.')?controller.options.traits[key.slice(7)]:controller.options[key];if(input.type==='checkbox')input.checked=val;else input.value=val;if(out)out.value=val;}
    quality.value=controller.options.quality;
    baseline.value=controller.options.baseline;
  });
  return panel;
}
