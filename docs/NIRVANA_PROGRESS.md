# Nirvana progress

19 December 2026: audited the current prompt, companion context, response learning and reply pipeline. Fixed a contradiction: the default system prompt demanded “senpai” and the context asserted it was the user's preferred name even when no name had been set. The default now allows it only when welcome; the saved neutral preference removes vocative uses in replies, including canned command replies. An ordinary explanation of the word remains unchanged. Added a pipeline integration test.

Three focused learning tests and the full 123 Python tests passed. No live model or physical speech turn was performed. The visible browser and native desktop acceptance gates remain open.
