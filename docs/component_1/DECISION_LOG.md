# Decisions

- Follow the existing `apps/mobile` and `backend/app/modules` scaffold.
- Keep model IDs configurable and use documented candidate IDs as defaults.
- Show a service detail screen only. No authenticated application service exists, so creating a draft or entering a form would fabricate state.
- Do not repeat model-generated government requirements. Use only allowlisted catalog metadata and official root URLs.
- Reject application-context messages until ownership checks are available.
