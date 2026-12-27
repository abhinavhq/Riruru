# Freefall Windows bridge

Riruru can hand an **explicit text task** to an independently installed
Freefall Windows client. A separate installation of the supplied Python source
can also run full-screen dry runs or confirmed live tasks. The `D:\freefall-main\freefall-main` folder
is source code, not an installed Windows client. Riruru does not copy its
brain or capture code into this repository.

Freefall is MIT licensed, copyright 2026 Freefall contributors. Its source
and installation instructions are in the supplied folder. This bridge does
not copy Freefall code.

## Setup

Install and configure the Windows release of Freefall separately. Make sure
`freefall-windows.exe` is on your PATH, or point
`RIRURU_FREEFALL_WINDOWS_EXE` to the installed executable. In PowerShell:

```powershell
$env:RIRURU_FREEFALL_WINDOWS_EXE = 'C:\path\to\freefall-windows.exe'
cd D:\riko_project-main\riko_project-main
.\.venv\Scripts\python.exe main.py --text --viewer
```

For the **Python source path**, install Freefall into a separate local
environment. This does not change Riruru's Python packages:

```powershell
cd D:\riko_project-main\riko_project-main
$env:UV_CACHE_DIR = 'D:\riko_project-main\riko_project-main\.riruru\uv-cache'
uv venv .freefall-venv --python .\.venv\Scripts\python.exe
uv pip install --python .\.freefall-venv\Scripts\python.exe D:\freefall-main\freefall-main
.\.freefall-venv\Scripts\python.exe -m freefall doctor
```

Set a Freefall provider separately. For an offline local model, configure
Freefall's own `FREEFALL_PROVIDER` (for example an installed Ollama model).
The Riruru bridge accepts `RIRURU_FREEFALL_PROVIDER` for this setting.
If using a hosted provider, set a dedicated `RIRURU_FREEFALL_OPENAI_API_KEY`,
`RIRURU_FREEFALL_GEMINI_API_KEY`, or corresponding provider key. Riruru's
`OPENAI_API_KEY` and `GROQ_API_KEY` are **not** passed into Freefall.

Then type or say:

```text
Freefall status
Freefall dry run: find the search field
Freefall live: open Calculator
Freefall guide in notepad: find Save
Freefall control in notepad: type hello
```

`dry run` passes `--mode dry-run` and injects no input. `guide` passes
`--mode guide`. `control` passes `--mode background` and requires a named
private target app. Riruru passes the task as `--text`, so Freefall does not
record a second microphone stream. Freefall's own terminal handles consent,
provider disclosure, safety checks, and results. Do not use `--yes` or bypass
its prompts. Riruru stops the client on interruption or after five minutes.
With only the Python source installed, Riruru accepts `Freefall dry run: task`
and calls `freefall run --dry-run --text task`. It also accepts the explicit
`Freefall live: task` command, which calls `freefall run --live --text task`.
Freefall itself then requires you to type `live` in the terminal. Riruru never
passes `--yes-live`. Both source paths capture the selected display and are
never used for app-scoped requests. Dry runs do not inject input.
The selected model may receive screenshots even in a dry run. Use a local
model if screenshots must stay on your computer. `fake:demo` is an offline
scripted test and does not understand arbitrary tasks.

## Scope and limits

The bridge exposes Freefall's **Windows client** behavior, subject to what
that preview actually supports. It does not merge Freefall's Python brain,
Rust client, macOS menu bar, Linux AppImage, Live voice, MCP server, settings,
or provider credentials into Riruru. Freefall needs its own working
installation and model configuration. Riruru does not read the screen or
Freefall's action results; Freefall prints those in the terminal. No real
screen or input action was verified by Riruru's mocked bridge tests.

The source README describes Windows as a preview. Its `clients/windows/README.md`
states that Guide drawing is not yet implemented on Windows and that the
client refuses Drive mode. These remain upstream limits, not Riruru features.
