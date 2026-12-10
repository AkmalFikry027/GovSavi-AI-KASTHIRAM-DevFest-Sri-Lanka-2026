# Model feasibility

Official model documentation currently lists `gemini-4-hydrogen` and `gemini-4-neon` for multimodal input, and the speech generation guide lists `gemini-3.8-flash-tts` and `gemini-3.8-flash-lite-tts`. The TTS guide requires Google Gen AI Python SDK 2.25.0 or newer. Sources: [models](https://ai.google.dev/gemini-api/docs/models), [audio](https://ai.google.dev/gemini-api/docs/audio), [speech generation](https://ai.google.dev/gemini-api/docs/speech-generation), [SDK](https://googleapis.github.io/python-genai/).

The user has configured a local Gemini key. Account model availability, quotas, pricing, region, and Sinhala/Tamil/English speech quality have **not** been fully tested. No multilingual accuracy, latency or cost result is claimed. TTS and live voice remain unverified. The adapter uses the SDK's documented `aio.models.generate_content`, structured JSON schema and `Part.from_bytes` operations.

Update from user-run smoke checks: English and Sinhala passport classification returned `start_application / PASSPORT`. A Tamil request first encountered HTTP 503 high demand, then returned a generic provider failure on a later run. Investigation found that the provider compared the SDK's string `status` to numeric HTTP codes; it now compares numeric `code`. Tamil success is **not yet verified** after this correction. No audio or TTS feasibility result is available.

Further user-run check: English and Sinhala passed again; Tamil returned HTTP 429. This indicates a project/model rate limit or quota condition, not a Tamil-language classification result. The smoke script now supports `--locale ta` to run only the pending case after checking the active limit in AI Studio.

Final user-run text smoke check: `ta start_application PASSPORT` passed. English, Sinhala, and Tamil each passed a single passport intent example. This is a connectivity smoke result, not a measured accuracy evaluation or proof of mixed-language support.

Next feasibility checks are opt-in scripts: `python -m scripts.test_tts --locale si --output speech-si.wav` validates a generated WAV and saves a synthetic prompt for listening; `python -m scripts.test_audio sample.wav` checks format and transcribes a consented or synthetic recording. Run the TTS script separately for `ta` and `en`. These scripts make billable API requests. No voice result has been recorded yet.
