# Blockers

- `GovSavi_Professional_Playbook_v3.docx` was not in the repository.
- No Gemini credentials or account access for live model and speech tests.
- Package index DNS resolution failed; dependencies and pytest could not be installed.
- Flutter SDK and project are absent.
- Shared authentication, application, form, knowledge and deployment interfaces are absent.
- The TTS SDK operation and audio output require a credentialed integration test before being advertised as working.
- Recorded Sinhala, Tamil, and English samples are needed for transcription quality checks; use consented or synthetic audio only.
- The current `voice-agent-com` branch still has no teammate-owned authentication, owned application, form engine, reviewed knowledge, or submission implementation. Component 1 cannot safely create drafts, save answers, or submit until those interfaces exist here.
- Production request limiting requires a shared gateway or central store; the current process-local guard is for development/demo use only.
- Only WAV duration is checked server-side; duration parsing for other accepted formats needs a vetted media parser or upload metadata verified independently.
