# Riruru cognitive and emotional architecture report

Implemented and verified on 4 December 2026. This extends the [behavior upgrade](behavior-upgrade.md) and retains Crimson Orchid, the customization studio, selected voice identity, existing Cerebras/Groq/provider routing and desktop command handlers.

## Using the new controls

```powershell
cd D:\riko_project-main\riko_project-main
.\.venv\Scripts\python.exe main.py --lite
```

Open http://127.0.0.1:8080/?preview=composite&lite=1, click **Greet Riruru**, then expand **Cognitive & Emotion Studio** at the lower left. Its **Cognitive & Character Studio** section contains identity, privacy, character profiles, approved memories and development. The existing expression, gesture, voice, lip-sync and awareness controls remain underneath.

1. Load character and memories. Edit fictional preferences or backstory and save cognitive settings.
2. Choose a personality preset, or tune the personality traits and save a named character profile. Profiles contain character settings, not API credentials or a new voice identity.
3. Save only memories you approve. Categories include episodic, semantic, relationship, prospective and character. Edit/delete saved records, set importance or expiry, and review proposed memories before saving them. Plans are contextual; existing reminder commands schedule notifications.
4. Development is frozen by default. Unfreeze it and save settings before approving a small trait change. History shows changes, and Reset restores the original development baseline. Each trait stays within 0.15 of that baseline.
5. Enable initiative explicitly if desired, together with existing proactive check-ins. Frequency, quiet hours and do-not-disturb remain in the Behavior controls. Requests for space snooze initiative for 30 minutes.

## Implemented systems

| Layer | Working implementation |
|---|---|
| Perception and understanding | 58 lexical cue categories, mixed emotion evidence, uncertain alternatives, continuous valence/arousal/dominance/intensity/engagement dimensions, ambiguity and intent context |
| Reasoning | Existing language-model provider integration; one response generation rather than a second reflection model |
| Structured planning | Strict Pydantic JSON protocol for speech, intent, estimated user emotion, simulated character state, bounded voice delivery, expression, gesture, gaze, memory references and proposed memories |
| Validation and execution | Unknown fields/types/ranges rejected; unsupported animation names rejected; action must be null. Generated output never executes desktop commands. Explicit user commands retain their deterministic handlers |
| Personality and identity | 22 bounded traits; fictional preferences across 15 categories; separate fictional backstory; four presets and persistent custom profiles |
| Emotional appraisal | Immediate response instructions remain separate from decaying simulated mood; configurable calm/neutral/joy baseline and responsiveness |
| Working memory | Up to 32 recent messages in RAM, bounded across sessions/paths; recent response openings help reduce repetition |
| Approved memory | SQLite categories, subject-level deduplication, explicit conflict resolution, edit/delete, expiry, importance and recency-weighted keyword retrieval; existing factual memories remain available |
| Emotional memory | Previous opt-in, confidence-labelled, expiring cue memory remains separate from approved factual memories |
| Character development | Explicit approval, freeze/unfreeze, bounded steps, total drift limits, persistent change history and reset |
| Initiative | Optional approved-plan follow-up or gentle topic suggestion, cooldown/interval, quiet hours, DND, and temporary space-request suppression |
| Reflection | Lightweight repetition checks, limited unsupported-certainty softening and calm delivery for listening/space boundaries. Flags appear in diagnostics and recent replies influence the next prompt |
| Voice and expression | Validated speed/energy influence supported delivery adjustments while retaining the selected speaker. Validated expressions, gestures and gaze feed the existing smooth VRM controller |
| State coordination | Understanding, thinking, reflecting and responding stages in the backend, plus listening/speaking/idle; manual preview and subtle animation behavior for focused, relaxed, resting and interrupted states |
| Studio and diagnostics | Functional identity, memory, profile, development and privacy controls. Inferred user emotion, simulated character mood, selected voice/animation plan, references and reflection are displayed separately |

The language model is instructed to listen when advice is not requested, respect uncertainty and requests for space, disagree constructively, maintain fictional tastes rather than adopting every user opinion, and avoid pressure, possessiveness, guilt or fabricated physical experiences. These instructions guide generative behavior; they are not a guarantee of perfect social understanding.

## Privacy and persistence

New conversations use temporary working memory by default. **Store full conversation transcripts** is opt-in; with it off, this integration does not write new full transcripts or automatically capture preferences from every turn. Existing history files and previous database content are retained, not silently erased. Explicit remember/reminder commands still perform the requested saves.

Approved cognitive memories and profiles use the existing local SQLite database. Proposed memories remain temporary until approved. Emotional inference storage stays separately opt-in with its existing expiry. Camera and microphone awareness remain separately controlled; no new camera or microphone access was introduced. Existing optional vector retrieval can still be enabled through the existing semantic-memory setting.

Character preferences and backstory are fictional configuration. Inferred emotions retain confidence and uncertainty. No attachment score, affection reward, emotional punishment, autonomous personality drift or model-generated action execution was added.

## Tests and observed behavior

- **68 Python tests passed**, including 15 new cognitive tests. New coverage includes strict schema rejection, mixed dimensions, ambiguity/sarcasm markers, listening/help/space intent, approved-memory conflicts and deletion, expiry, reference validation, opt-in transcripts, presets/profiles, bounded development/reset, uncertainty reflection and initiative privacy.
- A 25-turn integration regression kept context bounded, preserved personality settings and wrote no unapproved transcript or cognitive memories. Concurrent duplicate approvals consolidated into one record.
- **9 studio tests passed**, including stale-audio interruption protection. TypeScript/build checks passed. Installed Python dependency compatibility checks passed.
- Responsive studio controls passed at 442×760 and 1280×820.
- A live configured-provider response passed the strict protocol and produced spoken text with a valid calm/nod/relaxed plan.
- A browser test combined a real AI conversation, an approved Python project memory, validated response metadata, actual Windows speech and the rendered Crimson Orchid mouth animation. The response referenced the retrieved memory; generated action remained null.
- Browser controls verified approved-memory creation, character profile save/select, opt-in transcript default and frozen-development rejection.
- All **55 supported expression blends** changed actual mesh morph weights. Native Windows viseme playback and speech interruption continued to pass. Camera privacy checks used synthetic video only.
- Existing wardrobe, hairstyle, footwear, iris, accessory, wearable import/persistence, incompatible-asset rejection and actual VRM export/reimport checks passed with no browser errors. The regression run measured approximately **31 FPS in headless Lite mode**; actual performance varies with hardware and workload.

Reproduce with:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -q
npm test --prefix client/studio
npm run build --prefix client/studio
npm run test:ui --prefix client/studio
uv run --offline --isolated --no-project --python 3.12 --with playwright python tools/verify_companion_browser.py
uv run --offline --isolated --no-project --python 3.12 --with playwright python tools/verify_orchid_studio.py
.\.venv\Scripts\python.exe tools/verify_behavior_backend.py
```

The companion browser and backend checks use the configured chat provider, so they need its credentials/network and may consume its existing quota. They use isolated test memory. Browser tests require Playwright, installed Edge and local model assets.

## Remaining limitations

- This is a bounded computational character architecture, not consciousness, human cognition or perfect emotion recognition. Lexical cues are heuristic, and the generative model remains responsible for broader slang, cultural nuance, mixed-language meaning and implied intent. Confidence is not a calibrated psychological measurement.
- Reflection is a small deterministic quality check, not a full factual contradiction detector or independent reasoning model. Suggested memories can still be mistaken; approval and editing remain necessary.
- Newly approved memory retrieval is relevance/recency/importance-weighted keyword matching, not a new embedding database. Existing optional local semantic retrieval remains separate. There is no automatic multi-document memory summarizer or uncontrolled preference evolution.
- Character development is user-approved bounded editing, not autonomous learning from every conversation. Initiative currently offers approved-plan follow-up or a gentle suggestion, not continuously generated autonomous activities.
- Structured chat replies are generated as complete validated packets. This upgrade does not add token streaming; existing sentence-ahead TTS and optional Live audio remain their own paths. Optional Gemini Live does not use this full structured chat pipeline.
- Camera analysis remains local face presence rather than MediaPipe landmarks, smile/head-pose inference or visual emotion recognition. Acoustic metrics remain approximate, not a trained emotion classifier. A real-user physical microphone/webcam session was not claimed as automated verification.
- Existing VRM and voice limitations still apply: 55 blended variations share authored targets; no new independently sculpted consonant/cheek/nose shapes or motion-captured gestures were created. Native emotional acting, laughter and whispering are provider-dependent. Windows uses native viseme timing; providers without timing retain the audio fallback.
- No model assets were missing for the implemented tests. Additional authored morphs, validated animation clips, optional visual models and provider capabilities are needed for the remaining advanced features.

## Modified files for this extension

- `riko/cognitive.py`: central context, protocol, memory, identity/profile, reflection, development and initiative systems.
- `riko/behavior.py`: expanded traits/cues/dimensions, baseline mood and validated delivery adjustments.
- `riko/llm.py`: orchestration, strict response decoding, contextual identity/memory prompts and opt-in transcript persistence.
- `riko/runtime.py`, `riko/viewer.py`: validated cognitive settings, diagnostics and same-origin studio endpoints.
- `riko/memory.py`: configurable, consent-gated initiative scheduling.
- `client/cognitive-studio.js`: identity/privacy, profiles, approved-memory and development UI.
- `client/behavior.js`, `client/studio/performance.js`: additional traits, baseline controls, validated face plans and coordinated state behavior.
- `tests/test_cognitive.py`, `tests/test_companion.py`: new regression tests and explicit transcript opt-in in the legacy history test.
- `tools/verify_companion_browser.py`: live combined cognition/memory/voice/avatar and studio checks.
- `pyproject.toml`, `uv.lock`: explicit Pydantic dependency.
- `README.md`, `docs/cognitive-upgrade.md`: usage and this report.

Earlier local upgrades remain in the workspace. No commit or push was requested for this extension.
