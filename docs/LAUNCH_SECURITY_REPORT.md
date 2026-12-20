# Launch security report — release boundary

`tools/release_preflight.py` reads Git's cached file list and fails on private paths, local-only composite/imported VRMs, malformed creative assets and assets without an explicit positive redistribution signal. It does not read `.env` contents or upload files. The current run blocks the unknown-rights ginkgo GLB. The tracked `.env.example` template is allowed; actual `.env` is blocked. Three focused tests cover restriction, unknown rights, safe inventory and unsafe/missing paths.

This is a packaging gate, **not** a legal clearance or security certification. Embedded VRM rights metadata does not establish ownership or permissions for each mesh, texture, voice or source asset. Before a public artifact, review source attribution and license terms, dependency notices, credentials, local/remote APIs, plugin execution, updater signatures, backup encryption and uninstall data policy. Never auto-install unsigned updates or include local user data.
