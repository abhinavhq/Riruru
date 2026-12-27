# Eternity Prime: first recovery slice

Eternity Prime is a long-term architecture and recovery roadmap. This checkpoint implements one narrow, explicit backup path for Riruru's SQLite memory database. It does not make the complete application portable or provide disaster recovery by itself.

## Implemented

`tools/eternity_backup.py` creates a consistent SQLite snapshot using SQLite's online backup API. The user must choose a new destination folder; the tool refuses to overwrite an existing one. A versioned manifest records the snapshot filename, byte count, SHA-256, SQLite schema `user_version`, SQLite runtime version, creation time and lack of encryption. `verify` checks the manifest, file hash, size and SQLite integrity before accepting a package. A missing, incomplete or corrupted package is rejected. No automatic scheduling, remote upload, retention or restore is performed.

Example from the project root:

```powershell
.\.venv\Scripts\python.exe tools\eternity_backup.py create D:\RiruruBackups\memory-2026-12-26
.\.venv\Scripts\python.exe tools\eternity_backup.py verify D:\RiruruBackups\memory-2026-12-26
```

The example is a command, not a claim that this destination exists or was used. The snapshot contains private memory and conversation data in **unencrypted** form. Choose a private local destination and protect it with the operating system's storage encryption and access controls. No real user database was backed up during this checkpoint; tests used temporary databases only.

## Actual verification

- Three backup tests passed: snapshot content and no overwrite, corruption and incomplete-manifest rejection, and committed WAL data inclusion.
- The first Windows test exposed an open SQLite handle that prevented the staged folder rename. The implementation now closes source, output and verification connections explicitly; rerun passed.
- Full regression after repair: **178 Python tests**, **25 studio JavaScript tests**, studio build and `git diff --check` passed.
- No physical device recovery, encryption, incremental backup, selective restore, full restore or cross-version migration was verified.

## Current risk and next task

The database is only one Riruru data store. Browser localStorage/IndexedDB studio state, configuration, imported assets, reference audio and external-provider data are outside this package. Privacy erasure also does not erase separately created backups. Before calling this a user recovery feature, add explicit encrypted backup handling, a complete data inventory, a restore preview and an isolated restore test that never overwrites current user data without a final review.
