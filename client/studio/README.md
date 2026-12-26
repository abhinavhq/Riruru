# Riruru Character Studio

Riruru's browser editor loads a genuine VRM 1.0 fitting library on her existing humanoid rig. **Crimson Noir is the fresh-install default**, with wine hair, blunt fringe, violet eyes, a leather jacket, pleated skirt, platform boots and jewellery. Gothic Automata retains the silver bob, detachable satin blindfold, embroidered black dress, gloves and tall boots. Midnight Elegance, Soft Cherry and Cyber Noir use compatible existing pieces with distinct hair and material palettes. Saved browser appearances continue restoring automatically.

## Open the studio

Run these commands in Windows PowerShell.

```powershell
cd D:\riko_project-main\riko_project-main
.\.venv\Scripts\python.exe main.py --studio
```

The studio opens automatically. With `--no-browser`, open the private `[studio]` link printed in the terminal. It includes a one-time session value; Riruru redirects to a clean URL after claiming it. This preview runs without starting speech recognition, voice synthesis or a language model. The shipped browser bundles and model run locally. Press Ctrl+C in the terminal to stop it.

For the voice companion, stop a standalone studio with Ctrl+C, then run `main.py --lite`. Open its private viewer link and click **Greet Riruru** to allow audio. Lite also opens the studio controls. The voice companion does not shut down an existing studio process to take its port.

## Edit a look

Use the preset menu above the character to select any of the five looks. Drag to orbit, scroll or pinch to zoom, and right-drag or use two fingers to pan. **Body** and **Face** frame the camera. Scene adds upper-body, hair and accessories framing. On smaller screens the inspector becomes a bottom panel. Close it for a larger viewport.

The inspector provides nine hair cuts, independent fringes, material colors, strand length and spring strength. Face controls include separate iris colors, modest eye and lash adjustments, skin tint, lip color, makeup, freckles and a beauty mark. Wardrobe collections include gothic, alternative, streetwear, casual and cyberpunk. Clothing slots and accessories select actual mesh groups, with a shared skeleton. Accessories have color, position, rotation and scale controls.

**Face** adds nine genuine bidirectional sculpt morphs for face shape, cheeks, jaw, chin, nose, eye spacing, iris size, brows and lip shape. Reset face restores the selected preset. The iris atlas contains radial fibres, a pupil, limbal shading and glints with a separate transparent corneal layer. Makeup controls include separate blush, eyeshadow and eyebrow tint. Hair volume and per-slot clothing color, roughness and metallic finish also persist.

**Scene** contains expression previews, idle/walking/sitting motion, eye contact, eight lighting palettes and backdrop controls. Low/medium/high/ultra change render resolution ceilings, with a separate 50–150% resolution slider. Low is the default for this laptop. Auto rotation, fullscreen and PNG screenshot controls are included. Expressions blend into one another. In **Follow conversation**, the existing Python emotion service drives the face, gaze and posture. Voice audio drives approximate visemes through its volume and frequency bands.

The Scene tab and the classic editor's Environment category can import one static room GLB (up to 32 MB). **Save current room** stores the imported file in this browser's IndexedDB only when clicked. **Restore saved room** loads it after a reload; **Forget saved room** deletes that stored copy. Clearing the visible room leaves the saved copy available for later restoration. Room geometry has no navigation or furniture interaction yet. Browser storage can fail if it is blocked or full; the editor reports that error.

Undo and redo include a whole slider drag as a single change. The latest appearance restores on the same browser origin. **Library** saves named local presets and imports/exports JSON. Imported wearable geometry is kept in IndexedDB on the same browser origin. Moving to another machine requires the wearable GLB files as well as its JSON preset.

## Import a wearable

Use **Library → Import wearable**. Clothing must be a self-contained, uncompressed GLB with triangle meshes, embedded textures, and a skin bound to Riruru's bone names and rest pose in metres. Export Riruru first as a fitting reference. The importer matches joints and rejects incompatible rest poses, external resources, duplicate avatar bodies and animation clips.

Rigid accessories can use a selected attachment bone. Author them in that raw bone's local coordinates with glTF axes, then use position/rotation/scale controls to fine-tune the fit. `assets/ginkgo-barrette.glb` is a Blender-built example fitted to the **head** attachment. Import it as an accessory. Its source is `tools/blender_barrette.py` at the repository root.

For Blender editing, import an exported GLB as the fitting reference, prepare the garment on the same skeleton, apply transforms carefully and export only the garment and its armature. Keep the rest matrices and exact joint names. For a rigid piece, convert its world vertices into the chosen raw bone's local coordinates before export.

## Export

**Export → VRM 1.0** downloads the selected meshes, edited materials and geometry, skeleton, facial expression bindings and spring collider configuration. Facial identity edits are baked into the exported base geometry while expression targets remain available. Internal validation checks references and buffer bounds. The actual bytes are then reopened through GLTFLoader/VRMLoaderPlugin and checked for a skinned mesh and humanoid before download succeeds. The exporter compacts unequipped resources and preserves model metadata. **GLB** exports the selected appearance and skin for standard glTF tools, with VRM-specific extensions removed. Neither format includes the browser's procedural motion controller or AI service.

## Companion API

Wait for the `riruru:ready` window event, or use `window.RiruruStudio` after the editor loads.

```js
window.addEventListener('riruru:ready', ({ detail: avatar }) => {
  avatar.setPreset('crimson-noir');
  avatar.setStage({ emotion: 'affection', motion: 'idle', eyeContact: true });
});
const avatar = window.RiruruStudio;
avatar.equip('hair', 'bob');
avatar.accessorize('blindfold', { enabled: false });
avatar.setStage({ view: 'portrait', lighting: 'moonlight' });
avatar.state('Listening');
avatar.state(null); // Return to the Python HUD state.
avatar.lipSync({ aa: 0.5, oh: 0.1 });
avatar.lipSync(null); // Return to audio analysis.
const appearance = avatar.getAppearance();
appearance.face.irisLeft = '#73578e';
appearance.face.irisRight = '#648a92';
avatar.setAppearance(appearance);
const vrmBlob = await avatar.exportModel('vrm');
```

`options()` returns the current mesh catalog. `getAppearance()` and `getStage()` return copies. Programmatic edits go through the same state validation, persistence and undo history as the controls.

## Build and verify

The prebuilt files in `dist` are included for normal Python-only startup. To change the React/TypeScript interface, install Node.js, then run these commands from this directory.

```powershell
npm ci
npm run build
npm test
npm run test:ui
```

The UI uses React, TypeScript, Zustand and Tailwind utilities. React Three Fiber advances the shared Three.js scene. Three.js, its loaders, OrbitControls and three-vrm share one locally bundled Three module. `engine.js` applies mesh/material edits. `export-model.js` preserves the VRM document. `import-wearable.js` validates and rebinds imports. `performance.js`, `speech.js` and `stage.js` drive motion, audio and camera/light settings.

From the repository root, `python build_studio_assets.py` rebuilds the fitting library using NumPy and PyAV installed in the project environment. `tools/blender_barrette.py` rebuilds the example using Blender 4.5's background Python runtime.

## Scope and visual quality

All five preset exports are reloaded with Three.js in the automated engine tests. Earlier two-preset exports were also checked with the Khronos glTF validator. The current build's loader checks are separate from external application certification. Test a downloaded file in its intended target application before relying on identical material rendering.

See [premium brief coverage](../../docs/premium-avatar.md) for the exact implemented controls, missing production assets and preparation workflow. The existing mesh is improved in place. It is not a newly sculpted AAA character.

The included wardrobe and hair variations are authored from the existing Riruru geometry and procedural fitted surfaces. They provide working selectable assets. Hand-sculpted production garments, high-density individual hair strands, sculpted facial detail and motion-captured walking/sitting clips would need additional art assets. Walking and sitting currently use blended procedural bone poses. Hair, earrings and skirt hems use spring joints and colliders, while full fabric simulation is outside this implementation. Some clothing combinations and extreme poses can intersect. Use the asset importer to replace pieces with more detailed fitted assets.

Lip synchronization is audio-reactive and approximate. It has no phoneme aligner. Material finish uses MToon and PBR, a small environment map, studio lights and a soft contact-shadow decal. Full screen-space ambient occlusion and skin subsurface scattering are outside this implementation. Lite rendering limits resolution and frame rate for integrated graphics. Smoothness still depends on the browser, graphics driver and other running applications.
