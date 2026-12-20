# Synapse test report

19 December 2026:

| Check | Result |
|---|---|
| Focused learning module and same-origin HTTP | 2 passed; clear, prompt removal, undo, invalid category and API persistence covered |
| Full Python regression | 122 passed |
| Node studio regression | 20 passed |
| Studio TypeScript/build and companion syntax | Passed |
| Visible Response learning panel | Not verified: browser/desktop access failures |
| Live model/provider and physical voice | Not tested |

The UI route still needs a real browser journey: save, select **No preference**, refresh, undo, erase and reload; then one live voice turn with the selected preference. Headless Edge timed out at `Page.navigate`, the in-app browser timed out on Windows loopback, and the native Brave helper reported no monitor for the minimized window. These are environment/test-access failures, not evidence that the UI works.
