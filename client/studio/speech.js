// The Python companion supplies the audio. Analyser bands also work with externally driven visemes.
export function connectSpeech(voice, button, performance, hud) {
  let context, analyser, samples, spectrum;
  let polling = false, lastPeak = 0.05, external = null, letters = [];
  let liveEnd = 0, liveReset, liveNodes = [];
  const pageId = crypto.randomUUID();
  const quiet = { level: 0, aa: 0, ee: 0, ih: 0, oh: 0, ou: 0 };
  function report(id, state) {
    return fetch('/done?' + new URLSearchParams({ id, state }), { method: 'POST' }).catch(() => {});
  }
  async function poll() {
    let nextDelay = 250;
    try {
      const response = await fetch('/next', { cache: 'no-store', headers:{'X-Riruru-Audio-Owner':pageId} });
      if (!response.ok) throw new Error('Audio server unavailable');
      const { audio, id, text, live, liveReset: reset, streaming, owner } = await response.json();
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
      if (audio) {
        letters = [...(text || '').normalize('NFKD').toLowerCase().replace(/[\u0300-\u036f]/g, '')];
        voice.onended = () => report(id, 'finished');
        voice.onerror = () => report(id, 'failed');
        voice.src = audio;
        try {
          await voice.play();
          await report(id, 'playing');
        } catch {
          await report(id, 'failed');
        }
      }
      button.textContent = 'Audio ready · Greet Riruru';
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
      await fetch('/api/audio-claim', {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:pageId})});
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
    lastPeak = Math.max(0.05, lastPeak * 0.995, level);
    const open = Math.min(1, level / lastPeak);
    analyser.getByteFrequencyData(spectrum);
    const energy = hz => spectrum[Math.round(hz * analyser.fftSize / context.sampleRate)] / 255;
    const round = Math.max(0, Math.min(1, 0.5 + energy(450) - energy(1800)));
    const letter = letters.length && Number.isFinite(voice.duration)
      ? letters[Math.min(letters.length - 1, Math.floor(voice.currentTime / voice.duration * letters.length))] : '';
    const vowel = { a:'aa', e:'ee', i:'ih', o:'oh', u:'ou', y:'ih', α:'aa', ε:'ee', ι:'ih', ο:'oh', υ:'ou',
      а:'aa', е:'ee', и:'ih', о:'oh', у:'ou', ы:'ih', э:'ee', я:'aa', ю:'ou' }[letter];
    // Fuse estimated articulation with actual audio energy. Unknown scripts use audio alone.
    if (vowel) return { ...quiet, level, [vowel]: open * .78 };
    if (/[mbpмбп]/.test(letter)) return { ...quiet, level };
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
  return { sample, lipSync, diagnostics: () => ({
    context: context?.state, paused: voice.paused, time: voice.currentTime,
    duration: Number.isFinite(voice.duration) ? voice.duration : null, amplitude: sample().level
  }) };
}
