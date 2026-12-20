# Launch release checklist

**Status: blocked. No installer or release candidate was built.**

| Gate | Result |
|---|---|
| Python, Node, TypeScript/build, synthetic studio smoke | Passed locally: 120 Python, 17 Node, build and UI assertions |
| Git-tracked release inventory | Blocked: `client/studio/assets/ginkgo-barrette.glb` has unknown redistribution rights |
| Crimson Orchid composite | Local only; excluded from Git, must stay out of public packages |
| Native WebView2 full user journey | Not verified on target laptop |
| Physical mic/speaker and provider setup | Not verified |
| Installer, clean install, upgrade, uninstall, recovery | Not implemented or tested |
| Signed update, credentials, backup encryption | Not implemented or verified |
| Dependency and asset license notices | Incomplete |
| Intel GPU and long-session performance | Open |

A metadata permission flag is only one signal; it cannot certify all component licenses.
