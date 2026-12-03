export function mountReferenceEditor(form, call, run, result) {
  const section = document.createElement('details');
  section.innerHTML = `<summary>GPT-SoVITS reference recording</summary>
    <label>Recording<input type="file" accept="audio/*"></label>
    <audio controls></audio>
    <label>Start in seconds<input type="number" min="0" step=".01" value="0"></label>
    <label>End in seconds<input type="number" min="3" step=".01" value="6"></label>
    <label><input type="checkbox"> I own this recording or have permission to use this voice</label>
    <button type="button">Trim and import recording</button>
    <input type="hidden" name="reference_id">
    <label>Reference transcript<input name="reference_text" maxlength="120"></label>
    <label>Reference language<select name="reference_language"></select></label>
    <label>Speech language<select name="speech_language"></select></label>`;
  form.append(section);
  for (const select of section.querySelectorAll('select')) {
    const codes = select.name === 'speech_language' ? ['auto','en','ja','ko','zh'] : ['en','ja','ko','zh'];
    for (const code of codes) select.add(new Option(code, code));
  }
  const [file,start,end,consent] = section.querySelectorAll('input');
  const player = section.querySelector('audio');
  let url;
  file.onchange = () => {
    if (url) URL.revokeObjectURL(url);
    if (file.files[0]) player.src = url = URL.createObjectURL(file.files[0]);
  };
  section.querySelector('button').onclick = () => void run(async () => {
    if (!consent.checked || !file.files[0]) throw Error('Choose an authorized recording and confirm permission.');
    if (file.files[0].size > 20_000_000) throw Error('Choose a recording under 20 MB.');
    const context = new AudioContext();
    let audio;
    try { audio = await context.decodeAudioData(await file.files[0].arrayBuffer()); }
    finally { await context.close(); }
    const from = start.valueAsNumber, to = end.valueAsNumber;
    if (![from,to].every(Number.isFinite) || from < 0 || to > audio.duration || to-from < 3 || to-from > 10)
      throw Error('Select 3–10 seconds within the recording.');
    const offline = new OfflineAudioContext(1, Math.round((to-from)*24000), 24000);
    const source = offline.createBufferSource(); source.buffer = audio;
    source.connect(offline.destination); source.start(0,from,to-from);
    const samples = (await offline.startRendering()).getChannelData(0);
    const bytes = new Uint8Array(44+samples.length*2), view = new DataView(bytes.buffer);
    const tag=(offset,s)=>bytes.set(new TextEncoder().encode(s),offset);
    tag(0,'RIFF'); view.setUint32(4,bytes.length-8,true); tag(8,'WAVEfmt ');
    view.setUint32(16,16,true); view.setUint16(20,1,true); view.setUint16(22,1,true);
    view.setUint32(24,24000,true); view.setUint32(28,48000,true);
    view.setUint16(32,2,true); view.setUint16(34,16,true); tag(36,'data'); view.setUint32(40,bytes.length-44,true);
    samples.forEach((x,i)=>view.setInt16(44+i*2,Math.max(-1,Math.min(1,x))*32767,true));
    let binary=''; for(let i=0;i<bytes.length;i+=8192) binary+=String.fromCharCode(...bytes.subarray(i,i+8192));
    const saved=await call('/api/voice-reference',{authorized:true,wav:btoa(binary)});
    form.elements.reference_id.value=saved.id;
    result.textContent='Imported '+saved.seconds.toFixed(2)+' seconds. '+(saved.clipped?'Clipping detected. ':'')+'Enter the transcript and save settings.';
  });
}
