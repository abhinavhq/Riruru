# Infinity OS: three-tool local workspace

The supplied Infinity OS brief spans 310 phases. This checkpoint connects three existing, functional Riruru tools rather than replacing Windows or creating empty app shells.

## Implemented

- A bounded registry describes Math Studio, Developer Studio and Memory using their existing data and controls. `riko/workspace.py` exposes the three tool names, record sources, persistence locations and local viewer permission boundary.
- The Companion Workspace switches between those tools. The selected tool is saved in the browser's existing local storage and restored on reload. Browser data erasure also removes this preference.
- Universal search runs only after the user submits a query. It searches at most 100 recent explicitly saved Math JSON results, the bounded Developer source index and 500 recent saved facts, returning at most 10 results per tool. A result opens its tool. Search has a Cancel button that aborts the browser request and ignores stale results; server-side scans are short and synchronous.
- The two new POST routes use the existing private viewer session, local Host, Origin and JSON checks. No network provider call or background file scan was added.
- An unreadable project file or malformed saved Math JSON is skipped without losing other search results.

## Verification

| Check | Observed result |
|---|---|
| Baseline before change | 168 Python and 24 studio JavaScript tests passed |
| New Python integration tests | Synthetic saved calculation, source line and SQLite fact returned from one query; app filtering, invalid input, Origin rejection, corrupt file and unreadable source passed |
| Full regression | 172 Python tests, 24 studio JavaScript tests, JS syntax check and studio build passed |
| Visible viewer | Switched to Developer, searched `def calculate`, opened the source result, reloaded and saw Developer still selected; switched to Math and Memory, where empty Memory showed its real empty state |
| Compact viewport inspection | A real 371 × 760 browser screenshot showed the Workspace navigation inside the scrollable Companion panel, with the three tool buttons visible across two rows. The avatar remained visible behind the panel. This screenshot was inspected in the browser tool but was not saved as a repository artifact |
| Source-only microbenchmark | Three `workspace.search('def calculate', ['developer'])` calls took 103.0, 91.7 and 93.3 ms; process RSS was 27.5 MiB before and 29.4 MiB after. This is a short source-search measurement, not application startup, idle or GPU performance |

## Limits

The registry covers three existing local tools only. It does not provide process isolation, installed-app lifecycle, device sync, a Windows taskbar or a replacement desktop. Search cancellation was implemented but has not been exercised against a deliberately delayed scan in a browser. The visible viewer test used existing source text; the synthetic three-record search was verified through the local API test, not with private user data. Physical voice, avatar lip sync, native window, Intel graphics and stable release gates remain open.
