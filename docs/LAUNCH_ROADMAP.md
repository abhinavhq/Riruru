# Project Launch roadmap

Updated 18 December 2026. A production release is blocked. Work in this order:

1. **Protect the release boundary.** Keep the Git-tracked-file preflight fail-closed for private paths and uncleared creative assets. Resolve source attribution, modification and redistribution rights before any public package.
2. **Prove the native app.** Exercise the existing `main.py --desktop`/WebView2 window on the target laptop: launch, voice, floating controls, multi-monitor, tray expectations and clean shutdown. Add only the missing native pieces shown by those tests.
3. **Package a private preview.** Select a free packaging tool after dependency/asset audit, build an isolated preview without restricted assets or secrets, and test it on clean Windows. Label it development/preview until voice and avatar gates pass.
4. **Install and recover.** Add per-user installer, upgrade/migration, backup/restore and safe mode with isolated data tests.
5. **Release infrastructure.** Add signed update verification, CI, notices, localized onboarding and documentation after a reproducible package exists. No public publishing or auto-update before signing and consent gates.

The full 10.3 brief remains aspirational. The exact next step is in [NEXT_TASK.md](NEXT_TASK.md).
