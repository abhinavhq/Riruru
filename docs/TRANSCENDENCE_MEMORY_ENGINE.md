# Transcendence memory batch

The existing `facts` table now has a `source` column. New user commands use `remember-command`; explicit conversation preferences use `stated-preference`. Existing rows are preserved with `legacy-unknown`. The `/api/memory` response includes the source, and the companion memory panel displays it alongside the saved time. Deletion still uses the exact fact text.

This is provenance of the input path, not proof that a fact is true. Retrieved facts still require user review. Memory timelines, semantic provenance, editing, expiration and full retention controls remain partial or planned; see [Genesis X memory status](GENESIS_X_MEMORY_ENGINE.md).
