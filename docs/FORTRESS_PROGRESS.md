# Fortress progress

Updated 18 December 2026. Phase 0 is a partial audit and Phase 8 has one concrete hardening step. Default assistant startup no longer imports executable files from `plugins/`. Users who intentionally trust local Python plugins may launch with `--enable-plugins`; that still grants code execution inside Riruru's process. The existing direct plugin API remains for explicitly authored tests/tools. Focused and full tests passed; no UI, voice or avatar behavior was changed.

The [security audit](FORTRESS_SECURITY_AUDIT.md) and [release gates](FORTRESS_RELEASE_GATES.md) record open risks. Previous Aether through Launch uncommitted work was preserved. No release, commit or push was made.
