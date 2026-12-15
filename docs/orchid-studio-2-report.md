# Riruru Studio 2.0 implementation report

## Causes and repairs

The previous category/material cards selected a material editor. They had no equipment binding and no compatible hairstyle/footwear alternatives in the composite. Several parts share geometry buffers, and both eyes shared one material. The old VRM 1 studio importer also assumed VRMC_vrm metadata, while Crimson Orchid is VRM 0. These concrete mismatches made available UI categories appear broader than the model's actual editing capability.

The controller now resolves the rendered glTF primitives, clones editable runtime materials and applies validated changes to those objects. Outfit, hairstyle and footwear IDs control actual mesh visibility. Conflicting alternatives are hidden. Appearance changes keep undo/redo snapshots and roll back on application errors. Material cards are explicitly labelled Edit, while equipment buttons equip actual assets. Color editing neutralizes a private copy of tinted hair/iris textures. The original texture and source model remain available for reset.

The builder creates independent iris materials and indexed primitives while preserving facial vertex order and expression bindings. Color edits therefore change one iris without affecting eye whites or facial skin. Original metadata and credits are retained. The model stays local because its sources carry redistribution restrictions.

## Available assets

- Original Orchid hair and a transferred silver bob.
- Original gothic outfit and the fitted formal dress, including their associated body masks.
- Outfit footwear and transferred canvas sneakers.
- Fitted glasses, rose and orchid headpieces, plus a heart locket, garnet earrings and a signet ring attached to humanoid bones.
- Compatible imported wardrobe-only GLB assets for hair, dresses, footwear and rigid accessories.

The inventory JSON records the actual meshes, materials, texture references, bone mapping, expressions, spring chains, colliders and equipment tags. It is generated from the rebuilt VRM. No 30-hairstyle or 100-garment collection has been created. Such expansion requires licensed, compatible rigged assets and individual fit checks.

## Controller and importer

One appearance object holds equipment IDs, color overrides, supported shape controls, visibility and imported asset references. Saved JSON supports older looks through defaults. Imported files are retained in IndexedDB. A look requiring missing files is rejected with a descriptive error. Imports verify embedded resources, triangles, joints and rest matrices. Rigid accessories use a selected humanoid bone. Unsupported full avatars are rejected by the wearable importer. Concurrent imports use a request revision, and failed imports retain the previous appearance.

The existing importer now resolves both VRM 0 and VRM 1 humanoid tables. Imported skinned meshes share the live avatar skeleton. Imported roots are appended to standalone VRM exports. The output retains the VRM document and is reopened through GLTFLoader and VRMLoaderPlugin before download is offered.

Export uses the current visibility, material colors, private iris textures, adjusted hair positions/normals and selected imports. Hidden primitives use degenerate indices so existing expression indices remain stable. The output includes resources for unequipped built-in alternatives, so file-size compaction remains future work.

Supported companion color/equipment events call the same validated controller as studio edits. Hair/eye color commands now dispatch an avatar color action. Voice, memory and conversation services retain their existing implementations. Autonomous outfit choice permissions and general natural-language matching for future assets remain pending.

## Verification

Run the persisted browser test with:

```powershell
uv run --isolated --no-project --python 3.12 --with playwright python tools/verify_orchid_studio.py
```

It uses installed Edge and an isolated static preview server. It checks actual old/new hairstyle mesh visibility, silver hair rendering, shoe replacement, independent iris material colors, simultaneous jewelry and selective removal, both outfit alternatives, walking/sitting/rotation, saved appearance restoration, customized VRM export/reimport, named looks, duplication, lighting, incompatible import rejection, compatible wearable import and its persistence. Screenshots are saved under .riruru/model-review. The static test server supplies a preview HUD and does not exercise microphone or remote providers.

The existing eight studio tests and 41 Python companion regressions pass. A short headless Edge sample measured 30.7 rendered frames per second. This is a short automated sample rather than a sustained interactive benchmark. End-to-end voice conversation after all wardrobe combinations and sustained performance benchmarking remain separate checks.

## Changed source files

- build_composite_riruru.py prepares compatible equipment, iris primitives and source metadata.
- composite_graft.py maps VRM 0/1 source bones into the composite's rig.
- client/orchid-studio.js owns the customization state, scene updates, validation, rollback and export.
- client/orchid-imports.js manages compatible asset installation, persistence, attachment and export.
- client/orchid-workspace.js supplies actual equipment selection, color controls, imports and saved-look tools.
- client/avatar.js initializes the controller and routes companion actions.
- client/studio/import-wearable.js resolves both humanoid metadata versions.
- riko/companion.py routes supported spoken color changes.
- tests/test_features.py checks the updated default character and color command dispatch.
- tools/verify_orchid_studio.py reproduces the browser checks.

The rebuilt client/models/riruru-composite.vrm is local and Git-ignored. Earlier studio changes are also present in the working tree.

## Remaining limitations

Additional garments and hairstyles require authored assets. Arbitrary foreign clothing requires rigging and fitting before import. Full glTF/VRM replacement, texture-file importing, attachment transform editing, independent root/tip hair colors, advanced facial morphs, fantasy pupil shaders, full garment collision solving, VRMA animation import, layered fashion collections and automatic asset thumbnails remain incomplete. Body masking currently follows the available outfits. Compatible imported dresses hide the merged original clothing material and require appropriate coverage. Extreme poses can still clip.

Saved looks have live-rendered thumbnails, favorites, rename, duplicate, deletion, JSON import/export and undo/redo. Material and equipment edits persist into companion mode. The requested comprehensive production library and every acceptance test in the brief have not been completed.

## Evidence files

The latest browser test captured .riruru/model-review/studio-bob-silver.png, studio-sneakers.png, studio-heterochromia.png and formal-outfit.png. The heterochromia image visibly shows blue and purple irises. Original assets stay local.
