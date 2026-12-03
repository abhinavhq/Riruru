/** Companion controls share the Python runtime used by the microphone. */
export function setupCompanion(dock) {
  if (dock.querySelector('#companion-controls')) return;
  const panel = document.createElement('section');
  panel.id = 'companion-controls';
  panel.innerHTML = `
    <form id="chat-form"><label>Talk to Riruru<input name="text" placeholder="Type a message or command" required maxlength="4000"></label>
      <button>Send</button></form>
    <div class="companion-actions"><button id="stop-speech">Stop speech</button><button id="pause-mic">Pause mic</button></div>
    <p id="control-result" role="status"></p><div id="conversation" aria-live="polite" aria-label="Conversation"></div>
    <details><summary>Memory</summary><button id="refresh-memory">Refresh memories</button><div id="memory-list"></div></details>
    <details><summary>Voice and settings</summary><form id="settings-form">
      <label>Assistant name<input name="assistant_name" maxlength="120"></label>
      <label>Your name<input name="user_name" maxlength="120"></label>
      <label>Personality<select name="personality"><option>warm</option><option>playful</option><option>soft</option><option>professional</option><option>quiet</option><option>energetic</option></select></label>
      <label>Voice<select name="tts"><option value="windows">Windows female voice</option><option value="edge">Edge neural voice</option><option value="cartesia">Cartesia</option><option value="fish">Fish Audio</option><option value="sovits">GPT-SoVITS</option></select></label>
      <label>Edge voice<input name="edge_voice" placeholder="en-US-JennyNeural"></label>
      <label>Gemini Live voice<select name="gemini_voice"><option>Kore</option><option>Aoede</option><option>Leda</option><option>Zephyr</option><option>Puck</option></select></label>
      <label>Voice rate<input name="voice_rate" type="range" min="-5" max="8" value="0"></label>
      <label>Voice pitch<input name="voice_pitch" type="range" min="-5" max="8" value="0"></label>
      <label>Speech language<input name="asr_language" placeholder="en, hi or auto" maxlength="12"></label>
      <label>Weather city<input name="home_city" maxlength="120"></label>
      <button type="button" id="load-devices">Load audio devices</button>
      <label>Microphone<select name="mic_name"><option value="">System default</option></select></label>
      <label>Fallback speakers<select name="speaker_name"><option value="">System default</option></select></label>
      <p>Device changes take effect between turns. Browser audio uses the browser output device.</p>
      <label><input type="checkbox" name="check_ins">Proactive check-ins</label>
      <label><input type="checkbox" name="watch_games">Game notices</label>
      <label><input type="checkbox" name="morning_briefing">Briefing at startup</label>
      <label><input type="checkbox" name="native_reminders">Windows background reminders</label>
      <label><input type="checkbox" name="semantic_memory">Local semantic memory (Ollama embeddings)</label>
      <label><input type="checkbox" name="clipboard_watch">Show tools when copied text changes</label>
      <label><input type="checkbox" name="open_browser">Open avatar at startup</label>
      <button>Save settings</button></form></details>
    <details><summary>Clipboard</summary><label>Action<select id="clipboard-action"><option>Summarize</option><option>Explain</option><option>Fix</option><option>Translate into English</option></select></label>
      <button id="paste-clipboard">Use copied text</button></details>
    <details><summary>Hardware</summary><button id="refresh-hardware">Refresh telemetry</button><output id="hardware-reading"></output></details>
    <details><summary>3D room and VR</summary><label>Room GLB (metres, embedded textures)<input id="import-room" type="file" accept=".glb"></label><button id="enter-vr">Enter VR</button></details>
    <details><summary>Phone and startup</summary><p>Use “enable remote dashboard” for a private pairing link on your PC. Both devices need the same network.</p>
      <button data-command="enable remote dashboard">Enable phone dashboard</button>
      <button data-command="disable remote dashboard">Stop phone dashboard</button>
      <button id="show-pairing">Show pairing QR</button><div id="pairing"></div>
      <button data-command="enable auto start">Enable login startup</button>
      <button data-command="disable auto start">Disable login startup</button></details>
  `;
  const css = document.createElement('style');
  css.textContent = `#companion-controls {display:grid;gap:10px;max-width:100%;font:13px/1.5 system-ui;color:#eee0ea}
  #companion-controls form,#companion-controls details[open]{display:grid;gap:8px}
  #companion-controls label{display:grid;gap:3px}
  #companion-controls input,#companion-controls select,#companion-controls button{font:inherit;color:inherit;background:#2e2732;border:1px solid #675164;border-radius:6px;padding:7px;min-width:0}
  #companion-controls input[type=checkbox]{margin-right:5px}
  #companion-controls label:has(input[type=checkbox]){display:block}
  #companion-controls button,#companion-controls summary{cursor:pointer}
  #companion-controls #conversation{max-height:220px;overflow:auto;white-space:pre-wrap}
  #companion-controls #conversation p{padding:7px 0;border-bottom:1px solid #4d3e4a}
  #companion-controls #conversation strong{color:#f4baca}
  #companion-controls #memory-list>div{display:flex;justify-content:space-between;gap:8px;margin:8px 0}
  #companion-controls #memory-list span{overflow-wrap:anywhere}
  #companion-controls #hardware-reading{white-space:pre-wrap}
  #companion-controls .companion-actions{display:flex;gap:8px}
  #companion-controls #control-result{color:#ecbaca;white-space:pre-wrap}`;
  document.head.append(css);
  dock.append(panel);
  const copied = document.createElement('aside');
  copied.hidden = true;
  copied.style.cssText = 'position:fixed;z-index:50;right:14px;bottom:14px;width:min(310px,85vw);padding:12px;background:#261e2b;border:1px solid #9f6e8c;border-radius:10px;color:#f4e4ef;font:13px system-ui';
  const copiedText = document.createElement('p'), tools = document.createElement('div'), dismiss = document.createElement('button');
  copiedText.style.cssText = 'max-height:90px;overflow:auto;white-space:pre-wrap;overflow-wrap:anywhere';
  for (const action of ['Summarize','Explain','Fix','Translate into English']) {
    const button = document.createElement('button');button.textContent = action;
    button.onclick = () => void run(async () => {await send(action + ' this text:\n' + state.clipboard.text.slice(0, 3700));copied.hidden = true;});
    tools.append(button);
  }
  dismiss.textContent = 'Dismiss';dismiss.onclick = () => {copied.hidden=true;};
  copied.append(copiedText, tools, dismiss);document.body.append(copied);
  const result = panel.querySelector('#control-result');
  const form = panel.querySelector('#settings-form');
  let state, messagesKey, configured = false, clipboardRevision = 0;
  async function call(path, body) {
    const response = await fetch(path, body === undefined ? {} : {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body)
    });
    const value = await response.json();
    if (!response.ok) throw Error(value.error || 'The command failed.');
    return value;
  }
  async function run(action) {
    try { await action(); }
    catch (e) { result.textContent = e.message; }
  }
  async function send(text) {
    await call('/api/chat', { text });
    result.textContent = 'Message queued.';
  }
  panel.querySelector('#chat-form').onsubmit = e => {
    e.preventDefault();
    void run(async () => { await send(e.target.elements.text.value); e.target.reset(); });
  };
  panel.querySelector('#stop-speech').onclick = () => void run(async () => {
    document.querySelector('#voice').pause(); await call('/api/interrupt', {});
  });
  panel.querySelector('#pause-mic').onclick = () => void run(async () => {
    await call('/api/microphone', { muted: !state?.muted });
  });
  panel.querySelector('#refresh-memory').onclick = () => void run(async () => {
    const rows = await call('/api/memory'), target = panel.querySelector('#memory-list');
    target.replaceChildren();
    if (!rows.length) target.textContent = 'No saved facts yet.';
    for (const row of rows) {
      const line = document.createElement('div'), text = document.createElement('span'), remove = document.createElement('button');
      text.textContent = row.fact + '\n' + row.saved;
      remove.textContent = 'Forget';
      remove.onclick = () => void run(async () => { await call('/api/memory/delete', { fact: row.fact }); line.remove(); });
      line.append(text, remove); target.append(line);
    }
  });
  form.onsubmit = e => {
    e.preventDefault();
    const values = {};
    for (const input of form.elements) if (input.name) {
      values[input.name] = input.type === 'checkbox' ? input.checked
        : input.type === 'range' ? Number(input.value) : input.value;
    }
    void run(async () => { await call('/api/settings', values); result.textContent = 'Settings saved. Audio changes apply between turns.'; });
  };
  panel.querySelector('#load-devices').onclick = () => void run(async () => {
    const data = await call('/api/devices');
    for (const [name, key] of [['mic_name', 'input'], ['speaker_name', 'output']]) {
      const select = form.elements.namedItem(name), current = state?.settings[name] || '';
      select.replaceChildren(new Option('System default', ''), ...data[key].map(d => new Option(d.name, d.name)));
      select.value = current;
      select.dataset.loaded = '1';
    }
  });
  panel.querySelector('#paste-clipboard').onclick = () => void run(async () => {
    const text = await navigator.clipboard.readText();
    if (!text.trim()) throw Error('Copy some text first.');
    await send(panel.querySelector('#clipboard-action').value + ' this text:\n' + text.slice(0, 3800));
  });
  panel.querySelector('#refresh-hardware').onclick = () => void run(async () => {
    const d = await call('/api/hardware');
    panel.querySelector('#hardware-reading').textContent =
      `CPU ${d.cpu_percent}% · RAM ${d.ram_percent}%\n${d.ram_available_gb} GB RAM available · ${d.disk_free_gb} GB disk free\n`
      + (d.battery_percent == null ? '' : `Battery ${d.battery_percent}%\n`)
      + (d.temperatures.length ? d.temperatures.map(t => t.sensor + ' ' + t.celsius + ' °C').join('\n') : 'Temperature sensors unavailable.');
  });
  panel.querySelector('#show-pairing').onclick = () => void run(async () => {
    const data = await call('/api/remote'), target = panel.querySelector('#pairing');
    target.replaceChildren();
    if (!data.enabled) throw Error('Enable the phone dashboard first.');
    const qr = document.createElement('img'), link = document.createElement('a');
    qr.alt = 'Private phone pairing QR';
    qr.width = 220; qr.height = 220; qr.style.background = '#fff';
    qr.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(data.qr);
    link.href = data.url; link.textContent = 'Open paired dashboard';
    link.target = '_blank'; link.rel = 'noreferrer';
    target.append(qr, link);
  });
  for (const button of panel.querySelectorAll('[data-command]')) button.onclick = () => void run(() => send(button.dataset.command));
  panel.querySelector('#enter-vr').onclick = () => dispatchEvent(new Event('riruru:vr'));
  panel.querySelector('#import-room').onchange = e => void run(async () => {
    const file = e.target.files[0];
    if (file) await window.RiruruStudio.importEnvironment(file);
    e.target.value = '';
  });
  addEventListener('riruru:hud', ({ detail }) => {
    if (!detail.companion) return;
    state = detail.companion;
    for (const key of ['tts','edge_voice','voice_rate','voice_pitch']) form.elements.namedItem(key).disabled = state.mode === 'live';
    if (!state.settings.clipboard_watch) copied.hidden = true;
    if (state.settings.clipboard_watch && state.clipboard?.revision !== clipboardRevision) {
      clipboardRevision = state.clipboard.revision;
      copiedText.textContent = state.clipboard.text.slice(0, 300);
      copied.hidden = !state.clipboard.text;
    }
    panel.querySelector('#pause-mic').textContent = state.muted ? 'Resume mic' : 'Pause mic';
    if (!configured) {
      for (const input of form.elements) if (input.name) {
        const defaults = {assistant_name:state.name, personality:'warm', edge_voice:'en-US-JennyNeural',
          voice_rate:0, voice_pitch:0, asr_language:'en', gemini_voice:'Kore'};
        const value = state.settings[input.name] ?? defaults[input.name] ?? (input.name === 'tts' ? state.voice : input.name === 'open_browser' ? true : undefined);
        if (value !== undefined) {
          if (input.type === 'checkbox') input.checked = value;
          else {
            if (input instanceof HTMLSelectElement && ![...input.options].some(o => o.value === value)) input.add(new Option(value, value));
            input.value = value;
          }
        }
      }
      configured = true;
    }
    const key = JSON.stringify(state.messages);
    if (key !== messagesKey) {
      messagesKey = key;
      const target = panel.querySelector('#conversation');
      target.replaceChildren(...state.messages.slice(-30).map(m => {
        const line = document.createElement('p'), label = document.createElement('strong');
        label.textContent = (m.role === 'user' ? 'You' : m.role === 'assistant' ? state.name : m.role === 'source' ? 'Source' : m.role === 'vision' ? 'Vision' : 'Status') + '\n';
        line.append(label, document.createTextNode(m.text)); return line;
      }));
      target.scrollTop = target.scrollHeight;
    }
  });
}
