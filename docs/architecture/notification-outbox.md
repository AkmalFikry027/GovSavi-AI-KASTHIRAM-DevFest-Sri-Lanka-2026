# Notification outbox

Application lifecycle changes create privacy-minimized outbox records in the
same Firestore transaction as draft, review, document, submission, receipt, or
cancellation changes. The event stores only the owner reference, draft
reference, notification kind, language, deterministic event key, timestamps,
and delivery state. It contains no form answers, document contents, or receipt
details.

The API currently attempts immediate notification publication for low latency.
The transactional outbox is the recovery path if that write fails or the API
process stops after its application transaction. The worker also processes
already-published events safely: deterministic event keys make the existing
notification repository create-once operation idempotent. Delivery is
**at-least-once**, not exactly-once. A crash after notification persistence but
before marking the outbox event delivered may cause a retry, which resolves to
the same notification record.

## Worker operation

Run one bounded batch with:

```sh
python -m app.workers.notification_outbox --once --batch-size 50
```

The worker claims each event transactionally with a 120-second lease, attempts
delivery, and marks it delivered only if it still owns the lease. Expired
leases are eligible for recovery. Failures use sanitized error codes and
exponential delays beginning at one minute, capped at one hour. Events stop
after five attempts and enter `failed` for operator review. Delivered and
exhausted records expire after 30 days using the Firestore TTL field
`expires_at`. Firestore composite indexes for pending retries and expired
leases are in `infrastructure/firebase/emulator/firestore.indexes.json`.

The Cloud Run Job manifest is a template only. A Cloud Scheduler trigger can
invoke it periodically after an operator has approved the required resources.
Job execution, Scheduler invocations, Firestore reads/writes, index storage,
and log ingestion may incur charges under the selected Google Cloud project;
estimate these using the project’s region, expected event volume, and current
pricing before provisioning. No job, scheduler, IAM grant, index, or cloud
resource has been created by this implementation.

The runtime service account needs Firestore data read/write permission. Google
lists `roles/datastore.user` as a project-level role that provides database
data read/write access, so it can reach all Firestore databases in the project;
it does not scope access to these collections. An environment owner should
review that reach before granting the role. A custom role can narrow permissions
but does not replace application-level owner checks. See the [Firestore IAM
role reference](https://cloud.google.com/iam/docs/roles-permissions/firestore).

Firebase ID token signature verification uses public signing keys. This backend
sets `check_revoked=True`, which asks the Firebase Authentication backend to
check session status and requires user read access (`firebaseauth.users.get`).
The session-revocation workflow also updates refresh-token state
(`firebaseauth.users.update`). Prefer a custom role containing only the
required read/update permissions over Firebase Authentication Admin. Validate
the final grants against the SDK calls before deployment. See [Firebase Auth
IAM roles](https://cloud.google.com/iam/docs/roles-permissions/firebaseauth)
and [Firebase session revocation behavior](https://firebase.google.com/docs/auth/admin/manage-sessions).
Use Application Default Credentials / Cloud Run workload identity, not
exported service-account keys.

## Local and emulator validation

Unit tests use synthetic account IDs and in-memory repositories. Firestore
Emulator tests verify transactional event creation with application updates,
leases, retry exhaustion, duplicate processing, and restart recovery. Emulator
results do not establish production Firestore IAM, index deployment, or
delivery latency.
