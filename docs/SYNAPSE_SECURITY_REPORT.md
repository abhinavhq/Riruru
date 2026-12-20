# Synapse security status

The response preference API accepts only the known `length` and `address` categories and their finite values, plus `null` to clear. The added test rejects an invalid category type. Clearing removes only the selected preference; history remains for conflict-aware undo until the user erases response learning. Feedback notes are stored locally and do not become model instructions. No model weights, plugin permissions, camera access, or autonomous task execution changed.

Open Fortress findings remain material: loopback API writes rely on forgeable Host/Origin headers, opted-in plugins run in process, sensitive data storage lacks a verified vault, and asset rights block public packaging. The existing browser UI was not visually verified in this run. See [FORTRESS_SECURITY_AUDIT.md](FORTRESS_SECURITY_AUDIT.md).
