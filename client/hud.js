/** Local display controls for the Riruru avatar preview. */
export function setupHud(canvas) {
  const panel = document.getElementById('media-stage');
  const status = document.getElementById('assistant-status');
  const notice = document.getElementById('hud-notice');
  const inspect = document.getElementById('inspect-frame');
  const watchScreen = document.getElementById('watch-screen');
  const watchPresence = document.getElementById('watch-presence');
  const hud = { state: 'Starting', emotion: {}, mediaVisible: false, voiceLevel: document.getElementById('voice-level') };
  let stream;
  let fileUrl;
  let revision = -1;
  let notificationId;
  let voiceStop;
  let screenTimer;
  let presenceTimer;
  let recognized = false;
  let cameraActive = false;
  let analyzing = false;

  function clear() {
    stream?.getTracks().forEach(track => track.stop());
    stream = null;
    panel.replaceChildren();
    if (fileUrl) URL.revokeObjectURL(fileUrl);
    fileUrl = null;
    panel.hidden = true;
    canvas.style.visibility = '';
    hud.mediaVisible = false;
    inspect.disabled = true;
    clearInterval(screenTimer);
    watchScreen.checked = false;
    watchScreen.disabled = true;
    clearInterval(presenceTimer);
    watchPresence.checked = false;
    watchPresence.disabled = true;
    recognized = false;
    cameraActive = false;
  }

  function show(element) {
    panel.replaceChildren(element);
    panel.hidden = false;
    canvas.style.visibility = 'hidden';
    hud.mediaVisible = true;
    inspect.disabled = !['VIDEO', 'IMG'].includes(element.tagName);
  }

  function video() {
    const node = document.createElement('video');
    node.muted = true;
    node.playsInline = true;
    node.autoplay = true;
    node.controls = true;
    return node;
  }

  function render(display) {
    if (display.revision === revision) return;
    revision = display.revision;
    clear();
    if (display.mode === 'youtube' && /^[\w-]{11}$/.test(display.source)) {
      const frame = document.createElement('iframe');
      frame.title = display.title || 'YouTube video';
      frame.allow = 'autoplay; fullscreen; encrypted-media';
      frame.referrerPolicy = 'strict-origin-when-cross-origin';
      frame.src = 'https://www.youtube-nocookie.com/embed/' + display.source + '?autoplay=1&mute=1';
      show(frame);
    } else if (display.mode === 'video' && /^https?:\/\//i.test(display.source)) {
      const node = video();
      node.src = display.source;
      show(node);
    }
  }

  document.getElementById('show-avatar').addEventListener('click', clear);
  const picker = document.getElementById('local-video');
  picker.addEventListener('change', () => {
    const file = picker.files[0];
    if (!file) return;
    clear();
    fileUrl = URL.createObjectURL(file);
    const node = video();
    node.src = fileUrl;
    show(node);
    picker.value = '';
  });
  const imagePicker = document.getElementById('local-image');
  imagePicker.addEventListener('change', () => {
    const file = imagePicker.files[0];
    if (!file) return;
    clear();
    fileUrl = URL.createObjectURL(file);
    const image = document.createElement('img');
    image.src = fileUrl;
    image.alt = 'Selected image';
    image.style.cssText = 'width:100%;height:100%;object-fit:contain';
    show(image);
    imagePicker.value = '';
  });

  async function previewCapture(capture, screen = false) {
    try {
      const selected = await capture();
      clear();
      stream = selected;
      const node = video();
      node.srcObject = stream;
      node.controls = false;
      for (const track of stream.getTracks()) {
        track.addEventListener('ended', () => {
          if (stream === selected) clear();
        });
      }
      show(node);
      watchScreen.disabled = !screen;
      watchPresence.disabled = screen;
      cameraActive = !screen;
    } catch (error) {
      console.warn('Capture unavailable', error);
    }
  }
  document.getElementById('show-screen').addEventListener('click', () =>
    previewCapture(() => navigator.mediaDevices.getDisplayMedia({ video: true, audio: false }), true));
  document.getElementById('show-camera').addEventListener('click', () =>
    previewCapture(() => navigator.mediaDevices.getUserMedia({ video: true, audio: false })));

  async function analyzeFrame(task, background = false) {
    const frame = panel.querySelector('video, img');
    const width = frame?.videoWidth || frame?.naturalWidth;
    const height = frame?.videoHeight || frame?.naturalHeight;
    if (!width || !height || analyzing) return;
    if (['enroll', 'recognize'].includes(task) && !cameraActive) {
      notice.hidden = false;
      notice.textContent = 'Start the camera preview first.';
      return;
    }
    analyzing = true;
    const surface = document.createElement('canvas');
    const scale = Math.min(1, 900 / Math.max(width, height));
    surface.width = Math.max(1, Math.round(width * scale));
    surface.height = Math.max(1, Math.round(height * scale));
    if (!background) {
      notice.hidden = false;
      notice.textContent = 'Analyzing the selected frame locally…';
    }
    inspect.disabled = true;
    try {
      surface.getContext('2d').drawImage(frame, 0, 0, surface.width, surface.height);
      const image = surface.toDataURL('image/jpeg', 0.8).split(',')[1];
      const response = await fetch('/vision', {
        method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({image, task})
      });
      const result = await response.json();
      if (!panel.contains(frame)) return;
      if (!background || result.error || (result.answer?.startsWith('Welcome back') && !recognized)) {
        notice.hidden = false;
        notice.textContent = result.answer || result.error || 'No vision result.';
      }
      if (background) recognized = Boolean(result.answer?.startsWith('Welcome back'));
    } catch {
      notice.textContent = 'This frame could not be read. Try a screen or camera preview.';
    } finally {
      analyzing = false;
      inspect.disabled = !panel.querySelector('video, img');
    }
  }
  inspect.addEventListener('click', () => analyzeFrame(document.getElementById('vision-task').value));
  watchScreen.addEventListener('change', () => {
    clearInterval(screenTimer);
    if (watchScreen.checked) screenTimer = setInterval(() => analyzeFrame('watch'), 300_000);
  });
  watchPresence.addEventListener('change', () => {
    clearInterval(presenceTimer);
    if (watchPresence.checked) presenceTimer = setInterval(() => analyzeFrame('recognize', true), 20_000);
  });

  const theme = document.getElementById('theme-color');
  const saved = localStorage.getItem('riruru-theme');
  if (saved && /^#[\da-f]{6}$/i.test(saved)) theme.value = saved;
  function recolor() {
    document.body.style.background = 'radial-gradient(ellipse at 50% 39%, ' + theme.value + ', #29232e 57%, #14131a)';
  }
  theme.addEventListener('input', () => {
    localStorage.setItem('riruru-theme', theme.value);
    recolor();
  });
  recolor();

  async function poll() {
    try {
      const response = await fetch('/hud', { cache: 'no-store' });
      if (response.ok) {
        const payload = await response.json();
        hud.state = payload.status;
        hud.emotion = payload.emotion ?? {};
        status.textContent = hud.emotion.name && hud.emotion.name !== 'neutral'
          ? hud.state + ' · ' + hud.emotion.name
          : hud.state;
        render(payload.display);
        if (voiceStop !== undefined && payload.voiceStop !== voiceStop) {
          const voice = document.getElementById('voice');
          if (payload.voiceStop && voice.src === new URL(payload.voiceStop, location.href).href) voice.pause();
        }
        voiceStop = payload.voiceStop;
        if (payload.notification && payload.notification.id !== notificationId) {
          notificationId = payload.notification.id;
          notice.hidden = false;
          notice.textContent = payload.notification.title + ' — ' + payload.notification.text;
        }
      }
    } catch {
      status.textContent = 'Viewer disconnected';
    }
    setTimeout(poll, 600);
  }
  poll();
  return hud;
}
