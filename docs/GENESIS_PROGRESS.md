# Genesis progress

Updated 16 December 2026. **Phase A is partial.** The existing studio, Orchid editor, export pipeline, voice providers and static room import were reviewed against the creative brief. A read-only GLB/VRM metadata inventory was added at `tools/audit_creative_assets.py` and run on the current local assets. It changes no model or project data.

The current inventory found 10 local VRM files and one GLB. Six VRMs and the GLB are Git-tracked; four VRMs are local-only. Metadata signals are six allowed VRM1, two disallowed VRM0 and three unknown across all 11 files. Metadata permission is not a complete legal rights audit. See [ASSET_LICENSES.md](ASSET_LICENSES.md).

No new character, voice, generated asset, creative project format, Android/remote feature or studio control was added in this pass. No Git checkpoint or push was created. Phase A still requires a real viewer inspection, stable project save/recovery design and target-device performance baseline.

The asset audit was run against actual local files. Two focused Python tests verify a bundled VRM permission signal and rejection of a damaged GLB header. The full local suites passed **112 Python tests** and **14 Node tests** after this work; physical GPU, audio and visual quality were not tested.
