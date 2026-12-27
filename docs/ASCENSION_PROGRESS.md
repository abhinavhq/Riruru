# Project Ascension: first verified repair

The supplied Ascension brief spans 176 phases. This checkpoint completes one data-integrity defect from the prior Developer Studio vertical slice. It does not make the broader cognitive, application or release roadmap complete.

## Defect and fix

Erasing engineering history previously deleted the SQLite audit rows but left in-memory edit previews active. A later Apply could modify a file without its corresponding history record. `repository.erase_history()` now acquires the same lock used by preview and Apply, deletes the history and invalidates all pending tokens together. The Privacy erase route uses this method. After a successful erase, the Companion UI clears the diff and disables Apply. A failed Apply also clears the UI token so it cannot be submitted blindly again.

## Evidence and scope

- Baseline before repair: 162 Python tests and 24 studio JavaScript tests passed.
- Focused after repair: 4 repository tests passed. They include an API journey: preview a file, erase engineering history through Privacy, attempt Apply, receive HTTP 400, and verify the file did not change. Local origin enforcement remains covered.
- Full suite after repair: 163 Python tests and 24 studio JavaScript tests passed.
- Continued after the identical Ascension attachment: Apply now checks that its matching `proposed` history row still exists under a SQLite write transaction. Stale files become `conflicted`; expired previews become `expired`. A new regression covers removed history and expiry. The full suite passed 164 Python and 24 studio JavaScript tests.
- `node --check client/companion.js`, `npm run build` in `client/studio`, and `git diff --check` passed.
- Three local `repository.index()` runs in this checkout took 219.5, 218.1 and 219.2 ms for 359 text files and 716 Python symbols. This is a short source-index microbenchmark, not a startup, rendering, GPU or battery result.
- Existing Math Studio and Developer Studio visible browser journeys were verified in the preceding Elysium Infinite checkpoint. The new Privacy erasure state was verified by API and unit tests, not a visible browser.
- Visible browser continuation: previewed an exact-text change to a disposable Markdown file, clicked Cancel, observed Apply become disabled and the history entry become `canceled`. The file remained unchanged; the disposable file and test history row were removed afterward.
- Visible browser conflict check: two tabs previewed different replacements for the same disposable file. The second tab applied its change; the first tab's stale Apply was rejected, disabled its Apply button and recorded `conflicted`. The file contained only the second tab's change. The disposable file and both test history rows were removed afterward.

The repair adds no dependency or database schema migration beyond the pending Elysium Infinite `engineering_changes` table. No hardware, voice, native window, provider, phone or graphics test was performed for Ascension. No new screenshot was captured. Erasing history does not revert already applied source edits.

## Application architecture observation

`riko/tasks.py` dispatches specialized handlers, while the character studio has its own appearance catalog. Source inspection found no common application registry. This is an open architecture requirement, not a verified existing capability. The Developer Studio → Privacy erasure workflow is the cross-application journey repaired here.

## Continued application contract verification

The later Infinity OS slice added a small registry for three existing local tools. This Ascension continuation gives its API response a version and declares only actions that the viewer actually serves, with route, HTTP method, required input fields and read/preview/write effect. The contract includes Math calculation and explicit save, Developer index/search/preview/apply/cancel/history, and Memory list. It does not claim a generic application executor or installed-app support. The viewer's existing session and origin checks still guard these routes; an action declaration is descriptive, not a new authority grant.

The API contract test checks the serialized registry and exercises Math calculation and Memory listing against an isolated local test server. Full verification passed: 172 Python tests, 24 studio JavaScript tests, studio build, `node --check client/companion.js` and `git diff --check`. This change did not require new dependencies or a data migration. No additional physical hardware, provider, voice or native window test was performed.

## Next work

Verify Privacy erasure in a visible viewer against isolated test data; cancellation and stale-file conflict passed visibly. Then exercise a saved Math result through workspace search and navigation in the visible viewer, followed by the physical voice, avatar and release gates described in [NEXT_TASK.md](NEXT_TASK.md).
