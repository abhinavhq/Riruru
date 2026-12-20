# Launch test report

Updated 18 December 2026. Local Python suite: **120 passed** in 7.693 s, including three release-preflight tests. Node studio suite: **17 passed**. Studio TypeScript/build passed. Synthetic browser smoke passed controls at 442×760 and 1280×820 and exited 0; temporary Edge-profile cleanup still exceeded three seconds. `git diff --check` passed.

Release preflight ran on the current Git-tracked inventory and returned `readyForPublicPackage: false` because `client/studio/assets/ginkgo-barrette.glb` has unknown rights. This is the expected fail-closed result. No installer, portable binary, signed update, clean-Windows installation, physical audio, native WebView2 session or public deployment was tested in this pass. Prior headless VRM rendering evidence is in [PERFECTION_QUALITY_REPORT.md](PERFECTION_QUALITY_REPORT.md).
