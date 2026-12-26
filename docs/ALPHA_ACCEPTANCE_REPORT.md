# Alpha acceptance report

The local guided acceptance command is implemented: `main.py --alpha-acceptance`. It asks for pass, fail, or skip on 16 physical checks, including microphone, audible speaker, wake word, conversation, interruption, avatar movement, outfit persistence, desktop window, memory, offline operation, sleep/wake, and performance. Use `--alpha-report .riruru/alpha-acceptance.json` to export statuses. Optional note text stays in the session and is not written to the report; only `noteProvided` is exported. Report paths outside the project are rejected.

This is a **manual evidence collector**, not an automated hardware test. No user physical acceptance results have been entered. CLI smoke checks verified both quitting before the first check and exporting a completed report with 16 skipped results and zero passes. Its implementation passed two focused unit tests. The full regression passed **144 Python tests**, **21 studio JavaScript tests**, and the studio build. No Alpha build has been prepared or released.

Current blockers: independent local API session authentication; redistribution rights for the tracked ginkgo barrette; reliable repeated Edge visual check; live audible voice and lip-sync acceptance; target Intel GPU and long-session measurements. See [manual checklist](FIRST_LIGHT_MANUAL_TEST_CHECKLIST.md) and [next task](NEXT_TASK.md).

Later Beta checkpoint: a per-run local viewer session was implemented and tested for unauthorized reads and commands. Its same-user Windows threat model and preview handoff still need review; see [Beta acceptance](BETA_ACCEPTANCE_REPORT.md). The physical Alpha results remain unrecorded.
