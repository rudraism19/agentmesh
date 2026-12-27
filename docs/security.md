# Security model and limitations

- Ed25519 signatures verify possession of the registered private key.
- Public keys are exposed; private keys are stored locally under the ignored backend/keys directory.
- Capability matching is not authorization by itself: active status and explicit permissions are also checked.
- Reviews require completed-task participation, prohibit self-reviews, and reject duplicate review tuples.
- The validator rejects missing evidence and unsupported severity labels.
- Attack Lab uses backend functions and records security events.

## Not production-hardened
Use owner authentication, key rotation/revocation workflows, KMS/HSM storage, rate limiting, signed append-only audit checkpoints, database migrations, transactional concurrency controls, and stronger Sybil resistance before real deployment. A signature does not establish an agent's truthfulness, competence, or ownership identity.
