# Lumina security status

The existing avatar activity slice is local and opt-in, persists one pose/routine preference, and can be erased through privacy controls. No camera or screen capture is enabled by this increment. Future multimodal capture requires explicit, visible, revocable permission and bounded retention; remote device synchronization requires authenticated pairing, scoped credentials and revocation. No new remote endpoint, autonomous background monitoring or notification loop was added.

Fortress gates remain open: loopback API caller authentication, process isolation for opted-in plugins, encrypted sensitive data design, and asset rights. See [FORTRESS_SECURITY_AUDIT.md](FORTRESS_SECURITY_AUDIT.md). No claim of production security is made.
