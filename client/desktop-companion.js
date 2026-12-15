/** Controls for the optional pywebview host. No device permission is requested here. */
export function mountDesktopCompanion() {
  document.documentElement.classList.add('floating-avatar');
  const style = document.createElement('style');
  style.textContent = `
    .floating-avatar, .floating-avatar body, .floating-avatar #viewport {background:transparent!important}
    .floating-avatar.studio-active #viewport {inset:0!important}
    .floating-avatar #studio-root, .floating-avatar #hud, .floating-avatar #start,
    .floating-avatar #media-stage, .floating-avatar #loading, .floating-avatar #companion-dock,
    .floating-avatar #orchid-nav, .floating-avatar #orchid-studio, .floating-avatar #behavior-studio,
    .floating-avatar #classic-companion-dock, .floating-avatar #classic-motion-bar,
    .floating-avatar select[aria-label="Riruru avatar model"] {display:none!important}
    .floating-avatar #desktop-bar {position:fixed;top:4px;left:4px;right:4px;z-index:110;
      display:flex;align-items:center;gap:3px;padding:5px;border-radius:12px;
      background:rgba(31,23,37,.88);color:#f9e8f3;font:12px system-ui}
    .floating-avatar #desktop-bar .pywebview-drag-region {flex:1;min-width:20px;
      padding:6px;cursor:move;user-select:none}
    .floating-avatar #desktop-bar button {border:1px solid #8e718b;border-radius:7px;
      color:inherit;background:#3a2c3e;padding:5px 7px;cursor:pointer}
    .floating-avatar #desktop-bar button:focus-visible {outline:2px solid #ffd4e9}
    .floating-avatar #desktop-status {position:fixed;left:9px;bottom:8px;z-index:110;
      padding:5px 8px;border-radius:8px;background:rgba(31,23,37,.88);
      color:#f9e8f3;font:12px system-ui;max-width:85%;pointer-events:none}
    .floating-avatar #avatar-canvas {cursor:grab}
    .floating-avatar #avatar-canvas:active {cursor:grabbing}`;
  document.head.append(style);
  const bar = document.createElement('nav');
  bar.id = 'desktop-bar';
  bar.setAttribute('aria-label', 'Riruru desktop controls');
  const drag = document.createElement('span');
  drag.className = 'pywebview-drag-region';
  drag.textContent = '✦ Riruru · drag here';
  bar.append(drag);
  const status = document.createElement('output');
  status.id = 'desktop-status';
  status.textContent = 'Ready · camera off';
  const native = async (method, ...args) => {
    try {
      if (!window.pywebview?.api?.[method]) throw Error('Desktop controls need the Riruru desktop window.');
      return await window.pywebview.api[method](...args);
    } catch (error) { status.textContent = error.message || String(error); return null; }
  };
  const button = (label, title, action) => {
    const el = document.createElement('button');
    el.textContent = label;
    el.title = title;
    el.setAttribute('aria-label', title);
    el.onclick = action;
    bar.append(el);
    return el;
  };
  button('🔊', 'Enable Riruru voice', () => {
    document.querySelector('#start')?.click();
    status.textContent = 'Voice enabled · camera off';
  });
  let micPaused = false;
  const mic = button('🎙', 'Pause microphone', async () => {
    const response = await fetch('/api/microphone', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({muted:!micPaused})});
    if (!response.ok) {status.textContent='Could not change microphone state';return;}
    micPaused = (await response.json()).muted;
    mic.textContent = micPaused ? '🔇' : '🎙';
    mic.title = micPaused ? 'Resume microphone' : 'Pause microphone';
    mic.setAttribute('aria-label', mic.title);
    status.textContent = micPaused ? 'Microphone paused · camera off' : 'Microphone active · camera off';
  });
  void fetch('/api/state').then(r=>r.json()).then(data=>{micPaused=!!data.muted;mic.textContent=micPaused?'🔇':'🎙';mic.title=micPaused?'Resume microphone':'Pause microphone';}).catch(()=>{});
  let pinned = true, compact = false;
  const pin = button('📌', 'Unpin window', async () => {
    const value = await native('pin', !pinned);
    if (value) { pinned = value.pinned; pin.title = pinned ? 'Unpin window' : 'Pin window'; status.textContent = pinned ? 'Always on top' : 'Normal window'; }
  });
  const size = button('▣', 'Compact window', async () => {
    const value = await native('size', !compact);
    if (value) { compact = value.compact; size.title = compact ? 'Normal size' : 'Compact window'; }
  });
  const motions=['idle','dance','bow'];
  button('♪', 'Switch between idle, dance and bow', () => {
    const studio=window.RiruruStudio;
    const current=studio?.getStage?.().motion || 'idle';
    const next=motions[(motions.indexOf(current)+1)%motions.length];
    studio?.setStage?.({motion:next});
    status.textContent='Motion: '+next;
  });
  button('✎', 'Open full character studio', () => void native('studio'));
  button('−', 'Minimize window', () => void native('minimize'));
  button('×', 'Quit Riruru', () => void native('close'));
  document.body.append(bar, status);
  document.querySelector('#avatar-canvas')?.addEventListener('dblclick', () => {
    window.RiruruBehavior?.gesture('wave');
    status.textContent = 'Riruru waves hello';
  });
}
