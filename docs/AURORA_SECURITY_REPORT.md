# Aurora security report

The local viewer binds to loopback and already checks the Host header. API POST requests already require a same-origin `Origin` and JSON content type. This batch applies an explicit foreign-Origin rejection to API GET requests as well. The new regression test verifies 403 for `https://example.com` and 200 for the viewer's own Origin.

Requests without an Origin remain allowed for the viewer and local clients. Other local processes can still reach the API; independent session authentication remains a P0 release blocker. Asset redistribution rights and plugin isolation also remain open. This change is a narrow defense, not a complete security audit.
