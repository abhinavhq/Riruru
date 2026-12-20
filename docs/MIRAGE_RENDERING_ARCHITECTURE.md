# Mirage rendering architecture

The current viewer loads a VRM through Three.js and three-vrm. `client/studio/stage.js` owns lighting, environment reflection, framing and quality controls; `client/avatar.js` owns the canvas, renderer and model selection; `client/studio/performance.js` updates expressions and pose. The configured Crimson Orchid rig and bundled studio rig take different customization paths. The current work changes only ambient motion preference handling in the performance controller.

Advanced post-processing such as bloom, depth of field, screen-space reflections and subsurface scattering is not introduced or claimed. Those effects require captured comparisons and Intel integrated-graphics profiling before opt-in implementation.
