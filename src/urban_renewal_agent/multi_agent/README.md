# M1 local A2A collaboration

This package contains the M1 coordinator and policy-agent boundary.  It owns
only local A2A task envelopes and their SQLite mapping; it reaches policy
evidence exclusively through the existing public RAG API.  It must never read
the RAG database or manufacture a policy claim.

The initial implementation supports `cityagent.policy-task.v1` through the
A2A 1.0 REST task endpoints.  It uses a shared bearer token and is intended
only for loopback or an internal Compose network.
