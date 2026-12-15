# Current Studio 2.0 status

See [the Studio 2.0 report](orchid-studio-2-report.md) for the current implementation, actual asset inventory and tests. The notes below describe the earlier phase.

# Crimson Orchid studio upgrade

The studio extends the existing VRM renderer. Open `http://127.0.0.1:8080/?preview=studio&lite=1` while the local server is running.

Available controls include category navigation, searchable material cards, color and visibility edits, supported roughness, hair length and volume, head size, undo/redo, individual material reset, JSON look import/export, named looks with favorites/duplicate/delete, expression previews, idle/walk/sit, lighting palettes, render-resolution tiers, background color, fullscreen, screenshots and export to VRM. Asset Library displays the loaded model's meshes, materials, humanoid bones and expression names. Saved appearance edits are shared with companion mode through the same viewer.

The cards currently display material names and color accents. Photographic asset thumbnails require separate asset renders. Face and Makeup show available material edits and explain the need for compatible morph targets and texture assets. The original Crimson Orchid file is read without modification. Edits are applied to runtime copies and exported separately. Each export is reopened by the VRM loader before download succeeds.

Further assets and implementation are needed for the full supplied brief. The current character has one fitted outfit, one fitted hairstyle and its existing accessories. The requested wardrobe collections, independent hair modules and shoe catalog require additional rigged meshes. Fine facial, iris and body shaping require compatible morph targets or bounded mesh deformation, which the current studio does not yet provide. Texture painting/import, external wardrobe and animation import, VRMA retargeting, timeline scrubbing, IK editing, look thumbnails/renaming, environment rooms, bloom/depth of field, and natural-language saved-outfit selection remain outstanding. Existing classic studio import capabilities have not yet been ported to the VRM 0 composite.

The browser checks verified material edits and persistence after reload, export/reimport, category navigation, named look saving/duplication, lighting selection, walking, sitting and rotation. The isolated test server omits companion HTTP endpoints, so conversation and voice need a separate end-to-end check.
