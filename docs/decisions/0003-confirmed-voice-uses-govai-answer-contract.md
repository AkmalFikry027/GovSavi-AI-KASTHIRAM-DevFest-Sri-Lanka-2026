# ADR 0003: Confirmed voice uses the GovAI answer contract

Status: implemented for local development; deployment checks pending.

The voice endpoint returns a transcript only. The citizen reviews or edits it, then sends the approved text as `question` to the existing `POST /api/v1/assistant/answers` contract. GovAI repeats the privacy check and applies its authorization, reviewed-knowledge retrieval, safety rules, and citation validation. No separate voice intent or catalogue API is introduced.

Audio is sent to Google only after an authenticated citizen explicitly consents on the recording screen. The app deletes its temporary recording after transcription and does not persist raw audio or the draft transcript. The backend closes the upload and does not store the audio. A request body guard rejects oversized multipart bodies before Starlette spools them.

Voice input remains disabled by default. Development may use the local limiter; staging and production may enable voice only with the Firestore transaction backed limiter and their existing authentication and provider configuration. The `voice_rate_limits` collection stores a hashed user-and-minute key, a count, and an `expires_at` timestamp. Operators must configure Firestore TTL on `expires_at` before enabling voice outside development.

The public answer route charges each request before retrieval. Development uses an in-process quota; staging and production require `AI_RATE_LIMIT_BACKEND=firestore`. Per-caller and global minute limits plus a daily budget bound request volume. These are request budgets, not exact token accounting. Operators must set Firestore TTL on `assistant_usage_quota.expires_at` and choose limits consistent with provider billing. Application middleware caps voice multipart bodies before spooling and assistant JSON bodies before parsing; gateway limits still need deployment configuration.

TTS is disabled and has no public route. Before enabling it, define authentication, explicit playback consent, Sinhala/Tamil/English voice validation, a 500-character text cap, a WAV output limit, replay behavior, and rate limits. The current mobile screen displays text answers and citations only.

The Flutter flow is Android-first because this checkout has an Android project and no iOS Runner configuration. Android microphone permission is declared. Device tests and accessibility listening checks remain necessary.
