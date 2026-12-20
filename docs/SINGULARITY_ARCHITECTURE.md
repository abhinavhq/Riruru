# Singularity architecture

`riko/tasks.py` is the current bounded plan executor. It requests at most eight supported command strings, previews them, and requires approval within five minutes. The pending plan is process memory, tied to the current runtime session. It is not a durable workflow engine or multi-agent scheduler. A failed command handler now stops the plan at its step boundary and returns a concise failure category without leaking exception details. Later steps are skipped. Existing command handlers, permissions and runtime status messages remain in use.
