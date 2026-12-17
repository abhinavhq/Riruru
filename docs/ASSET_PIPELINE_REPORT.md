# Asset pipeline baseline

Existing tools include fitted wearable GLB import, VRM/GLB export and static room GLB validation. `tools/audit_creative_assets.py` now inventories the current local VRM/GLB headers and embedded redistribution signals without modifying or exporting assets. Its run found 10 VRMs and one GLB; four VRMs are local-only. These checks do not validate mesh quality, skin weights, UVs, topology, collision, animation, visual fit or legal provenance. Full Genesis creation and conversion tooling is not implemented.
