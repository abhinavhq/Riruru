# Mirage animation system

The current rig uses procedural idle, walk and sit motion plus selected authored motion clips and VRM spring bones where present. `client/character-director.js` gives voice/listening states priority over optional activity poses. `client/studio/performance.js` layers face, eyes, visemes, body pose and spring update. It does not provide a general keyframe timeline, motion retargeting or motion-capture fidelity.

The reduced-motion OS setting now removes spontaneous gestures and ambient sway/gaze, dampens breathing, and leaves selected motion and lip synchronization available. A live screenshot or recording is still required to assess transitions, clipping and the preference effect on the target laptop.
