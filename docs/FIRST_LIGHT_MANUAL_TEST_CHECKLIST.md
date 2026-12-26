# First Light physical acceptance checklist

Run on the target Samsung laptop. Record actual result, time, device, and relevant logs; leave unchecked items pending.

- [ ] Start `main.py --studio --no-browser`; open `http://127.0.0.1:8080/?lite=1` in a normal browser and capture a screenshot and console errors.
- [ ] Click Greet Riruru; confirm audible output and visible mouth movement. Record any gap between audio and motion.
- [ ] Start Lite mode with the selected microphone and speaker. Speak one short phrase; compare transcript to the phrase and record ASR, reply, and voice timings.
- [ ] Test wake word, interruption, pause, Resume mic, and device switching without interpreting speaker output as user speech.
- [ ] Check outfit save/reload, idle/walk/sit, and avatar rotation in the visible viewer.
- [ ] Test the native desktop window for drag, pin, transparency, audio, and clean shutdown.
- [ ] Record Lite FPS, CPU, RAM, and GPU use at idle and during speech.
- [ ] Test sleep/wake and network disconnection recovery.

The automated 141 Python tests, 21 JavaScript tests, and build passed. They do not replace these physical checks.
