# Synapse acceptance tests

## Automated now

- Reject preference categories and values outside the fixed allowlist.
- Persist approved choices and include them in the prompt; leave feedback notes out of the prompt.
- Reject rollback when a newer choice conflicts, restore the immediately prior choice, and erase all learning data on request.
- Enforce same-origin JSON API access and return current state.
- Run Python, Node, syntax, and diff checks after changes.

## Still required

- In a live local viewer, save both choices, refresh, inspect learning history, undo, and erase/reload. Confirm keyboard and screen-reader labels.
- Run a real short and detailed voice turn with an available provider and verify the preference affects replies without degrading personality or making unsupported claims.
- Measure prompt lookup latency, startup, CPU, RAM, GPU, and audio response timing on the Samsung laptop.
- Exercise Aether/Lumina's actual avatar, audio, and pose gates before claiming those phases verified.
- Add and test explicit approval, expiry, correction provenance, and scoped conflict rules before automatic extraction.
