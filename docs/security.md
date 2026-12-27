# Security model and limitations

- Ed25519 signatures verify possession of the registered private key.
- Public keys are exposed; private demo keys are stored outside source control under the configured key directory.
- On startup, missing or invalid demo keys are regenerated and the corresponding public key is rotated in the database.
- Capability matching is not authorization by itself: active status and explicit permissions are also checked.
- Reviews require a completed task, participation by both agents, no self-review, and no duplicate reviewer-target-task tuple.
- The review endpoint and fake-review simulation share the same eligibility validation function.
- The workflow and bad-work simulation share the same finding validator.
- CORS origins are configured with the comma-separated `CORS_ORIGINS` environment variable.

## Not production-hardened
Use owner authentication, explicit key rotation/revocation workflows, KMS/HSM storage, rate limiting, signed append-only audit checkpoints, database migrations, transactional concurrency controls, unique review constraints, and stronger Sybil resistance before real deployment. A signature does not establish an agent's truthfulness, competence, or ownership identity.

The demo uses a synchronous worker flow. Pause/cancel requests are observed between specialist steps; this is not a durable distributed job queue.
