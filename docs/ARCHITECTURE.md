# Riruru architecture as implemented

`main.py` parses startup modes, loads YAML and saved settings, configures runtime state, starts the local viewer and then runs typed or spoken interaction. `riko/asr.py` converts recorded speech; `riko/llm.py` routes commands and chat; `riko/tts.py` returns speech audio. The viewer serves a local API and the Three.js/VRM avatar. The studio's React/TypeScript source and built browser modules live under `client/studio/`.

```mermaid
flowchart LR
  User --> Main[main.py]
  Main --> Runtime[riko/runtime.py]
  Main --> Viewer[riko/viewer.py]
  Main --> ASR[riko/asr.py]
  ASR --> LLM[riko/llm.py]
  LLM --> Tools[Commands and approved plans]
  LLM --> Memory[SQLite memory and cognition]
  LLM --> TTS[riko/tts.py]
  TTS --> Viewer
  Viewer --> Avatar[Three.js VRM and studio]
```

The runtime inbox, messages, avatar actions and settings are shared through `riko/runtime.py`. The 4.0 brief asks for stronger typed events and validated transitions; these are not yet unified. Generated plans in `riko/tasks.py` require a preview and `approve plan`. Browser, file, messaging and operating-system handlers retain their own command rules.

Privacy boundaries: `.env` and the SQLite memory database are local and Git-ignored. Cloud providers receive content only when their routes are selected. `--offline-ai` forces local chat, transcription and speech, but explicit web tools and plugins can still use the network. Camera access is not requested at startup. The local VRM composite is restricted and omitted from Git; a bundled studio VRM provides fallback on fresh clones.

Phase 1 gaps: a versioned event schema, service health API, migrations, crash recovery and hardware-backed performance measurements. Existing interfaces should stay compatible while these are added.
