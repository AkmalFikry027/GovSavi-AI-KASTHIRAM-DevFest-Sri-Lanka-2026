# Cloud Run deployment preparation

This is a deployment template, not evidence of a deployed service. Before use,
render every `${...}` placeholder and review the configuration with the
environment owner. No cloud resource was created by this change.

## Identity and IAM

Use a dedicated runtime service account with only the permissions needed by the
selected adapters: Firestore read/write access to the application database and
Firebase Authentication token verification metadata access. Prefer workload
identity and Application Default Credentials; do not mount service-account
keys. The deployer needs Cloud Run deployment permissions and permission to
`iam.serviceAccounts.actAs` the runtime account. Restrict Firestore access at
the narrowest available database/project boundary and audit grant changes.

## Secrets and runtime configuration

The service currently does not need a Gemini key: `AI_PROVIDER_ENABLED` stays
false. If a future approved environment enables Gemini, store the credential in
Secret Manager, grant the runtime account access to that single secret, and map
it with a pinned secret version. Never put secret material in this manifest or
mobile configuration. Configure project, region, image digest, runtime account,
Firestore database ID, trusted hosts, CORS origins, and logging level before
deployment. Production settings validation must pass before releasing an
image.

The container listens on port 8000 as non-root and exposes `/api/v1/health` for
process liveness only. A successful health response does not prove Firebase,
Firestore, or AI connectivity. Firestore composite indexes are defined in
`infrastructure/firebase/emulator/firestore.indexes.json`; review and apply
the same index file through the approved infrastructure pipeline before
traffic is sent.

## Validation before deployment

1. Build the AMD64 runtime image from the repository Dockerfile and scan it
   with the existing CI security gates.
2. Review the final rendered manifest and IAM grants.
3. Run Firebase Auth and Firestore emulator integration tests and production
   configuration validation.
4. Deploy only after a separate explicit approval, then verify the deployed
   revision, health endpoint, authenticated Firestore operations, logs, and
   rollback path.

Cloud Run deployment, IAM changes, index deployment, Secret Manager changes,
and production Firebase use have not been performed or verified here.
