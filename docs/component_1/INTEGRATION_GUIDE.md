# Backend integration boundaries

The assistant exposes `POST /api/v1/assistant/message`, `POST /api/v1/voice/recording`, and `GET /api/v1/services/{service_id}`. Voice recording returns a transcript with `confirmation_required`; the caller must submit corrected text through the message endpoint. Assistant routing returns only `assistant` or `service_detail` screens. It never creates a draft or returns an invented application ID.

The `FormIntegration` protocol in `backend/app/modules/assistant/agents/form.py` describes the teammate-owned adapter needed to retrieve an **owned** current field and save a confirmed answer with an expected version. `propose_current_answer` returns an unconfirmed candidate only. Do not expose it directly to a client until authentication, ownership and server-side field validation are connected. The knowledge service must supply reviewed sources before any requirements, checklist or journey text is returned.

The Gemini TTS method generates a WAV from approved backend text, but no public synthesis endpoint is exposed before authentication and rate limiting exist. All model output is treated as untrusted. The tool registry currently permits only catalog reads and approved official links; mutation tools are intentionally absent.
