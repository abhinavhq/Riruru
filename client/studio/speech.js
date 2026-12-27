// The Python companion supplies the audio. Analyser bands also work with externally driven visemes.
export function connectSpeech(voice, button, performance, hud) {
  let context, analyser, samples, spectrum;
  let polling = false, lastPeak = 0.05, external = null, timings = [], currentId=null, cancelledId=null, stopRevision=0, clipRevision=0;
  let liveEnd = 0, liveReset, liveNodes = [];
  const pageId = crypto.randomUUID();
  const quiet = { level: 0, aa: 0, ee: 0, ih: 0, oh: 0, ou: 0 };
  function report(id, state) {
    return fetch('/done?' + new URLSearchParams({ id, state }), { method: 'POST' }).catch(() => {});
  }
  async function poll() {
    let nextDelay = 250;
    const revision=stopRevision;
    try {
      const response = await fetch('/next', { cache: 'no-store', headers:{'X-Riruru-Audio-Owner':pageId} });
      if (!response.ok) throw new Error('Audio server unavailable');
      const { audio, id, visemes: cues, live, liveReset: reset, streaming, owner } = await response.json();
      if(revision!==stopRevision){if(audio)await report(id,'failed');setTimeout(poll,nextDelay);return;}
      if (owner === false) {
        button.textContent = 'Click to use audio here';
        setTimeout(poll, 1000);
        return;
      }
      if (streaming) nextDelay = 80;
      if (reset !== undefined && reset !== liveReset) {
        for (const node of liveNodes) { try {node.stop();} catch {} }
        liveNodes = []; liveEnd = 0; liveReset = reset;
      }
      for (const packet of live || []) {
        const bytes = Uint8Array.from(atob(packet), c => c.charCodeAt(0));
        const data = new DataView(bytes.buffer), length = Math.floor(bytes.length / 2);
        const buffer = context.createBuffer(1, length, 24000), channel = buffer.getChannelData(0);
        for (let i=0;i<length;i++) channel[i] = data.getInt16(i*2, true) / 32768;
        const node = context.createBufferSource();
        node.buffer = buffer; node.connect(analyser); liveNodes.push(node);
        liveEnd = Math.max(context.currentTime + .035, liveEnd);
        node.start(liveEnd); liveEnd += buffer.duration;
        node.onended = () => {liveNodes = liveNodes.filter(x => x !== node);node.disconnect();};
      }
      if (audio && id!==cancelledId) {
        const clip=++clipRevision;
        let completed=false;
        currentId=id;
        timings=Array.isArray(cues)?cues.filter(c=>Number.isFinite(c.start)&&Number.isFinite(c.end)&&c.start>=0&&c.end>c.start&&['aa','ee','ih','oh','ou','closed'].includes(c.name)):[];
        const complete=state=>{
          if (completed || clip!==clipRevision) return;
          completed=true;
          timings=[];currentId=null;external=null;
          void report(id,state);
        };
        voice.onended = () => complete('finished');
        voice.onerror = () => {
          console.warn('Riruru avatar audio could not play', voice.error?.message || voice.error?.code);
          button.textContent = 'Avatar audio failed · Retry audio';
          complete('failed');
        };
        voice.src = audio;
        try {
          await voice.play();
          if (revision !== stopRevision || id === cancelledId) {
            voice.pause();
            complete('failed');
          } else await report(id, 'playing');
        } catch (error) {
          console.warn('Riruru avatar audio playback was blocked', error);
          button.textContent = 'Avatar audio blocked · Retry audio';
          complete('failed');
        }
      }
      if (!audio) button.textContent = 'Audio ready · Greet Riruru';
    } catch {
      button.textContent = 'Connecting audio…';
      nextDelay = 1500;
    }
    setTimeout(poll, nextDelay);
  }
  button.textContent = 'Greet Riruru';
  button.disabled = false;
  button.onclick = async () => {
    performance.greet();
    if (hud.state === 'Studio preview') return;
    try {
      if (!context) {
        context = new AudioContext();
        analyser = context.createAnalyser();
        analyser.fftSize = 1024;
        context.createMediaElementSource(voice).connect(analyser);
        analyser.connect(context.destination);
        samples = new Float32Array(analyser.fftSize);
        spectrum = new Uint8Array(analyser.frequencyBinCount);
      }
      await context.resume();
      const claim = await fetch('/api/audio-claim', {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:pageId})});
      if (!claim.ok) throw new Error(`Audio claim failed (${claim.status})`);
    } catch {
      button.textContent = 'Retry audio';
      return;
    }
    if (!polling) { polling = true; poll(); }
  };
  function sample() {
    if (external) return external;
    if (!analyser || (voice.paused && context.currentTime >= liveEnd)) return quiet;
    analyser.getFloatTimeDomainData(samples);
    let power = 0;
    for (const s of samples) power += s * s;
    const level = Math.sqrt(power / samples.length);
    // Silence is authoritative, even inside a long decoded speech file.
    if(level<.008)return quiet;
    lastPeak = Math.max(0.05, lastPeak * 0.995, level);
    const open = Math.min(1, level / lastPeak);
    analyser.getByteFrequencyData(spectrum);
    const energy = hz => spectrum[Math.round(hz * analyser.fftSize / context.sampleRate)] / 255;
    const round = Math.max(0, Math.min(1, 0.5 + energy(450) - energy(1800)));
    const cue=timings.find(c=>voice.currentTime>=c.start&&voice.currentTime<c.end);
    if(cue)return cue.name==='closed'?{...quiet,level}:{...quiet,level,[cue.name]:open*.78};
    // No provider timestamps: language-independent audio envelope/formant proxy.
    // This is approximate articulation, never claimed to be forced alignment.
    return { level, aa: open * (0.71 - round * 0.43), ee: open * (1 - round) * 0.32,
      ih: open * energy(2200) * 0.12, oh: open * round * 0.42, ou: open * round * 0.12 };
  }
  function lipSync(values) {
    if (values == null) { external = null; return; }
    external = {};
    for (const key of Object.keys(quiet)) {
      const weight = Number(values[key] ?? 0);
      external[key] = Number.isFinite(weight) ? Math.max(0, Math.min(1, weight)) : 0;
    }
    external.level ||= Math.max(...Object.values(external));
  }
  function stop(){
    stopRevision++;clipRevision++;
    performance.interrupt();
    cancelledId=currentId;external=null;timings=[];
    voice.pause();
    if (currentId) void report(currentId, 'failed');
    currentId=null;
    for(const node of liveNodes){try{node.stop();}catch{}}
    liveNodes=[];liveEnd=0;
  }
  addEventListener('riruru:interrupt',stop);
  voice.addEventListener('pause',()=>{external=null;});
  return { sample, lipSync,stop, diagnostics: () => ({
    context: context?.state, paused: voice.paused, time: voice.currentTime,
    duration: Number.isFinite(voice.duration) ? voice.duration : null, amplitude: sample().level,
    mode:timings.length?'provider-timestamps':'audio-envelope-formant-fallback',queuedLive:liveNodes.length
  }) };
}
