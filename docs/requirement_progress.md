# Requirement progress for version 0.1

This is initial implementation, not final acceptance.

- F-01: Dealer add/view/edit/status, duplicate checks, and shift-based deactivation guard implemented.
- F-02: Qualification add/remove/duplicate checks implemented; future-assignment guard pending.
- F-03: Table add/view/edit/status implemented; assignment-related checks pending.
- F-04: Shift create/view/delete, overnight and overlap checks implemented; editing pending.
- F-05–F-08: Assignment conflicts, breaks/relief, daily filters/gaps, and printing pending.
- N-01: Persistence and rollback covered by initial integration tests.
- N-02: Full specified workload/performance testing pending.
- N-03: Labels, errors, and focus styling implemented; manual keyboard acceptance pending.
- N-04: Chrome/Edge acceptance and Windows verification pending.
- S-01: Login checks, logout invalidation, and 30-minute inactivity expiry tested.
- S-02: Argon2id hashing, HttpOnly/SameSite cookies, CSRF implemented. Localhost only;
  network HTTPS deployment and its verification pending.
- S-03: Input checks, safe SQL, output escaping, and concurrent shift protection tested.
  Concurrent assignment validation will be added with assignments.
- S-04: Fictional data only; database/secrets excluded from Git and static downloads.
  Local operating-system permissions should also be reviewed on the student's computer.
- S-05: Audit logging not yet implemented.

Design differences at this stage: no revision column/stale edit protection, no assignment
or break tables, and no audit log. Session CSRF is implemented now; network deployment is not.
