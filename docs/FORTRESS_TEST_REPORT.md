# Fortress test report

Updated 18 December 2026. Two new focused plugin-opt-in tests passed: a synthetic plugin containing an import-time side effect did not execute when disabled, executed only after explicit opt-in, and was removed from the active catalog when disabled again; invalid opt-in values were rejected. `main.py --help` displays `--enable-plugins` and labels it trusted in-process code.

Full local regressions passed **122 Python** tests (7.639 s), **17 Node** tests, studio TypeScript/build and synthetic Edge UI assertions at 442×760 and 1280×820. `git diff --check` passed. Synthetic browser cleanup still warned that its temporary Edge profile exceeded the three-second removal window. These checks did not exercise real microphone/speaker, native desktop, paired phone, live provider, plugin process isolation, external penetration test or long-session reliability.
