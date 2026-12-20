# Horizon security report

The new card parser rejects unknown fields, unsupported versions and bases, invalid appearance values, and imported asset dependencies at export. The UI caps import files at 20 KB. Card import calls the existing Orchid model validator before changing the look. No card field is interpreted as a prompt or permission and no network request is made by this feature.

Remaining blockers: the loopback API lacks independent short-lived caller authentication; opted-in Python plugins execute in process; private data encryption and recovery are unresolved; creative asset component rights are unverified; imported GLB/VRM safety needs additional adversarial and resource-budget testing. See `FORTRESS_SECURITY_AUDIT.md` and `ASSET_LICENSES.md`. Cards are untrusted input; never treat their name or metadata as instructions.
