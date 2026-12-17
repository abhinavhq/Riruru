# Nexus integration coverage

This is an implementation inventory, not a promise that every named service works. The repository contains existing browser, YouTube, messaging, web, desktop, plugins and remote modules. Account-specific paths are not verified live by the current tests.

| Requested area | Current status |
|---|---|
| Optional phone page | Existing HTTPS dashboard, now with a versioned v1 API seed; tested on loopback only |
| Windows companion | Existing optional WebView2 window and floating avatar path; native behavior unverified this session |
| Browser | Existing site controls; no browser extension |
| Productivity accounts | No verified Google/Microsoft/Notion/Todoist/Trello integration hub |
| Development | Existing repository/file commands; no VS Code or JetBrains extension |
| Messaging and entertainment | Existing service-specific modules; live account and app behavior unverified |
| FITORA, JOI, Nova, Heimdall, EON | No adapter; APIs were not inspected or assumed |
| Home Assistant, OBS, distributed workers | No adapter or worker infrastructure |
| Android/iOS | No native application |

Each future adapter needs an actual authorized API, credentials handled outside source, permission scope and a real integration test. See [NEXUS_ROADMAP.md](NEXUS_ROADMAP.md).
