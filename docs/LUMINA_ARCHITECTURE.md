# Lumina activity architecture

The first slice extends the existing runtime and viewer without a new process or inference model.

1. `riko/activity.py` stores an opt-in pose choice under ignored `.riruru/activity.json`. The only supported poses map to existing VRM motion modes: standing → idle, walking → walk, sitting → sit. It validates input and writes atomically.
2. `riko/runtime.py` includes the activity snapshot in the shared HUD state. `riko/viewer.py` exposes same-origin `GET` and `POST /api/activity` using the existing local API boundary.
3. `client/companion.js` provides manual pose and automatic-routine controls. `client/avatar.js` applies changed activity tokens through the existing studio stage API in both studio paths.
4. `riko/privacy.py` counts the saved activity choice and erases the underlying file and in-memory state on request.

The optional routine is **disabled by default**. When enabled it derives the current pose from local time on each snapshot: standing 06–11, walking 11–17, sitting otherwise. There is no background simulation thread. Reopening recomputes the pose from the current time. These are fictional avatar poses, not claims that Riruru performed real-world activities while the app was closed. User-defined hours, furniture, sleeping, reading, cooking and pathfinding are absent.
