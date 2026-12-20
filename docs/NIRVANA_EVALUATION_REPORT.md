# Nirvana behavioral evaluation

Reproducible local case: set the address preference to neutral, pass “Done, senpai.” through the reply pipeline, and expect “Done.” Prefix “Senpai, I can help.” also loses the vocative; “The word senpai means senior.” stays intact. These cases passed in `tests/test_learning.py`. They check a user boundary, not general conversation naturalness.

A live evaluation still needs representative voice conversations, ambiguity, humor, repetition, uncertainty, memory accuracy, interruption and multilingual cases with human review. No arbitrary quality score is assigned.
