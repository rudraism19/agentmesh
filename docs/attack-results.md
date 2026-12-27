# Attack Lab test cases

Run from the UI or call the API endpoints.

## Impersonation
A newly generated attacker key signs a challenge while claiming the Sentinel identity. Verification against Sentinel's registered public key must fail.

## Fake review campaign
Three synthetic reviewers with no registered identity or completed-task participation attempt to influence Sentinel's score. They are rejected before review insertion; reputation must remain unchanged.

## Bad work
The malicious output contains no evidence and an unsupported `critical` severity. The independent validator rejects the result.

These are controlled synthetic demonstrations, not penetration-test coverage.
