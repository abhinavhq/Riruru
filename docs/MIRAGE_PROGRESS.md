# Mirage progress

19 December 2026: inspected the new Mirage brief, previous Aura/Lumina/Synapse gates, performance controller and current browser harness. A test-only attempt to keep Edge's hidden renderer active did not fix the `Page.navigate` timeout and was reverted. Added reduced-motion behavior to the existing VRM performance controller: ambient sway, random gaze, spontaneous gestures, pointer-driven eye motion and breathing intensity are reduced when the OS requests less motion. Blinking, voice mouth shapes and explicit pose selections remain active.

`node --check`, 20 Node studio tests and the studio build passed. Headless Edge still timed out on navigation with a renderer fallback task provider error, so no live visual acceptance or Intel GPU measurement is claimed. Earlier Python baseline: 122 passing tests during Synapse; no Python code changed for Mirage.
