# Workflow engine status

The current plan is an in-memory, one-session sequence with a five-minute approval deadline. It has no scheduler, triggers, persistent checkpoints, retries, dependency graph, workflow import/export or background execution. The new failure boundary catches a handler exception, reports its exception class in status, stops later steps and asks the user to review previous results. An earlier handler response is a reported result, not proof that the outside world changed as intended. Do not automatically retry a partially executed plan.

A durable engine would need a versioned state store, idempotency/compensation design, permission scopes, recovery rules, a visible task log and cancellation tests before enabling background work.
