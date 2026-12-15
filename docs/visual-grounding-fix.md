# Visual grounding and camera privacy repair

4 December 2026.

The reported watch-on-wrist statement was not available in the saved transcript, and no live server was listening during the audit, so its exact generation could not be reconstructed. Inspection found a concrete defect: normal conversation received text/transcripts but lacked an explicit sensory boundary and a response guard against invented visual observations. Such a statement is not evidence of camera access.

The source has two browser camera entry points, both behind explicit enable/preview buttons. No automatic camera-opening path or Python webcam capture was found. This source audit does not establish the browser's historical permission state.

## Repairs

- A shared text-chat sensory policy forbids invented observations about the user's appearance, belongings and surroundings. It also applies to the optional Live configuration.
- Common requests such as “what is on my wrist?” receive a deterministic explanation that the conversation has no camera image.
- A response backstop blocks unsupported watch/clothing/camera assertions, clears associated proposed memories, and substitutes an honest limitation. Properly attributed descriptions require supplied textual evidence. Fiction is labelled explicitly.
- Older assistant visual claims are filtered from model working history rather than reused as evidence. Existing history files are not deleted.
- Image analysis and face-presence endpoints now require an active short-lived capture authorization. Camera, screen, selected-image and presence sessions are distinct. Presence alone cannot authorize scene analysis. Expired/stopped tokens are rejected; revoked analyses cannot announce stale results.
- Capture starts only through explicit UI actions and normal browser permission checks. Five-second heartbeats keep 15-second leases alive. Stop, page close, expired authorization and failed setup release capture; no frames are sent to the normal chat model.
- Camera-preview cancellation races and capture-authorization races were fixed. A late permission/authorization result cannot reactivate a cancelled capture or stop a newer one.

## Verification

- 76 Python tests passed, including eight new grounding/capture tests and revocation during analysis.
- 10 studio tests passed, including a new pending-capture cancellation regression. Production build and syntax checks passed.
- Rendered browser acceptance passed for 55 actual expression blends, native Windows speech/lip sync, interruption, synthetic camera enable/disable, approved memories, profiles and a real AI/voice/avatar response.
- Existing customization, movement, imported wearable, export/reimport and responsive UI checks passed.
- Physical webcam access was not used for testing. Synthetic browser video was used.
- Instrumented browser testing recorded zero camera requests on startup and confirmed that synthetic camera tracks ended after Disable camera.
- Syntax checks passed for all 58 project Python files and 23 JavaScript modules found outside generated bundles.

## Changed files

`riko/senses.py`, `riko/cognitive.py`, `riko/llm.py`, `riko/live.py`, `riko/runtime.py`, `riko/viewer.py`, `client/capture-session.js`, `client/hud.js`, `client/behavior.js`, `tests/test_senses.py`, `client/studio/tests/capture.test.mjs`, `tools/verify_companion_browser.py`, and this report.

The language guard is a conservative backstop, not a proof that every possible factual or multilingual hallucination is eliminated. Optional Live audio receives the sensory policy but does not have the same pre-playback text guard as normal chat. Vision-model descriptions can still be mistaken even with a legitimately selected image. No claim is made that every bug in the entire application is gone.
