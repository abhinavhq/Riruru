# Learning system — Phase A inventory

`riko/cognitive.py` contains explicit user-approved memories with categories, source, expiry, conflict checks and deletion. It also contains character profiles and bounded development controls. `riko/memory.py` stores facts, turns and reminders under existing privacy settings. These are persistent state mechanisms, **not** evidence of continual learning or model retraining.

The 17 December privacy follow-up exposed saved personality profiles separately in the local-data count and erase controls. This closes one inspect/delete gap for stored profiles, but does not create preference history or rollback. Erasing saved profiles does not reset currently active personality settings; those remain in runtime settings until changed by the user.

Riruru 5.0 preference version history, correction-based updates, rollback, inspectable evaluation datasets and controlled workflow learning are not implemented. Build them only after defining approval, provenance, export and deletion semantics that operate on the actual backing stores. No user data was newly collected or migrated during this audit.
