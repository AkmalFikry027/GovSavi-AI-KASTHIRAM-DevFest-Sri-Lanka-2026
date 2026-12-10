# Demo Readiness and Script

## Readiness

**Ready only with documented limitations.** Backend fixture journeys pass and
mobile navigation is present in source, but Flutter runtime validation is
blocked and the embedded Compose backend lacks Journey Preview. Keep all mobile
live feature flags false; mock mode is the default. No production Firebase,
Firestore, or Gemini integration is claimed.

## Controlled script

1. Start the app in default demo/mock mode and choose English, Sinhala, or Tamil.
2. Open Life Navigator, choose the birth event, then inspect
   `srv_birth_certificate_copy`: show its four demo steps and explicitly empty
   document list/missing-information notice.
3. Open the civil-service retirement event and show
   `srv_senior_pension`, labeled demo/unverified. Do not describe age-based
   eligibility or requirements.
4. Ask GovAI a general informational question. Explain that critical
   application/fee/document questions may return insufficient information.
5. If demonstrating the mock passport preview, label all fixture content as
   simulated and show four steps/three fixture documents. Do not say an
   application was submitted.
6. State that the app does not submit applications, process payments, verify
   identity, or make official decisions.

Do not enter real NIC numbers, credentials, OTPs, account details, or personal
documents. This script is not a device-tested walkthrough.
