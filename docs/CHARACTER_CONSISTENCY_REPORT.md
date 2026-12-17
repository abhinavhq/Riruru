# Character consistency — Harmony baseline

The configured Crimson Orchid avatar is used by the local viewer when the local-only model exists. `client/avatar.js` loads the selected VRM, and the Python runtime publishes behavior/voice state to the HUD. The bundled studio VRM is a different fallback when the restricted composite is unavailable. No live comparison of face, voice, personality or expression across desktop, phone and browser was performed. There is no native Android or browser extension character implementation to compare.
