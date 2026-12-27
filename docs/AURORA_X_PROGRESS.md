# Aurora X: first character workflow repair

Aurora X is a broad character roadmap. This checkpoint repairs one verified speech and mouth-cue lifecycle defect in the existing viewer. It does not establish completion of rendering, animation, voice quality, environments or release acceptance.

## Existing character baseline

- The configured default is the local-only Crimson Orchid composite, `client/models/riruru-composite.vrm` (37,071,552 bytes in this workspace). Its source assets are not cleared for redistribution; a fresh checkout uses the bundled `riruru-studio.vrm` fallback.
- `client/avatar.js` loads the selected VRM, the character behavior/performance controller, speech playback and optional studio controls. `client/studio/speech.js` uses provider viseme intervals when supplied and an approximate audio-envelope/formant fallback otherwise. `client/studio/performance.js` applies the mouth weights to the VRM expression manager.
- This change does not alter mesh geometry, face proportions, hair, eyes, default outfit, voice provider or personality.

## Defect and repair

The speech controller kept the prior clip's timed viseme list and current clip ID after playback ended or errored. An old playback callback could also report an interrupted clip as complete. Playback callbacks now belong to a clip revision, clear their cues and ID exactly once, and are ignored after Stop replaces the revision. Stop immediately clears cues and external mouth weights. This prevents old timed mouth shapes from carrying into the next clip.

## Verification

| Check | Result |
| --- | --- |
| Focused speech lifecycle tests | 3 passed, including completion/interrupt regression |
| Python suite | 172 passed |
| Studio JavaScript suite | 25 passed |
| Studio TypeScript/build | Passed |
| `node --check client/studio/speech.js` | Passed |
| Local viewer | `main.py --studio --no-browser` printed its private URL, but both the browser and a separate localhost request timed out; no screenshot or rendered-avatar observation was obtained |

No real voice, facial animation, lip synchronization quality, frame rate, CPU/GPU load or physical microphone result was measured. The tests use mocked browser audio and local server paths. No new asset or dependency was added. Asset rights and hardware acceptance remain open.

Later Veritas follow-up: launching the studio outside command isolation made the private viewer reachable in the in-app browser. Crimson Orchid rendered and Face/Walk/Idle controls responded in a short visual check. This resolves the earlier tool-session reachability problem for that check; it does not verify real speech, lip timing or sustained graphics performance. See [Veritas progress](VERITAS_PROGRESS.md).

## Next task

Diagnose why the local studio listener was unreachable in this tool session, then inspect Crimson Orchid in the actual viewer and test one real voice clip through Stop, completion and the next clip. Capture before/after images and timing only after that path works. Continue the wider Aurora X roadmap from verified defects, not the presence of UI controls.
