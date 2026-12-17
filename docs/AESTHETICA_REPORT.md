# Project Aesthetica verification — 16 December 2026

## Scope and result

The 4.3 brief contains 23 work areas and asset targets far beyond the current library. This pass audited the existing Crimson Orchid avatar, studio VRM, rendering stage, customization controls and local screenshots. It repaired two editor inefficiencies and improved material labels. It did **not** create new licensed models or establish premium visual quality. The Crimson Orchid identity and restricted source VRM were preserved.

## Actual asset inventory

Counts below come from `client/studio/assets/catalog.json` cross-checked against tagged mesh nodes in `client/models/riruru-studio.vrm`. Each option has at least one mesh reference; this confirms selectable geometry, not visual quality, fitting across every pose, or ownership of new designs.

| Category | Bundled studio options with mesh tags | 4.3 target | Notes |
|---|---:|---:|---|
| Hairstyles | 9 | 100 | Three additional fringe meshes can be paired with cuts; they are not counted as full hairstyles. |
| Core garments | 14 | 250 | Four tops, four jackets, four bottoms, two dresses. One glove and one stocking option are additional clothing pieces, not full outfits. `none` entries and recolors excluded. |
| Footwear | 3 | 50 | Three separately tagged options. |
| Accessory-slot options | 17 | 150 | Four are cosmetic details (`liner`, `nails`, `freckles`, `beauty-mark`); **13** are physical adornments or gear. |

The local-only `client/models/riruru-composite.vrm` has 14 glTF meshes and 39 materials; tagged replacements include one bob mesh, a formal outfit alongside the original outfit, one sneaker option alongside the original footwear, and three tagged jewelry options. Its editor exposes other original-model pieces through material identification. These numbers must not be added to the bundled studio totals as though they were a single interchangeable library. The composite VRM metadata names multiple source authors and states **redistribution disallowed**. It remains local and must not be pushed or bundled without separate rights verification. The bundled studio VRM metadata names pixiv Inc. with redistribution allowed, but new imported assets need their own license records.

## Visual evidence and changes

The available real-app [desktop capture](../.riruru/verification/desktop-real-viewer.png) shows a dark full-body Orchid avatar, dense editor and raw internal material names. The [mobile capture](../.riruru/verification/mobile-real-viewer.png) shows the editor obscuring the avatar before the earlier mobile CSS change. Both are local, ignored artifacts from the earlier audit, not new 4.3 before-and-after evidence. The post-change live viewer has not been reachable in this session, so proportions, skin/eye quality, lighting, clipping and revised layout cannot be marked visually approved.

Changes in `client/orchid-studio.js` and `client/orchid-workspace.js`:

- Material choices now use shorter readable labels while retaining the original internal name for search and category mapping; the raw name remains available as a tooltip.
- Hair geometry is regenerated only when hair length or volume changes. Returning to original shape reuses the original geometry. Unrelated edits no longer clone every hair mesh and recompute its normals.
- Material shader state is marked for update only when the map or shade texture changes. Color and roughness edits continue to update the material without forcing shader refresh on every mesh.

These are functional code-path refinements, not measured frame-rate improvements. Existing wardrobe, expression and export paths were left intact.

## Actual checks

| Check | Result | Limit |
|---|---|---|
| Python suite | 107 passed, 7.218 s | External providers and hardware mostly mocked. |
| Node studio suite | 11 passed, 4.152 s | Includes mesh export/reimport and catalog mapping; does not cover the local-only Orchid editor visually. |
| JS syntax check, `orchid-studio.js` and `orchid-workspace.js` | Passed | Syntax only. |
| GLB JSON inspection | 9 hair, 14 core garment, 3 footwear, 17 accessory-slot tagged options found | Does not prove fit, distinct artistic design, or licenses beyond embedded metadata. |
| Headless Edge browser smoke | Attempted; stalled without output and was stopped | No browser assertion or screenshot was obtained in this session. |
| Live browser and screenshot after changes | Not completed | Loopback requests timed out in this session; the earlier audit also recorded an Edge/CDP navigation stall. |

No new GPU, CPU, RAM, frame-rate, draw-call, asset-loading, or long-session benchmark was obtained. The geometry optimization should be benchmarked on the target integrated GPU before claiming a performance gain. No clothing-physics or collision repair was made. Existing clipping concerns remain subject to front, side, back, walk and sit inspection.

## Remaining work

1. Restore reliable local viewer access, capture front/side/back and mobile/desktop images after this change, and inspect skin, eyes, hair, outfit layering, clipping and lighting. Iterate with visual comparisons.
2. Verify every exposed Orchid control in a live browser, including hairstyle, outfit, footwear, accessories, materials, saved looks and VRM export/reimport. The bundled studio tests cover only its own path.
3. Obtain original or licensed source assets, with documented redistribution rights, for the large hair, garment, footwear and accessory gaps. Fit each to the current rig and validate deformation and export. Recolors do not increase geometry counts.
4. Measure the current avatar on the Samsung integrated GPU before adding expensive shaders, cloth simulation, postprocessing or higher-resolution textures. Maintain a low-cost Lite path.
5. Build eye, makeup, lighting, camera, photography and asset-pipeline capabilities only when each visible control can be connected to real meshes/materials and verified.

The Elysium Phase 1 gate and the 4.2 humanization gate remain open. No remote push was performed.
