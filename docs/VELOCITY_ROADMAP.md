# Project Velocity roadmap

Updated 18 December 2026. Work in measured, reversible increments.

1. **Baseline:** use the real local viewer verifier for headless frame count, DevTools task time and heap; use doctor/startup tools for read-only startup checks. Record unavailable hardware, speech and battery metrics.
2. **Remove measured waste:** suspend hidden-avatar pose/physics/camera work while the user displays local media. Preserve audio-level feedback and immediate resume.
3. **Target laptop:** measure Intel GPU frame time/FPS, CPU/RAM, asset load, startup, speech timing and battery in Lite mode. Profile the largest measured bottleneck before changing quality or models.
4. **Long sessions and profiles:** test memory growth, room/outfit cycles and voice turns. Add profile controls or scheduler only when measurements justify them and behavior can be verified.

The brief's 100/100 targets and eight profiles are future goals, not current achievements.
