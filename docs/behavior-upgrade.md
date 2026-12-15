# Riruru emotion and behavior implementation report

Implemented and tested on 4 December 2026. This extends the existing application and Crimson Orchid model; it does not replace the avatar, skeleton, wardrobe, voice identity, or assistant command handlers.

## Use

From the project directory:

```powershell
.\.venv\Scripts\python.exe main.py --lite
```

Open http://127.0.0.1:8080/?preview=composite&lite=1 and click **Greet Riruru**. The **Emotion & Behavior Studio** is at the lower left. Expand its sections to preview expressions and gestures or adjust settings. Save behavior and personality to retain changes between sessions. Return to automatic restores conversational expression selection. Speech test text uses the existing voice; it requires the running voice companion rather than studio-only mode.

## Implemented

- Local interpretation of 28 categories of textual emotional cues, simultaneous emotions, evidence, confidence, simple negation, third-person statements, sarcasm markers and recent-turn continuity. Interpretations remain uncertain hypotheses. The existing LLM receives these cues and conversational history.
- A persistent simulated mood with bounded intensity, gradual blending, elapsed-time decay and recovery. Diagnostics expose energy, curiosity, playfulness, confidence, calmness, excitement, engagement and focus. These describe simulated character behavior, not consciousness.
- Fifteen persistent personality traits influence the model prompt; expressiveness, sensitivity, energy, playfulness, seriousness, curiosity and shyness also affect procedural animation. Voice expressiveness scales supported delivery adjustments without changing speaker IDs.
- Fifty-five capability-filtered expression variations on the actual Orchid face. These are combinations of existing morphs, not 55 new independently authored shapes. Runtime bindings expose existing surprise, eyebrow raise/furrow, mouth-corner and lip-press targets omitted from the original VRM expression groups. Original model bytes remain unchanged.
- Smooth facial interpolation, subtle micro-expressions, randomized and occasional double blinks, eye contact and cursor tracking, bounded gaze, thinking gaze and temporary gaze avoidance.
- Listening, thinking, speaking and idle behavior, interruption-to-listening, breathing, weight shifts, finger movement and six bounded procedural gesture previews: nod, shake, wave, shrug, think and celebrate. Existing walk, sit, full-body, face and orbit modes remain available.
- Windows SAPI native viseme timestamps accompany each generated sentence. The browser uses actual audio playback time to select supported vowel/closure shapes. Silence suppresses mouth movement. Providers without timestamps use measured audio energy and spectral information; the previous evenly distributed letter guesses were removed.
- Audio and mouth interruption, including streamed source cancellation, stale-request suppression and sentence sidecar cleanup. A regression test covers interruption while an old audio request is in flight.
- Opt-in local acoustic metrics: energy, approximate pitch, pauses and transcription-based speaking rate. They are contextual metrics rather than a validated speech-emotion classifier. No additional microphone recording is started by this option.
- Optional local camera face-presence analysis, initiated only by the Enable camera button and the browser permission prompt. Native FaceDetector is used when available; otherwise the local OpenCV endpoint processes small snapshots without storing them. An activity indicator and Disable camera stop the tracks and analysis timer. Pending camera requests are cancelled safely. Synthetic video was used for automated testing.
- Opt-in emotional cue memory: timestamped confidence summaries, 24-hour expiry, review, correction and deletion. Raw messages, images and audio are not saved in this new emotional-memory file. Existing conversation history and factual memory retain their existing behavior and controls.
- Check-ins respect do-not-disturb, quiet hours, configured frequency and proactivity. Existing explicit reminders keep their scheduled behavior. New behavior settings do not enable check-ins automatically.
- Lightweight, balanced and high rendering resolution modes, tunable breathing/idle/gesture/eye/face/lip controls, and diagnostics. Lite mode retains the 30-FPS rendering cap.

## Actual model inventory

The loaded Crimson Orchid has 52 humanoid bones, including jaw, eyes and fingers, and 274 spring joints. It has no embedded animation clips. Existing registered expressions included five vowels, blink, left/right blink, happy, angry, sad and relaxed. The face also contains authored Japanese-named mouth, brow and eye morphs. Runtime bindings use their actual dictionary entries and are omitted on models that lack them.

## Verification

- 53 Python tests passed, including 10 new behavior regressions covering mixed cues, uncertainty, structured instruction validation, decay, personality persistence, opt-in memory, acoustic privacy and quiet hours.
- All 9 studio tests and TypeScript/build checks passed, including the new speech interruption race regression. Responsive studio controls passed at 442×760 and 1280×820.
- Live configured LLM test passed with an excited-but-nervous coding question, isolated history and memory, a structured excitement/nod response and no spoken metadata.
- Actual Windows speech produced native timing events. Rendered-model tests verified playback-clock visemes, nonzero mouth morphs, interruption and closed mouth after stopping.
- All 55 advertised expression variations changed actual mesh morph weights. Neutral, happy, shy and thoughtful screenshots were captured; happy and shy rendered faces were visually inspected. These remain subtle, blended expressions.
- Gesture dispatch, saved personality controls, mobile companion controls and synthetic camera enable/disable passed browser checks.
- Wardrobe, hairstyles, footwear, independent iris colors, simultaneous accessories, imported wearable persistence, rejection of incompatible assets and genuine VRM export/reimport passed existing browser acceptance tests. No browser errors were reported. That run measured approximately 31.3 rendered FPS in headless Lite mode; this is not a hardware-wide frame-rate guarantee.
- Local keyword cue analysis averaged approximately 0.058 milliseconds per sample over 1,000 iterations in this environment.

Commands:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -q
npm test --prefix client/studio
npm run build --prefix client/studio
npm run test:ui --prefix client/studio
uv run --offline --isolated --no-project --python 3.12 --with playwright python tools/verify_companion_browser.py
uv run --offline --isolated --no-project --python 3.12 --with playwright python tools/verify_orchid_studio.py
.\.venv\Scripts\python.exe tools/verify_behavior_backend.py
```

The last command calls the configured LLM; the browser voice check uses actual installed Windows speech. Browser tests require Playwright and installed Edge. Local model files remain required.

## Remaining limitations and asset work

This is a working extension, not every advanced capability in the production brief. Emotional inference is primarily lexical and conversational, not a validated psychological model. Sarcasm, indirect speech and unsupported languages can remain uncertain. Acoustic processing does not reliably identify feelings.

Camera awareness currently detects face presence only. MediaPipe landmarks, reliable head-pose/gaze estimation, smile tracking and gesture recognition are not implemented. A physical-camera and real-user microphone session still needs user testing; automation used synthetic camera frames and a waiting microphone stub.

The 55 face variations share a limited set of authored morphs and are not equally anatomically distinct. There are no validated F/V lip-to-teeth, tongue-contact consonant, isolated cheek, nose or asymmetric mouth-corner controls in this implementation. An accurate cross-language forced aligner is not included. Windows uses its engine timing; Kokoro, streaming Live audio and other providers without articulation timestamps use the fallback. Native emotional acting, whispering and realistic laughter are provider-dependent and are not claimed for Windows or Kokoro.

The six gestures are conservative procedural movements, not motion-captured folding arms, realistic stretching, hair/clothing adjustment or full hand-to-chin IK. Existing walking and sitting remain procedural. Spatial object-directed gaze and camera gaze tracking are not implemented.

To extend the face in Blender: work on a copy of the original VRM; keep Basis, vertex order, rig and current shape keys; author and visually validate the missing shapes; create matching VRM expression bindings; export a separate VRM; reload it and rerun expression, interruption, wardrobe and export tests. Do not overwrite the source model or generate unvalidated shape keys programmatically.

## Files changed for this upgrade

- `riko/behavior.py`: cue recognition, state, personality, memory, acoustic metrics, local presence, voice delivery.
- `riko/llm.py`, `riko/runtime.py`: context, validated response instructions, persistence and HUD snapshots.
- `riko/asr.py`, `riko/memory.py`: opt-in recording analysis and respectful check-in scheduling.
- `riko/tts.py`, `riko/voice_kokoro.py`, `riko/viewer.py`: native timing transport, delivery, sidecars and behavior endpoints.
- `client/behavior.js`: model capability mapping and Behavior Studio.
- `client/avatar.js`, `client/studio/performance.js`: model/controller integration and layered animation.
- `client/studio/speech.js`, `client/companion.js`, `client/hud.js`: clock-driven articulation and interruption.
- `client/studio/build.mjs`, generated `client/studio/dist/vrm.js`: runtime expression exports.
- `tests/test_behavior.py`, `client/studio/tests/speech.test.mjs`: regressions.
- `tools/verify_companion_browser.py`, `tools/verify_behavior_backend.py`: actual model/audio and live LLM checks.
- `README.md`, `docs/behavior-upgrade.md`: usage and this implementation report.

Earlier uncommitted studio and compatibility repairs remain in the workspace. No commit or push was requested for this upgrade.
