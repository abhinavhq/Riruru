# Veritas: first independent security and evidence check

This is a bounded audit of the private local viewer boundary at source revision `23e15c2` with local uncommitted test and documentation changes. It is not an independent certification of the complete Riruru ecosystem.

## Verified architecture and evidence

| Capability | Source evidence | Independent check | Status |
| --- | --- | --- | --- |
| Private viewer access | `riko/viewer.py` issues a per-run token and requires its session cookie for the real viewer | `tests/test_viewer_session.py` starts a session-protected HTTP server and denies page/API requests without a cookie | Verified locally at HTTP level; browser and hostile local-process testing open |
| Private link claim | `riko/viewer.py` redirects after exchanging a URL token for an HttpOnly, SameSite=Strict cookie | Test checks 303 redirect, removal of token from the URL and cookie attributes; wrong token denied | Verified locally at HTTP level |
| Local Origin and Host enforcement | Handler validates Host and Origin | Test denies a foreign Origin even with a valid cookie and denies a foreign Host | Verified locally at HTTP level; headers can be forged by processes running as the same OS user |
| Math API with authorization | `riko/math_engine.py` and `/api/math` | Test sends a permitted calculation only after obtaining the test cookie | Verified locally with deterministic input |
| Stable release eligibility | `tools/stable_gate.py` | Tool exited 1: ginkgo barrette redistribution is not cleared and physical acceptance report is absent | Blocked |

The prior Fortress audit described the loopback API as relying only on Host/Origin. That finding was stale after the private session implementation. The audit now states what the current code and the new negative tests demonstrate. The test does not assert protection against malicious code already running under the user's Windows account.

## Regression and diagnostic results

- Full Python suite: **180 tests passed**.
- Studio JavaScript suite: **25 tests passed**.
- Studio TypeScript/build: passed, with no generated bundle changes in the working tree.
- `main.py --doctor`: core dependencies, configuration, VRM container/bones and SQLite quick check passed. The memory line reported 4.5 GiB available at that moment; it is not a workload benchmark. Audio, service connectivity and graphics were not checked.
- Stable gate: nonzero exit as intended, for asset rights and absent physical acceptance. No release candidate was produced.

## Priority findings

1. **Release blocker:** verify redistribution rights for `client/studio/assets/ginkgo-barrette.glb` or replace it with a cleared asset, then perform physical voice/avatar/native-window and Intel graphics acceptance.
2. **Security review:** test session handling in a real browser and assess local same-user process threats. The new HTTP tests are not a penetration test.
3. **Evidence freshness:** historical documents include old test counts and runtime claims. Use the source revision and environment for each acceptance result; do not promote old screenshots or mocked tests to current physical evidence.

No new feature or external asset was introduced. The only product-facing text change updates the README test count. The broader Veritas capability and adversarial evaluation roadmap remains open.

## Continued evidence-integrity repair

The Paragon runner previously accepted any custom manifest that reused `paragon-math-v1`, including a single easy case, and could label its passing score as the official evaluation. `tools/paragon_eval.py` now checks the canonical content hash for that ID. Custom fixtures must use a `test-` ID, and results record both the canonical fixture hash and the evaluated Math engine source SHA-256 alongside the existing raw manifest hash, revision and dirty-worktree flag. Invalid thresholds are rejected. This is an integrity check for accidental or simple fixture substitution, not tamper-proof signing: someone who can edit both source and report can still forge local evidence.

The new adversarial regression attempts to impersonate the official fixture and is rejected. The official six-case run still passed 6/6. Full regression after this continuation: **181 Python tests**, **25 studio JavaScript tests**, studio build and `git diff --check` passed. No physical, external-provider or independent third-party certification was performed.

## Visible browser continuation

With `main.py --studio --no-browser` launched outside command isolation, the in-app browser opened the private viewer link and landed at `http://127.0.0.1:8080/?lite=1`, with the session token removed from the visible URL. The configured Crimson Orchid avatar rendered. Face changed framing, and Walk produced different leg positions in two successive screenshots; Idle was restored before closing the tab. The browser's error-log query returned an empty list during this short check. This confirms a positive local viewer journey, not a frame-rate, long-session, microphone or lip-sync result. Screenshots were inspected in the browser tool but were not saved as standalone artifacts.

At the narrow browser viewport, the bottom motion bar appeared crowded and its rightmost control was partially clipped. This needs a dedicated responsive-layout fix and a repeat visual check. The studio process was stopped after inspection.

Omega Prime follow-up repaired this at 375 × 760. A fresh browser load showed all eight controls in two rows with no horizontal bar overflow. See [Omega Prime progress](OMEGA_PRIME_PROGRESS.md).
