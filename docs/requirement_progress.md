# MVP requirement status

Implemented does not mean every acceptance criterion has been verified.

| Requirement | MVP status |
|---|---|
| F-01 dealers | Add/edit/status and unique IDs; block deactivation while ongoing/future shifts exist. |
| F-02 qualifications | Add/remove with duplicate checks; protect qualifications used by ongoing/future assignments. |
| F-03 tables | Add/edit/open/closed; protect ongoing/future assignments when closing or changing game. |
| F-04 shifts | Create/edit/delete; overlap, overnight and dependent-record checks. |
| F-05 assignments | Create/edit/delete; qualification, open table, shift containment and conflict checks. |
| F-06 breaks and relief | Break CRUD and conflict checks; split assignments and assign relief manually. |
| F-07 daily schedule | Date/dealer/table filters, overnight intersection and selected-table coverage gaps. Review one calendar day at a time. |
| F-08 printing | Print button and Letter CSS supplied. Browser/physical output acceptance pending. |
| N-01 persistence | Restart, failed-write rollback and upgrade preservation covered by tests. |
| N-02 performance | Full prescribed workload and response-time acceptance pending. |
| N-03 accessibility | Labels, text errors and focus styling supplied. Manual keyboard review pending. |
| N-04 browsers | New Windows Chrome/Edge acceptance checks pending. |
| S-01 authentication | Protected routes, logout invalidation and idle timeout tested. |
| S-02 password/session security | Argon2id, CSRF, HttpOnly/SameSite. Localhost only; network HTTPS pending. |
| S-03 validation | Server-side rules, parameterized values, escaping and serialized scheduling writes. |
| S-04 access/data | Fictional records; no public DB download; secrets/database excluded from Git. Check local OS permissions separately. |
| S-05 audit | Successful record mutations log actor, UTC time, action and record ID atomically. Latest 200 shown, all retained without automatic purge. No UI deletion. No retroactive history; 90 elapsed days not yet observed. |

Remaining design differences: assignment and break rows store dealer IDs and intervals
instead of shift IDs; containment is enforced in application transactions. No stale-edit
revision check. SQLite local storage and manual relief remain deliberate design choices.
An older nonconflicting edit can overwrite a newer edit to the same record. No network
hosting, automatic optimization, payroll or labor-policy enforcement is provided.
