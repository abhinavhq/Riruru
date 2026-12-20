# Synapse architecture — first increment

19 December 2026: `None` is now the explicit value for clearing one allowed response preference. The save control sends it when the user selects **No preference**. `learning.set_preference` deletes that category and logs the change; rollback can restore the previous value if no newer choice conflicts. Other categories and feedback remain intact. This uses the same local SQLite and HTTP paths, not a second learning store.

`riko/learning.py` stores approved finite response choices and feedback in the existing local SQLite database. `riko/llm.py` adds only the approved choices to the system prompt. It does not update model weights. `riko/viewer.py` exposes same-origin GET `/api/learning` and POST preference, feedback, and rollback operations. `client/companion.js` exposes these controls. `riko/privacy.py` counts and erases the three learning tables.

The category/value allowlist prevents executable instructions, permission changes, and arbitrary prompt text from entering the learning prompt. Feedback notes are stored locally and never automatically promoted to preferences. Rollback checks the current value before restoring a prior one, so a newer preference cannot be silently overwritten. The existing factual memory and character profile systems remain separate.

This architecture does not provide automatic preference extraction, calibrated confidence, long-term skill acquisition, training, or autonomous action. Those require separate reviewable increments.
