# Synapse plugin SDK status

There is no stable or sandboxed third-party SDK. `riko/plugins.py` supports trusted local Python tools only when started with `--enable-plugins`; loading executes plugin code in the Riruru process. Default startup does not import these plugins. Do not install or run an untrusted extension, publish a plugin marketplace, or claim permission isolation from the current manifest check.

A versioned SDK needs a declarative manifest read before execution, explicit permissions, process isolation, resource limits, health checks, revoke/uninstall behavior, a supported compatibility contract and adversarial tests. Optional MCP servers would also require explicit server and tool approval. The current code is not that contract.
