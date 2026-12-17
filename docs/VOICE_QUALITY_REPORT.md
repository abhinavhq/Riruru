# Voice quality and synchronization — Harmony baseline

The speech interruption race fixed in Phase A prevents a stale clip from reporting `playing` after a delayed `voice.play()` resolves. A simulated Node test covers the sequence and continued polling. Existing Windows/Kokoro/cloud voice paths remain available according to configuration, but no actual audio sample was recorded or assessed in this pass. Naturalness, original voice identity, word timing, phoneme accuracy and audiovisual offset remain unmeasured. See [HARMONY_REPORT.md](HARMONY_REPORT.md).
