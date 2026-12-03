# Premium avatar brief — implemented scope and asset preparation

The existing Riruru identity, 54-bone humanoid, facial expressions and spring-bone setup are preserved. Crimson Noir is the default for a fresh browser. Existing saved appearances remain intact. Select Crimson Noir or reset the character to apply the new default.

## Available now

- Five named presets: Crimson Noir, Gothic Automata, Midnight Elegance, Soft Cherry and Cyber Noir.
- Genuine VRM 1.0 model, nine selectable hair cuts and independent fringes, five wardrobe collections and seventeen accessory groups. These reuse and extend the existing geometry.
- Nine bidirectional facial identity morphs, moderate eye/lash geometry adjustments, reset face, detailed iris atlas, separate transparent corneal surface, independent iris colors, makeup/blush/eyebrow controls and skin tint.
- Hair tint/highlight, length, fringe length, volume, shine and spring strength. Hair, earrings and skirt hems use spring joints.
- Clothing slot color, roughness and metallic controls. Material overrides, sculpt settings and selected geometry persist with the look.
- Expressions driven by conversation, procedural blink/gaze/breathing/idle/walk/sit, audio-reactive mouth animation, existing companion commands and voice integrations.
- Local preset library, JSON import/export, undo/redo, genuine wearable GLB import and IndexedDB persistence.
- Body, upper body, face, hair and accessories framing, orbit/pan/zoom, automatic rotation, fullscreen and PNG capture.
- Eight lighting palettes and four resolution tiers. Low defaults to a 950-pixel longest-side ceiling at at most 1x DPR. Medium/high/ultra increase it to 1400/1920/2560 with DPR ceilings 1.25/1.65/2. The resolution multiplier is 0.5–1.5. These tiers currently change resolution, not material complexity or postprocessing.
- VRM and GLB export. Identity sculpt edits are baked into base positions, with expression targets retained. The actual output is parsed again before download. Reopened temporary geometry/materials/textures are disposed.

## Missing production assets and systems

The brief's finished AAA appearance is not delivered by these runtime changes. Needed art includes a professionally sculpted adult anime face with refined retopology, painted skin detail and authored normal/roughness maps; strand/groom-based hair with cleaned scalp and fringe joins; and professionally tailored garments with seam, embroidery and leather maps. The current pieces can intersect in extreme poses or incompatible combinations. There is no automated clipping solver.

The 14 requested hairstyles are not all separate authored meshes. Missing distinct pieces include low ponytail, messy bun, long wavy, braid and Korean bob. Existing cuts are bob, wine layers, shoulder lob, straight, wolf, hime, high ponytail, tousled layers and side part, alongside separate fringe options. Some are fitted adaptations of existing geometry rather than independent high-detail sculpts.

The seven requested fashion collections are not complete. The five existing collections cover gothic, alternative, streetwear, casual and cyberpunk. Cozy and formal collections need fitted new pieces. In particular, wide-leg jeans, the vintage burgundy jacket, tailored formalwear and further watches/bags/sunglasses require authored compatible assets. The named presets use the available garments, so they are not exact reproductions of every outfit in the brief.

Also absent: true skin subsurface scattering, SSAO/bloom, full cloth simulation, texture compression, lazy-loaded separate wardrobe bundles, motion-captured gesture/stretch/sleep clips, a phoneme-aligned speech model, full-avatar replacement import and animation-file import. Current imports accept wardrobe-only self-contained GLB, not FBX, external-resource GLTF or another full VRM. The lighting choices are studio-light palettes, not eight furnished 3D environment maps. Do not interpret these limitations as completed features.

## Functional asset preparation and import

1. Export the current character as GLB from the studio. Keep its exact bone names, rest matrices and metre scale as the fitting reference.
2. In Blender, fit a replacement garment/hair mesh to that reference. Use the existing armature, transfer and refine weights, apply transforms carefully, and remove the reference body from the exported selection. Keep separate meshes/materials for independently customizable parts.
3. Export only the piece and required armature as uncompressed GLB, with triangulated geometry and embedded textures. Remove animation clips. For rigid jewellery, convert vertices into the raw attachment bone's local coordinates instead of exporting a second skeleton.
4. In Library → Import wearable choose the correct slot. The loader rejects full avatars, external images/buffers, unsupported geometry, unmatched joints and rest-pose mismatches. Rigid accessories use an explicit attachment bone. The imported piece is added to the catalog and stored in IndexedDB.
5. Test every expression, idle, walk and sit pose. Check neck, shoulder, elbow, hip, thigh and hand intersections. Use jewelry placement controls for rigid fitting. Replace or refine the art where it clips.
6. Export VRM and reopen in the destination VRM application. Keep original author credits and license restrictions. The studio preserves model metadata but cannot grant rights to third-party assets.

`tools/blender_barrette.py` is an executable Blender preparation example. It builds a real GLB in the head bone's coordinates, which can be imported through the same interface. It does not substitute for missing production garments.

## Verification

Run `npm run build`, `npm test` and `npm run test:ui` in `client/studio`. The engine tests reopen all five preset exports and verify the rig, expressions, springs, selected meshes and baked facial sculpt. UI checks exercise controls and history at desktop and mobile sizes.

Run `.\.venv\Scripts\python.exe -m unittest discover -s tests -v` from the project root for companion regressions. `tools/verify_companion_browser.py` additionally uses an isolated Edge session and server, real Windows speech, typed clock command, mouth animation, screenshots and browser export. It requires Playwright in a separate build environment. Browser autoplay requires clicking Greet Riruru in normal use.
