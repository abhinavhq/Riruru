# Omega security and asset gates

The cloud guard follows explicit exception causes only; unrelated request failures are not classified as transient cloud outages. Repeated local input errors now pause capture instead of retrying without bound. The studio server remains bound to loopback by default.

Open gates: the local API has no independent session authentication; enabled local Python plugins still run in process; data at rest is not centrally encrypted; `client/studio/assets/ginkgo-barrette.glb` lacks verified redistribution rights. The local Crimson Orchid composite model remains excluded from Git. See [Fortress security audit](FORTRESS_SECURITY_AUDIT.md), [asset inventory](ASSET_LICENSES.md) and [Launch release checklist](LAUNCH_RELEASE_CHECKLIST.md). No public package should be built until these gates are resolved.
