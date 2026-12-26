# Transcendence progress

## Next-generation platform brief checkpoint

The new 54-phase brief was reviewed after Omega, Absolute, and Evolution. Its prerequisite physical audio and viewer verification remains open, so this batch addressed output-device diagnostics before adding platform features. `main.py --doctor --doctor-speaker-test` opens the default output stream, writes silence for at least half a second, closes it, and reports stream errors. The default doctor remains non-recording and does not open the speaker. The real default output device accepted silent frames on this machine. This is not an audible voice, lip-sync, or avatar test.

The complete local regression passed 140 Python tests and 21 studio JavaScript tests; the studio build passed. No live Groq transcription, audible speech, visual browser session, GPU measurement, or long-session test was completed in this batch. The prior cross-process viewer timeout and release gates for local API authentication and asset redistribution remain open. See [next task](NEXT_TASK.md) and the [test report](TRANSCENDENCE_TEST_REPORT.md).

Initial batch: added provenance to the existing SQLite facts table rather than creating a second memory store. Explicit `remember that` commands now save `remember-command`; preferences stated in conversation save `stated-preference`. Older databases migrate in place and label existing facts `legacy-unknown`. The memory panel shows the saved date and source. No inference is made about the provenance of old facts.

The first test run failed because the migration test held its own SQLite connection open during Windows temporary-folder cleanup. Closed that test connection and reran the full suite: **129 Python tests passed**. `node --check client/companion.js` passed. This is local automated evidence; the live browser memory panel, physical voice, camera, GPU and network providers were not tested in this batch.

Next: verify the memory panel and migration against a copy of an existing user database, then test the post-fix cloud failure pause and Resume mic on the target laptop. Local API authentication, plugin isolation and creative-asset redistribution remain open release gates.

Voice-log repair batch: browser search in a named browser now fetches and prints a numbered result list, remembers the selected browser, and accepts “open first link”. News top-five, crypto market and misheard temperature phrasing route to live-data handlers. A Groq 400 tool-call mismatch returns a spoken explanation and no longer counts as a transient cloud outage. Viewer fallback logging now explains whether the avatar page is polling audio. Full local Python suite: 133 passed. Live browser order, provider response, physical audio and news/market service availability remain unverified.
