# Intelligence evaluation — baseline

Status: **not yet evaluated end to end** for Riruru 5.0. The 108 Python regressions include mocked conversation and command routes; they do not measure answer quality, tool-selection accuracy, uncertainty calibration, personality consistency or model latency. No private conversation dataset was collected for this audit.

Before adaptive routing, create a small user-approved, redacted evaluation set containing grounded questions, unsupported requests, explicit corrections and approval-required tasks. Score factual support, command outcome, false success claims, privacy boundary, latency and correction behavior separately. Run the same cases against the existing route first; retain only consented examples. See [SINGULARITY_REPORT.md](SINGULARITY_REPORT.md).
