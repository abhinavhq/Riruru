# Aurora acceptance tests

## Automated in this increment

- Optional walking suspends for speaking and resumes when speech ends.
- Listening keeps the pose idle; inactive activity does not change a manually chosen stage motion.
- Run all Python and Node regressions, the studio build, JavaScript syntax checks and diff checks.

## Required live checks

- Load the configured Crimson Orchid and bundled studio avatars in the real viewer. Save screenshots and check that listening, thinking, speaking, interruption, walking and sitting transition without clipping or stuck poses.
- Play real speech and interrupt during buffering and playback; verify one audio owner, mouth reset and motion restoration.
- Verify wardrobe, room, memory, learning and privacy controls through a complete browser journey.
- Measure startup, idle/active CPU and RAM, Intel GPU frame rate and audio latency on the target Samsung laptop. Run repeated avatar/room changes and a sustained session.
- Review accessibility, security, asset rights, installation and recovery before release acceptance.
