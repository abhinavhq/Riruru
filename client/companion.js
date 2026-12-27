import { drawWaveform } from './voice-waveform.js';
import { mountReferenceEditor } from './voice-reference.js';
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
    <details open><summary>Workspace</summary><p>Switch between existing local tools. Search runs only when you submit it and reads saved calculations, project source and saved facts on this PC.</p>
      <nav id="workspace-nav" aria-label="Local applications"></nav>
      <form id="workspace-search-form"><label>Search this workspace<input name="query" minlength="2" maxlength="80" required></label><button>Search local records</button></form>
      <button type="button" id="workspace-stop" disabled>Cancel search</button><div id="workspace-results" aria-live="polite"></div></details>
    <details data-workspace-app="math"><summary>Math Studio</summary><p>Exact arithmetic for numbers, parentheses, +, -, *, / and whole-number powers. This does not solve equations or evaluate code.</p>
      <form id="math-form"><label>Expression<input name="expression" maxlength="160" required placeholder="(1/3 + 1/6) * 12"></label><button>Calculate and verify</button></form>
      <output id="math-result" aria-live="polite"></output><button type="button" id="math-export" disabled>Save result JSON on this PC</button></details>
    <details data-workspace-app="developer"><summary>Developer Studio</summary><p>Search local project source. Exact text edits need a diff preview and a separate Apply click. Python syntax is checked; run project tests after editing.</p>
      <button type="button" id="repo-index">Index project</button><output id="repo-index-result"></output>
      <form id="repo-search-form"><label>Find source text<input name="query" minlength="2" maxlength="80" required></label><button>Search</button></form><div id="repo-search-result"></div>
      <form id="repo-edit-form"><label>Project file (.py or .md)<input name="path" maxlength="180" required placeholder="riko/example.py"></label>
      <label>Exact old text<textarea name="old" maxlength="500" required></textarea></label><label>New text<textarea name="new" maxlength="500"></textarea></label><button>Preview diff</button></form>
      <pre id="repo-diff"></pre><div class="companion-actions"><button type="button" id="repo-apply" disabled>Apply reviewed change</button><button type="button" id="repo-cancel" disabled>Cancel change</button></div>
      <button type="button" id="repo-history">Show change history</button><div id="repo-history-result"></div></details>
    <details><summary>Avatar activity</summary><p>Optional fictional poses using Riruru's existing motions. Automatic schedule: stand 06–11, walk 11–17, sit otherwise (local time). No background simulation.</p>
      <label>Pose<select id="activity-pose"><option value="">No activity</option><option value="standing">Standing</option><option value="walking">Walking</option><option value="sitting">Sitting</option></select></label>
      <button type="button" id="activity-apply">Apply pose</button>
      <label><input type="checkbox" id="activity-automatic">Automatic local-time poses</label>
      <button type="button" id="activity-refresh">Refresh activity</button><output id="activity-status"></output></details>
    <details data-workspace-app="memory"><summary>Memory</summary><button id="refresh-memory">Refresh memories</button><div id="memory-list"></div></details>
    <details><summary>Response learning</summary><p>Only choices you save affect future replies. Feedback is recorded locally for review; it does not train the AI.</p>
      <label>Reply length<select id="learn-length"><option value="">No preference</option><option value="brief">Brief</option><option value="detailed">Detailed</option></select></label>
      <label>How to address you<select id="learn-address"><option value="">No preference</option><option value="neutral">No pet name</option><option value="senpai">Occasional senpai</option></select></label>
      <button type="button" id="learn-save">Save preferences</button>
      <label>Feedback note (optional)<input id="learn-note" maxlength="300"></label>
      <button type="button" id="learn-positive">Helpful</button><button type="button" id="learn-negative">Needs improvement</button>
      <button type="button" id="learn-refresh">Refresh learning</button><div id="learn-history"></div></details>
    <details><summary>Privacy and local data</summary>
      <p>Cloud chat and speech recognition can send text or audio to your configured providers. Use Pause mic to stop listening. Camera access requires your explicit permission.</p>
      <label><input type="checkbox" id="store-transcripts">Save conversation transcripts on this PC</label>
      <button type="button" id="save-transcripts">Save transcript preference</button>
      <button type="button" id="refresh-privacy">Show local data</button><output id="privacy-status"></output>
      <button type="button" data-erase="conversations">Erase conversations</button>
      <button type="button" data-erase="memories">Erase saved memories</button>
      <button type="button" data-erase="profiles">Erase saved personality profiles</button>
      <button type="button" data-erase="activity">Erase saved avatar activity</button>
      <button type="button" data-erase="learning">Erase response learning</button>
      <button type="button" data-erase="reminders">Erase reminders</button>
      <button type="button" data-erase="projects">Erase project workspaces</button>
      <button type="button" data-erase="math-exports">Erase saved math results</button>
      <button type="button" data-erase="engineering">Erase engineering change history</button>
      <button type="button" data-erase="voice-references">Erase voice reference recordings</button>
      <button type="button" id="erase-browser-data">Erase browser looks and wearables</button>
    </details>
    <details><summary>Voice and settings</summary><form id="settings-form">
      <label>Assistant name<input name="assistant_name" maxlength="120"></label>
      <label>Your name<input name="user_name" maxlength="120"></label>
      <label>Personality<select name="personality"><option>warm</option><option>playful</option><option>soft</option><option>professional</option><option>quiet</option><option>energetic</option></select></label>
      <label>Voice<select name="tts"><option value="windows">Windows female voice</option><option value="edge">Edge neural voice</option><option value="elevenlabs">ElevenLabs</option><option value="kokoro">Kokoro local (optional)</option><option value="cartesia">Cartesia</option><option value="fish">Fish Audio</option><option value="sovits">GPT-SoVITS</option></select></label>
      <label>ElevenLabs speaker ID<input name="eleven_voice" maxlength="120"></label>
      <details><summary>Design a voice with ElevenLabs</summary>
      <label>Voice description<textarea id="design-description" maxlength="1000"></textarea></label>
      <button type="button" id="design-generate">Generate candidates using ElevenLabs credits</button>
      <label>Voice name<input id="design-name" maxlength="70"></label><div id="design-results"></div></details>
      <label>Installed Windows voice<select name="windows_voice"><option value="">Preferred installed female voice</option></select></label>
      <button type="button" id="load-voices">Load installed voices</button>
      <label>Available Edge voices<select id="edge-voice-list"><option value="">Load available voices</option></select></label>
      <button type="button" id="load-edge-voices">Load Edge voices</button>
      <label>Kokoro voice<select name="kokoro_voice"><option value="af_heart">af_heart</option></select></label>
      <button type="button" id="load-kokoro-voices">Load installed Kokoro voices</button>
      <label>Preview emotion<select id="preview-emotion"><option>neutral</option><option>joy</option><option>affection</option><option>shyness</option><option>excitement</option><option>sadness</option><option>curiosity</option><option>tiredness</option></select></label>
      <label>Preview text<input id="voice-preview-text" maxlength="500" value="Hello, senpai. It's lovely to see you."></label>
      <button type="button" id="preview-voice">Generate preview A</button>
      <audio id="voice-preview" controls></audio><canvas style="width:100%;height:52px" hidden aria-label="Preview a waveform" id="wave-a"></canvas><a id="download-a" hidden>Download A</a>
      <button type="button" id="preview-b">Generate preview B</button>
      <audio id="voice-preview-b" controls></audio><canvas style="width:100%;height:52px" hidden aria-label="Preview b waveform" id="wave-b"></canvas><a id="download-b" hidden>Download B</a>
      <label>Save voice profile<input id="voice-profile-name" maxlength="70" placeholder="Profile name"></label>
      <button type="button" id="save-voice-profile">Save voice profile</button>
      <label>Saved profiles<select id="voice-profiles"><option value="">Choose a saved profile</option></select></label>
      <div class="companion-actions"><button type="button" id="refresh-voice-profiles">Refresh</button><button type="button" id="select-voice-profile">Use profile</button><button type="button" id="delete-voice-profile">Delete</button></div>
      <button type="button" id="link-voice">Link selected profile to current avatar preset</button>
      <button type="button" id="unlink-voice">Unlink current avatar preset</button>
      <button type="button" id="export-profile">Download selected profile JSON</button>
      <label>Import profile JSON<input type="file" id="import-profile" accept=".json"></label>
      <label>Edge voice<input name="edge_voice" placeholder="en-US-JennyNeural"></label>
      <label>Gemini Live voice<select name="gemini_voice"><option>Kore</option><option>Aoede</option><option>Leda</option><option>Zephyr</option><option>Puck</option></select></label>
      <label><input name="voice_adapt" type="checkbox" checked>Adapt delivery to conversation emotion</label>
      <label>Voice rate<input name="voice_rate" type="range" min="-5" max="8" value="0"></label>
      <label>Voice pitch<input name="voice_pitch" type="range" min="-5" max="8" value="0"></label>
      <label>Pronunciation dictionary (JSON)<textarea name="pronunciations" placeholder='{"Riruru":"Ree roo roo"}'>{}</textarea></label>
      <label>Speech recognition language<input name="asr_language" placeholder="en, hi or auto" maxlength="12"></label>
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
  #companion-controls #math-result{white-space:pre-wrap;overflow-wrap:anywhere}
  #companion-controls textarea{font:inherit;color:inherit;background:#2e2732;border:1px solid #675164;border-radius:6px;padding:7px;min-width:0}
  #companion-controls #repo-diff{white-space:pre-wrap;overflow-wrap:anywhere;max-height:240px;overflow:auto}
  #companion-controls #workspace-nav{display:flex;flex-wrap:wrap;gap:6px}
  #companion-controls #workspace-nav button[aria-pressed=true]{border-color:#e6a5c0;background:#56364b}
  #companion-controls #workspace-results{max-height:220px;overflow:auto;overflow-wrap:anywhere}
  #companion-controls #workspace-results button{display:block;width:100%;text-align:left;margin:5px 0}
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
  const previewUrls = new Map();
  const players = [...panel.querySelectorAll('audio')];
  for (const player of players) player.onplay = () => players.filter(other => other !== player).forEach(other => other.pause());
  mountReferenceEditor(form, call, run, result);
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
  const workspaceKey = 'riruru.workspace.active.v1';
  const workspacePanels = new Map([...panel.querySelectorAll('[data-workspace-app]')].map(item => [item.dataset.workspaceApp, item]));
  const workspaceNav = panel.querySelector('#workspace-nav');
  function selectWorkspace(id, persist = true) {
    if (!workspacePanels.has(id)) return;
    for (const [name, section] of workspacePanels) section.open = name === id;
    for (const button of workspaceNav.querySelectorAll('button')) button.setAttribute('aria-pressed', String(button.dataset.app === id));
    if (persist) localStorage.setItem(workspaceKey, id);
    if (id === 'memory') panel.querySelector('#refresh-memory').click();
  }
  void run(async () => {
    const registry = await call('/api/workspace/apps', {});
    for (const app of registry.applications) {
      if (!workspacePanels.has(app.id)) continue;
      const button = document.createElement('button');
      button.type = 'button'; button.dataset.app = app.id; button.textContent = app.name;
      button.setAttribute('aria-pressed', 'false');
      button.onclick = () => selectWorkspace(app.id);
      workspaceNav.append(button);
    }
    const saved = localStorage.getItem(workspaceKey);
    if (workspacePanels.has(saved)) selectWorkspace(saved, false);
  });
  let workspaceSearch = null;
  panel.querySelector('#workspace-search-form').onsubmit = e => {
    e.preventDefault();
    if (workspaceSearch) workspaceSearch.abort();
    const controller = new AbortController(); workspaceSearch = controller;
    const target = panel.querySelector('#workspace-results');
    const stop = panel.querySelector('#workspace-stop');
    target.textContent = 'Searching local records…'; stop.disabled = false;
    const query = e.target.elements.query.value;
    void (async () => {
      try {
        const response = await fetch('/api/workspace/search', {
          method:'POST', headers:{'Content-Type':'application/json'},
          body:JSON.stringify({query}), signal:controller.signal
        });
        const found = await response.json();
        if (!response.ok) throw Error(found.error || 'Search failed.');
        if (workspaceSearch !== controller) return;
        target.replaceChildren();
        for (const match of found.matches) {
          const button = document.createElement('button');
          button.type = 'button';
          button.textContent = `${match.app} · ${match.source}: ${match.preview}`;
          button.onclick = () => {
            selectWorkspace(match.app);
            if (match.app === 'math' && match.expression) panel.querySelector('#math-form [name=expression]').value = match.expression;
            if (match.app === 'developer') panel.querySelector('#repo-search-form [name=query]').value = query;
          };
          target.append(button);
        }
        if (!found.matches.length) target.textContent = 'No match in these bounded local records.';
      } catch (error) {
        if (error.name !== 'AbortError') target.textContent = error.message;
      } finally {
        if (workspaceSearch === controller) { workspaceSearch = null; stop.disabled = true; }
      }
    })();
  };
  panel.querySelector('#workspace-stop').onclick = () => {
    if (workspaceSearch) workspaceSearch.abort();
    workspaceSearch = null;
    panel.querySelector('#workspace-stop').disabled = true;
    panel.querySelector('#workspace-results').textContent = 'Search canceled.';
  };
  panel.querySelector('#chat-form').onsubmit = e => {
    e.preventDefault();
    void run(async () => { await send(e.target.elements.text.value); e.target.reset(); });
  };
  let mathReport = null;
  panel.querySelector('#math-form').onsubmit = e => {
    e.preventDefault();
    const output = panel.querySelector('#math-result'), download = panel.querySelector('#math-export');
    mathReport = null; download.disabled = true; output.textContent = '';
    void run(async () => {
      const report = await call('/api/math', {expression:e.target.elements.expression.value});
      mathReport = report;
      output.textContent = `${report.expression} = ${report.exact}\nApproximation: ${report.approximate}\n${report.method}.\n${report.limitations}`;
      download.disabled = false;
    });
  };
  panel.querySelector('#math-export').onclick = () => void run(async () => {
    if (!mathReport) return;
    const saved = await call('/api/math/export', {expression:mathReport.expression});
    result.textContent = `Verified JSON saved to ${saved.path}`;
  });
  let repositoryToken = null;
  const repositoryDiff = panel.querySelector('#repo-diff');
  function resetRepositoryPreview() {
    repositoryToken = null;
    panel.querySelector('#repo-apply').disabled = true;
    panel.querySelector('#repo-cancel').disabled = true;
  }
  panel.querySelector('#repo-index').onclick = () => void run(async () => {
    const index = await call('/api/repository/index', {});
    panel.querySelector('#repo-index-result').textContent = `${index.files} text files, ${index.pythonSymbols} Python symbols. ${index.limits}`;
  });
  panel.querySelector('#repo-search-form').onsubmit = e => {
    e.preventDefault();
    void run(async () => {
      const found = await call('/api/repository/search', {query:e.target.elements.query.value});
      const target = panel.querySelector('#repo-search-result');
      target.replaceChildren();
      for (const match of found.matches) {
        const row = document.createElement('p');
        row.textContent = `${match.source} — ${match.line}`;
        target.append(row);
      }
      if (!found.matches.length) target.textContent = 'No source match in the bounded index.';
      if (found.truncated) target.append(document.createTextNode(' Showing the first 30 matches.'));
    });
  };
  panel.querySelector('#repo-edit-form').onsubmit = e => {
    e.preventDefault();
    void run(async () => {
      if (repositoryToken) await call('/api/repository/cancel', {token:repositoryToken});
      resetRepositoryPreview(); repositoryDiff.textContent = '';
      const parts = e.target.elements;
      const preview = await call('/api/repository/preview', {path:parts.path.value, old:parts.old.value, new:parts.new.value});
      repositoryToken = preview.token;
      repositoryDiff.textContent = preview.diff;
      panel.querySelector('#repo-apply').disabled = false;
      panel.querySelector('#repo-cancel').disabled = false;
      result.textContent = `Review the diff for ${preview.path}. No file has changed yet.`;
    });
  };
  panel.querySelector('#repo-apply').onclick = () => void run(async () => {
    if (!repositoryToken) return;
    let applied;
    try { applied = await call('/api/repository/apply', {token:repositoryToken}); }
    finally { resetRepositoryPreview(); }
    result.textContent = `Saved ${applied.path}; hash verified. Run relevant tests.`;
  });
  panel.querySelector('#repo-cancel').onclick = () => void run(async () => {
    if (repositoryToken) await call('/api/repository/cancel', {token:repositoryToken});
    resetRepositoryPreview(); repositoryDiff.textContent = 'Change canceled.';
  });
  panel.querySelector('#repo-history').onclick = () => void run(async () => {
    const found = await call('/api/repository/history', {});
    panel.querySelector('#repo-history-result').textContent = found.changes.map(change =>
      `#${change.id} ${change.status}: ${change.path} (${change.created})`).join('\n') || 'No local change history.';
  });
  panel.querySelector('#stop-speech').onclick = () => void run(async () => {
    dispatchEvent(new Event('riruru:interrupt'));
    document.querySelector('#voice').pause(); await call('/api/interrupt', {});
  });
  panel.querySelector('#pause-mic').onclick = () => void run(async () => {
    await call('/api/microphone', { muted: !state?.muted });
  });
  async function refreshActivity() {
    const activity = await call('/api/activity');
    panel.querySelector('#activity-automatic').checked = activity.automatic;
    panel.querySelector('#activity-pose').value = activity.pose || '';
    panel.querySelector('#activity-status').textContent = `${activity.pose || 'No activity'}. ${activity.reason}`;
  }
  panel.querySelector('#activity-apply').onclick = () => void run(async () => {
    const pose = panel.querySelector('#activity-pose').value || null;
    await call('/api/activity', {automatic:false, pose});
    await refreshActivity();
  });
  panel.querySelector('#activity-automatic').onchange = e => void run(async () => {
    await call('/api/activity', {automatic:e.target.checked});
    await refreshActivity();
  });
  panel.querySelector('#activity-refresh').onclick = () => void run(refreshActivity);
  void run(refreshActivity);
  async function refreshLearning() {
    const data = await call('/api/learning');
    panel.querySelector('#learn-length').value = data.preferences.length || '';
    panel.querySelector('#learn-address').value = data.preferences.address || '';
    const target = panel.querySelector('#learn-history');
    target.replaceChildren();
    if (!data.history.length) target.textContent = 'No approved preference changes yet.';
    for (const row of data.history) {
      const line = document.createElement('div');
      line.textContent = `${row.category}: ${row.previous || 'unset'} → ${row.value || 'unset'} (${row.action}) `;
      if (row.action === 'set') {
        const undo = document.createElement('button'); undo.type = 'button'; undo.textContent = 'Undo';
        undo.onclick = () => void run(async () => { await call('/api/learning/rollback', {id:row.id}); await refreshLearning(); });
        line.append(undo);
      }
      target.append(line);
    }
    const count = document.createElement('p'); count.textContent = `${data.feedback.length} recent feedback entries saved locally.`; target.append(count);
  }
  panel.querySelector('#learn-save').onclick = () => void run(async () => {
    for (const category of ['length','address']) {
      const value = panel.querySelector(`#learn-${category}`).value;
      await call('/api/learning/preference', {category,value:value || null});
    }
    await refreshLearning(); result.textContent = 'Approved response preferences saved.';
  });
  for (const rating of ['positive','negative']) panel.querySelector(`#learn-${rating}`).onclick = () => void run(async () => {
    await call('/api/learning/feedback', {rating,note:panel.querySelector('#learn-note').value});
    panel.querySelector('#learn-note').value = ''; await refreshLearning(); result.textContent = 'Feedback saved locally.';
  });
  panel.querySelector('#learn-refresh').onclick = () => void run(refreshLearning);
  void run(refreshLearning);
  panel.querySelector('#refresh-memory').onclick = () => void run(async () => {
    const rows = await call('/api/memory'), target = panel.querySelector('#memory-list');
    target.replaceChildren();
    if (!rows.length) target.textContent = 'No saved facts yet.';
    for (const row of rows) {
      const line = document.createElement('div'), text = document.createElement('span'), remove = document.createElement('button');
      text.textContent = row.fact + '\n' + row.saved + ' · ' + (row.source || 'legacy-unknown');
      remove.textContent = 'Forget';
      remove.onclick = () => void run(async () => { await call('/api/memory/delete', { fact: row.fact }); line.remove(); });
      line.append(text, remove); target.append(line);
    }
  });
  const privacyStatus = panel.querySelector('#privacy-status');
  async function refreshPrivacy() {
    const data = await call('/api/privacy');
    panel.querySelector('#store-transcripts').checked = data.transcriptsEnabled;
    privacyStatus.textContent = `Conversations: ${data.counts.conversations}; memories: ${data.counts.memories}; learning records: ${data.counts.learning}; saved personality profiles: ${data.counts.profiles}; reminders: ${data.counts.reminders}; project records: ${data.counts.projects}; engineering changes: ${data.counts.engineering}; saved math results: ${data.mathExports}; avatar activity saved: ${data.activitySaved ? 'yes' : 'no'}; voice recordings: ${data.voiceReferences}. Microphone ${data.microphonePaused ? 'paused' : 'active'}. AI: ${data.offlineAI ? 'local Ollama/Whisper/voice' : 'configured providers'}. Restart with --offline-ai to select local AI; explicit website commands may still use the network.`;
  }
  panel.querySelector('#refresh-privacy').onclick = () => void run(refreshPrivacy);
  panel.querySelector('#save-transcripts').onclick = () => void run(async () => {
    const cognitive = (await call('/api/cognitive')).settings;
    cognitive.store_transcripts = panel.querySelector('#store-transcripts').checked;
    await call('/api/settings', { cognitive });
    await refreshPrivacy();
    result.textContent = 'Transcript preference saved.';
  });
  for (const button of panel.querySelectorAll('[data-erase]')) button.onclick = () => void run(async () => {
    const category = button.dataset.erase;
    if (!confirm(`Permanently erase Riruru ${category.replace('-', ' ')} stored on this PC?`)) return;
    await call('/api/privacy/erase', { category });
    if (category === 'engineering') {
      resetRepositoryPreview();
      repositoryDiff.textContent = 'Change previews revoked with engineering history.';
      panel.querySelector('#repo-history-result').textContent = 'No local change history.';
    }
    await refreshPrivacy();
    if (category === 'activity') await refreshActivity();
    if (category === 'learning') await refreshLearning();
    result.textContent = `Erased ${category.replace('-', ' ')} from this PC.`;
  });
  panel.querySelector('#erase-browser-data').onclick = () => void run(async () => {
    if (!confirm('Erase Riruru looks, voice links, theme and imported wearables stored in this browser?')) return;
    for (const key of Object.keys(localStorage)) if (key.startsWith('riruru')) localStorage.removeItem(key);
    if (indexedDB.databases) {
      for (const database of await indexedDB.databases()) if (database.name?.startsWith('riruru')) indexedDB.deleteDatabase(database.name);
    } else indexedDB.deleteDatabase('riruru-studio-wearables');
    result.textContent = 'Browser customization data erased. Reload to see the default look.';
  });
  form.onsubmit = e => {
    e.preventDefault();
    const values = {};
    for (const input of form.elements) if (input.name) {
      if (input.name === 'pronunciations') {
        try { values.pronunciations = JSON.parse(input.value || '{}'); }
        catch { result.textContent = 'Enter the pronunciation dictionary as a JSON object.'; return; }
        continue;
      }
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
  panel.querySelector('#load-voices').onclick = () => void run(async () => {
    const voices = await call('/api/voices'), select = form.elements.namedItem('windows_voice');
    const current = select.value || state?.settings.windows_voice || '';
    select.replaceChildren(new Option('Preferred installed female voice', ''), ...voices.map(v => new Option(v.name + ' (' + v.language + ')', v.name)));
    select.value = current;
    result.textContent = voices.length ? `${voices.length} installed female voices available.` : 'No female Windows desktop voices found.';
  });
  panel.querySelector('#load-edge-voices').onclick = () => void run(async () => {
    const voices=await call('/api/edge-voices'), select=panel.querySelector('#edge-voice-list');
    select.replaceChildren(new Option('Choose an Edge voice',''), ...voices.map(v=>new Option(v.name+' ('+v.language+')',v.name)));
    select.value=form.elements.namedItem('edge_voice').value;
    result.textContent=`${voices.length} Edge voices available.`;
  });
  panel.querySelector('#load-kokoro-voices').onclick=()=>void run(async()=>{
    const voices=await call('/api/kokoro-voices'),select=form.elements.namedItem('kokoro_voice'),current=select.value;
    const names = {af_heart:'Riruru',af_nicole:'Yuki',af_bella:'Akari',af_kore:'Rei',bf_emma:'Evelyn',
      af_sky:'Luna',af_nova:'Hikari',bf_isabella:'Violet',af_sarah:'Sakura',af_alloy:'Iris',
      af_jessica:'Airi',af_aoede:'Aurora',bf_lily:'Miyu',af_river:'Noir',bf_alice:'Hana'};
    select.replaceChildren(...voices.map(v=>new Option((names[v] || v)+' · '+v,v)));if(voices.includes(current))select.value=current;
    result.textContent=`${voices.length} installed Kokoro voices available.`;
  });
  panel.querySelector('#edge-voice-list').onchange = e => { if(e.target.value) form.elements.namedItem('edge_voice').value=e.target.value; };
  async function renderPreview(slot) {
    const response = await fetch('/api/voice-preview', {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({
      text:panel.querySelector('#voice-preview-text').value,emotion:panel.querySelector('#preview-emotion').value,provider:form.elements.namedItem('tts').value,
      voice:form.elements.namedItem(({windows:'windows_voice',edge:'edge_voice',kokoro:'kokoro_voice'})[form.elements.namedItem('tts').value]||'windows_voice').value,
      rate:Number(form.elements.namedItem('voice_rate').value),pitch:Number(form.elements.namedItem('voice_pitch').value)})});
    if (!response.ok) throw Error((await response.json()).error || 'Voice preview failed.');
    const blob = await response.blob();
    if (previewUrls.has(slot)) URL.revokeObjectURL(previewUrls.get(slot));
    const url = URL.createObjectURL(blob);
    previewUrls.set(slot, url);
    const player = players[slot === 'a' ? 0 : 1];
    player.src = url;
    const download = panel.querySelector('#download-' + slot);
    download.href = url;
    download.download = 'riruru-' + slot + (blob.type === 'audio/mpeg' ? '.mp3' : '.wav');
    download.hidden = false;
    await player.play();
    await drawWaveform(panel.querySelector("#wave-" + slot), blob, player);
  }
  for (const [id, slot] of [['preview-voice','a'], ['preview-b','b']]) {
    const button = panel.querySelector('#' + id);
    button.onclick = () => void run(async () => {
      button.disabled = true;
      try { await renderPreview(slot); } finally { button.disabled = false; }
    });
  }
  panel.querySelector('#design-generate').onclick = () => void run(async () => {
    const description = panel.querySelector('#design-description').value;
    const candidates = await call('/api/voice-design', {description});
    const list = panel.querySelector('#design-results');
    list.replaceChildren();
    for (const candidate of candidates) {
      const player = document.createElement('audio');
      player.controls = true;
      player.src = 'data:audio/mpeg;base64,' + candidate.audio;
      const save = document.createElement('button');
      save.type = 'button';
      save.textContent = 'Save this candidate to ElevenLabs';
      save.onclick = () => void run(async () => {
        const {voice} = await call('/api/voice-design/save', {id:candidate.id,description,name:panel.querySelector('#design-name').value});
        form.elements.namedItem('eleven_voice').value = voice;
        form.elements.namedItem('tts').value = 'elevenlabs';
        result.textContent = 'Voice created. Save settings to use it for conversation.';
      });
      list.append(player,save);
    }
  });
  const bindingKey = 'riruru.voiceBindings.v1';
  const bindings = () => JSON.parse(localStorage.getItem(bindingKey) || '{}');
  const chosen = () => panel.querySelector('#voice-profiles').value;
  panel.querySelector('#link-voice').onclick = () => void run(async () => {
    if (!chosen()) throw Error('Choose a saved profile first.');
    const preset = window.RiruruStudio.getPreset();
    await call('/api/voice-profile/select',{id:chosen()});
    localStorage.setItem(bindingKey,JSON.stringify({...bindings(),[preset]:chosen()}));
    result.textContent = 'Linked voice to ' + preset;
  });
  panel.querySelector('#unlink-voice').onclick = () => void run(async () => {
    const data = bindings(); delete data[window.RiruruStudio.getPreset()];
    localStorage.setItem(bindingKey,JSON.stringify(data)); result.textContent='Voice unlinked.';
  });
  let restoring = Promise.resolve();
  function restoreBinding(preset) {
    restoring = restoring.then(()=>run(async()=>{
      const id = bindings()[preset];
      if(id) await call('/api/voice-profile/select',{id});
    }));
  }
  addEventListener('riruru:preset',e=>restoreBinding(e.detail));
  addEventListener('riruru:ready',e=>restoreBinding(e.detail.getPreset()));
  panel.querySelector('#export-profile').onclick=()=>void run(async()=>{
    const row=(await call('/api/voice-profiles')).find(p=>p.id===chosen());
    if(!row)throw Error('Choose a profile first.');
    const url=URL.createObjectURL(new Blob([JSON.stringify({version:1,name:row.name,settings:row.settings},null,2)],{type:'application/json'}));
    const link=document.createElement('a');link.href=url;link.download='riruru-voice.json';link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  });
  panel.querySelector('#import-profile').onchange=e=>void run(async()=>{
    const file=e.target.files[0];if(!file)return;
    if(file.size>20000)throw Error('Voice profile exceeds 20 KB.');
    const row=JSON.parse(await file.text());
    if(row.version!==1)throw Error('Unsupported voice profile version.');
    await call('/api/voice-profile/save',{name:row.name,settings:row.settings});await refreshProfiles();e.target.value='';
  });
  async function refreshProfiles() {
    const profiles=await call('/api/voice-profiles'), select=panel.querySelector('#voice-profiles');
    select.replaceChildren(new Option('Choose a saved profile',''),...profiles.map(p=>new Option(p.name,p.id)));
  }
  panel.querySelector('#refresh-voice-profiles').onclick=()=>void run(refreshProfiles);
  panel.querySelector('#save-voice-profile').onclick=()=>void run(async()=>{
    const settings={};for(const key of ['tts','windows_voice','edge_voice','kokoro_voice','voice_rate','voice_pitch']){
      const input=form.elements.namedItem(key);settings[key]=input.type==='range'?Number(input.value):input.value;
    }
    await call('/api/voice-profile/save',{name:panel.querySelector('#voice-profile-name').value,settings});
    await refreshProfiles();result.textContent='Voice profile saved on this device.';
  });
  panel.querySelector('#select-voice-profile').onclick=()=>void run(async()=>{
    const profile=await call('/api/voice-profile/select',{id:panel.querySelector('#voice-profiles').value});
    for(const [key,value] of Object.entries(profile.settings)){
      const input=form.elements.namedItem(key);
      if(input instanceof HTMLSelectElement && ![...input.options].some(o=>o.value===value))input.add(new Option(value,value));
      input.value=value;
    }
    result.textContent='Voice selected. Changes apply between turns.';
  });
  panel.querySelector('#delete-voice-profile').onclick=()=>void run(async()=>{
    await call('/api/voice-profile/delete',{id:panel.querySelector('#voice-profiles').value});await refreshProfiles();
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
    const fingerprint = document.createElement('p');
    fingerprint.textContent = 'Compare this certificate SHA-256 fingerprint with the certificate shown on your phone before pairing: ' + data.certificateSha256;
    target.append(qr, link, fingerprint);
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
    for (const key of ['tts','edge_voice','windows_voice','kokoro_voice','voice_rate','voice_pitch']) form.elements.namedItem(key).disabled = state.mode === 'live';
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
          if (input.name === 'pronunciations') input.value = JSON.stringify(value);
          else if (input.type === 'checkbox') input.checked = value;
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
