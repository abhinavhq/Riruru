# Velocity acceptance tests

## Passed locally

- Real configured VRM loads in isolated Edge, renders a humanoid frame and swaps one wardrobe mesh.
- Two-second active Lite sample remains near 30 FPS in this headless environment.
- Local image hides the canvas; avatar render frame count stays at zero; Show avatar resumes frames.
- Python, Node, TypeScript/build, synthetic browser smoke, JavaScript syntax and diff checks pass.

## Open target-device gates

- Repeat active and media-covered measurements with the visible app on the Samsung Intel integrated GPU. Record FPS/frame time, CPU/RAM/GPU/shared memory, power mode and battery impact.
- Measure physical ASR, model, TTS, first audio and interruption latency with provider configuration recorded.
- Exercise minimized mode, repeated wardrobe/room changes, process exit and a 30-minute session before longer endurance claims.
- Select performance profiles only after measured workload and visual-quality comparisons.
