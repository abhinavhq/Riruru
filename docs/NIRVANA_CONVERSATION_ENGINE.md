# Nirvana conversation engine

`riko/llm.py` routes explicit local commands before model completion, then reflects and returns one answer. `riko/learning.py` stores a finite, user-approved address preference. The neutral option now applies to the shared reply output after reflection, so command and model answers follow the same choice. It removes prefix/suffix vocative “senpai” while preserving text such as “The word senpai means senior.” `riko/companion.py` no longer invents a preferred name when none is configured.

This is a narrow consistency repair, not a new natural-language engine. It does not guarantee elimination of every pet name or repeated phrase, and it does not prove real voice delivery. Transcript retention remains controlled by the existing privacy setting.
