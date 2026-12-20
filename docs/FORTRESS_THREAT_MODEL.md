# Fortress threat model — initial boundary map

**Assets:** private memories and transcripts, `.env` provider credentials, microphone/camera/screen access, local files, paired-device token, locally owned avatar assets, and execution privileges of Riruru's process.

**Entry points:** voice/text commands, loopback HTTP viewer/API, optional paired HTTPS phone server, Python plugins, browser/document/search results, imported VRM/GLB files, local settings and future release artifacts.

**Trust boundaries:** the user intentionally launching Riruru; same-origin browser page to local API; local processes to loopback service; paired phone to remote service; model output to tools; untrusted content to prompts; plugin files to Python interpreter. A user-authored plugin is still executable code with Riruru's process privileges.

**Immediate verified weakness:** prior default startup imported every `plugins/*.py` file, allowing a newly placed file to execute on launch. Default startup now calls `plugins.configure(False)`; explicit `--enable-plugins` is required to import those files. This reduces accidental execution but does not sandbox an opted-in plugin.

**Open boundaries:** local API writes check Host and Origin but have no independent session credential; a malicious same-user local process can forge HTTP headers. Remote pairing and token lifecycle have loopback tests, not a physical-network security review. SQLite memories and `.env` are local files without a proven encrypted vault. Model prompt instructions do not constitute authorization for tools.
