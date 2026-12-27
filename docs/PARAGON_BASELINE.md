# Paragon quality baseline: first isolated evaluation

This is a narrow baseline for the existing local Math Studio engine. It is not a certification of Riruru's AI, voice, avatar, desktop or release quality. The Paragon brief covers many more capabilities that remain unverified.

## Implemented evaluation path

- `evals/paragon-v1.json` is a versioned six-case fixture covering exact fractions, decimal representation, precedence, negative powers, division by zero and rejection of executable text.
- `tools/paragon_eval.py` runs only the built-in exact arithmetic engine. It compares actual output to fixture expectations, scores failures as failures, records per-case elapsed time, a UTC timestamp, Python version, commit revision, dirty-worktree flag and manifest SHA-256. It does not read production memory, call a model or use the network. It writes a result only with explicit `--output`.
- Veritas continuation: the official manifest ID is bound to its canonical fixture content. Custom cases use a `test-` ID and cannot impersonate the official six-case run. Reports also record the Math engine source SHA-256; this is local traceability, not a cryptographic signature of the whole application.
- `tests/test_paragon_eval.py` verifies the bundled fixture, failure scoring, manifest validation and explicit persistence.

## Actual result

Command: `.\.venv\Scripts\python.exe tools\paragon_eval.py --output .riruru\evaluations\paragon-math-v1.json` from the project root.

The run passed **6/6 cases** at threshold 1.0 on Python 3.14.0. The result is in `.riruru/evaluations/paragon-math-v1.json` in this local checkout. The worktree was dirty, so commit `c696968` alone does not reproduce this result; use the current source and manifest hash recorded in the JSON. Per-case timings are single samples of local arithmetic, not a statistical latency benchmark.

After this addition, the full Python suite passed **175 tests**, the studio JavaScript suite passed **25 tests**, and the studio build and `git diff --check` passed. These are automated results; no external provider, microphone, rendered-avatar, native desktop, Intel GPU, asset-rights or long-session verification was performed.

## Known quality risks and next task

The local-only Crimson Orchid asset cannot be redistributed without rights review. Physical voice, avatar and hardware gates remain open. A prior studio process printed a private URL but requests from separate tool sessions timed out; the defect backlog records command-session isolation as a possible cause, not a proven application socket bug.

Next, add one real evaluation for a bounded user-facing workflow with isolated fixtures, then compare two saved runs. For character quality, restore visible viewer access and measure actual audio-to-mouth timing rather than relying on mocked tests.
