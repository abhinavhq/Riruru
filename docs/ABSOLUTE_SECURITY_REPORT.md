# Absolute security report

The new viewer diagnostic binds only to `127.0.0.1` on an ephemeral port and shuts down after two read-only requests. It does not activate camera, microphone, cloud services or plugins. It does not prove that the existing local API has independent session authentication. Plugin isolation, local API authentication and data-at-rest protection remain open; see [Fortress security audit](FORTRESS_SECURITY_AUDIT.md).
