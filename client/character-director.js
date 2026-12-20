/** Coordinates conversation and optional activity motion on the existing stage. */
export function createCharacterDirector(applyMotion) {
  let activity = null;
  let status = 'idle';
  let voicePlaying = false;
  let applied = null;
  let hadActivity = false;
  let manualOverride = false;
  const busy = ['speaking', 'listening', 'thinking'];
  function update() {
    if (!activity?.active) {
      if (hadActivity && !manualOverride && applied !== 'idle') applyMotion('idle');
      applied = null;
      hadActivity = false;
      return;
    }
    hadActivity = true;
    if (manualOverride) return;
    const desired = voicePlaying || busy.some(word => status.startsWith(word)) ? 'idle' : activity.motion;
    if (!['idle', 'walk', 'sit'].includes(desired) || desired === applied) return;
    applyMotion(desired);
    applied = desired;
  }
  return {
    ingest(next) {
      if (next.activity !== undefined) {
        if (next.activity?.active && (!activity?.active || next.activity.pose !== activity.pose)) manualOverride = false;
        activity = next.activity;
      }
      if (next.status !== undefined) status = String(next.status).toLowerCase();
      if (next.voicePlaying !== undefined) voicePlaying = !!next.voicePlaying;
      update();
    },
    manual(motion) {
      if (typeof motion !== 'string') return;
      manualOverride = true;
      applied = null;
    },
    snapshot() { return { activity: activity?.pose || null, status, voicePlaying, applied, manualOverride }; }
  };
}
