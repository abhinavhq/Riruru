# Freefall Windows bridge

Riruru can hand an **explicit text task** to an independently installed
Freefall Windows client. The supplied `D:\freefall-main\freefall-main` folder
is Freefall source code, not an installed Windows client. Riruru does not
install its dependencies or copy its brain into this repository.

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

Then type or say:

```text
Freefall status
Freefall dry run: find the search field
Freefall guide in notepad: find Save
Freefall control in notepad: type hello
```

`dry run` passes `--mode dry-run` and injects no input. `guide` passes
`--mode guide`. `control` passes `--mode background` and requires a named
private target app. Riruru passes the task as `--text`, so Freefall does not
record a second microphone stream. Freefall's own terminal handles consent,
provider disclosure, safety checks, and results. Do not use `--yes` or bypass
its prompts. Riruru stops the client on interruption or after five minutes.

## Scope and limits

The bridge exposes Freefall's **Windows client** behavior, subject to what
that preview actually supports. It does not merge Freefall's Python brain,
Rust client, macOS menu bar, Linux AppImage, Live voice, MCP server, settings,
or provider credentials into Riruru. Freefall Windows needs its own working
installation and model configuration. Riruru does not read the screen or
Freefall's action results; Freefall prints those in the terminal. No real
screen or input action was verified by Riruru's mocked bridge tests.

The source README describes Windows as a preview. Its `clients/windows/README.md`
states that Guide drawing is not yet implemented on Windows and that the
client refuses Drive mode. These remain upstream limits, not Riruru features.
