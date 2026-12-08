# GovAI Privacy Firewall, Grounding, and Orchestration

## Status and scope

The internal K06/K07 prototype components live under `backend/app/modules/privacy/`
and `backend/app/modules/assistant/`. They define the orchestration boundary but do
not add a public API, persist conversations, or make government transactions. Gemini
is disabled by default (`AI_PROVIDER_ENABLED=false`) and tests use deterministic fake
providers only. Production provider approval and live Gemini operation are not complete.

The service receives a server-built authorization context and an optional server-owned
demonstration authorization context. Neither is accepted from the assistant request
body. The existing authorization policy controls AI assistance; the existing safety
policy separately controls synthetic knowledge retrieval.

## Configuration

| Setting | Default | Prototype hard maximum |
|---|---:|---:|
| `AI_PROVIDER_ENABLED` | `false` | Boolean gate |
| `AI_MAX_QUESTION_LENGTH` | 2,000 characters | 2,000 |
| `AI_MAX_RETRIEVED_SEGMENTS` | 5 | 5 |
| `AI_MAX_CONTEXT_CHARACTERS` | 12,000 | 12,000 |
| `AI_MAX_ANSWER_LENGTH` | 4,000 characters | 4,000 |
| `AI_PROVIDER_TIMEOUT_SECONDS` | 30 seconds | 30 |
| `AI_TRANSIENT_RETRY_COUNT` | 1 | 1 |

Gemini model and authentication use the existing `GEMINI_MODEL`, `GEMINI_AUTH_MODE`,
Google Cloud project/location, and secret API-key settings. No model version is
hardcoded. The existing Gemini provider remains lazy and rejects client construction
in the testing environment. Live provider operation requires explicit configuration
and separate owner approval.

## Privacy firewall

`privacy.ai_input.inspect_ai_question` performs NFC normalization, whitespace
normalization, control-character checks, and a configured length check before any
retrieval or provider call. It rejects likely Sri Lankan old/new NIC patterns,
common passport-number shapes, email addresses, Sri Lankan mobile numbers, credential
patterns, and identifiable account/document disclosures. A denial contains a stable
reason code and fixed safe rephrasing message; the detected text is not included in
the result representation, exception, prompt, or logs.

This pattern firewall has false positives and false negatives. A valid service
identifier or ordinary numeric question is not rejected solely because it contains
digits. Pattern checks cannot reliably identify every passport format, account
identifier, or arbitrary personal information in free text. No citizen profile,
identity record, document, account ID, or authentication credential is loaded into
retrieval context. The firewall is defense in depth, not a guarantee that arbitrary
PII will be detected.

## Retrieval and deterministic prompt

The service validates authorization and request context, runs the privacy firewall,
then invokes the existing K05 trust-filtered retrieval engine. Its synchronous
Firestore repository and review-registry operations run in worker threads, and
Gemini's asynchronous client call is isolated from synchronous lazy client setup.
Only retrieved
published segments that satisfy the selected factual or explicitly authorized
synthetic mode are considered. Retrieval failure produces a localized
`retrieval_unavailable` result and never falls back to fixtures or synthetic data.
No eligible hits produce a localized deterministic insufficient-information result
without calling Gemini.

The prompt contains fixed server instructions, the normalized question, requested
language, bounded retrieval excerpts, and short per-request aliases (`c1`, `s1`, etc.).
Question and excerpt data are JSON-encoded with prompt-boundary characters escaped.
Retrieved content and the citizen question remain untrusted data. The Gemini request
has no tools or function declarations. Prompt instructions are only one layer; service
code denies operations, bounds context and output, validates the response, and resolves
citations independently.

## Citation validation

The provider can return only the short citation and segment aliases, content version,
language, answer, and bounded limitations in a strict schema. Extra fields such as
model-generated URLs or tool calls are rejected. The backend maps aliases only to
segments supplied in that exact prompt, then loads the current knowledge record and
independently resolves its source title and URL. It verifies record, segment, source,
version, classification, freshness, reviewer authorization, evidence fingerprint,
revocation, and language before returning citation metadata.

Citations establish which approved segments were supplied; they do not prove that every
generated sentence is semantically supported. General hallucination detection cannot
be guaranteed by citation matching. Failed citation checks return a deterministic safe
fallback, never the unvalidated answer. Model-supplied URLs are rejected in the schema
or answer text; the backend-resolved source URL is metadata only and is never fetched.

## Critical government facts

The current catalogue lacks compatible trusted review evidence, versioning, and
freshness metadata for factual use. Until the catalogue owner supplies eligible
structured records, fee, required-document, processing-time, eligibility, and official
application-step questions receive a deterministic localized “verified information
unavailable” message before Gemini is invoked. Generated answers that match the
current critical-claim safeguards are also rejected. The implementation does not
infer missing fields or use supplementary prose as a substitute for structured facts.

These conservative phrase checks are not complete semantic classification. They are
not the sole grounding boundary: no verified structured catalogue facts are currently
eligible, and those critical question categories are handled deterministically. Before
factual service is enabled, catalogue provenance, content version, freshness, source
review, deterministic rendering, and native-language validation must be completed.

## Multilingual and synthetic behavior

Requests select English, Sinhala, or Tamil. Safe deterministic and privacy rejection
messages exist in all three languages. The provider must return the requested
language; a mismatch is rejected. Citation metadata preserves both requested and
actual segment languages and marks language fallback, so fallback content is not
represented as an official translation. Any
generated translation is explanatory output, not an authoritative government
translation. Native-speaker review remains necessary.

Synthetic content is retrieved only when a server-built execution context explicitly
authorizes demonstration mode and the existing demo safety policy permits it. It is
never included in factual retrieval. The backend generates a language-appropriate
demonstration label after response validation; there is no factual-to-synthetic
fallback. Catalogue synthetic records lack versioned knowledge segments and are not
sent to the provider through this citable path.

## Provider failures, logging, and persistence

The generation adapter reuses the existing lazy Gemini provider and calls its async
client interface after isolating synchronous client construction from the event loop.
The service enforces a 30-second maximum timeout. Only an explicitly classified
transient provider error can be retried, once at most. Timeout, provider failure,
malformed/oversized response, unexpected fields, missing or invalid citations, or
unsupported critical claims return a localized safe result. Raw provider exceptions
and output are never included in errors or logs.

The structured AI completion log accepts only server-generated request correlation,
outcome classification, duration, retrieved segment count, and provider invocation
count. Questions, prompts, retrieved text, answers, identifiers, and provider
credentials are not logged. Conversation persistence and transcript collections are
not implemented.

## Release requirements and owner decisions

- Approve Gemini data handling, model, region, retention terms, and a controlled live
  provider enablement process.
- Add rate limiting, per-user/guest abuse controls, provider cost quotas, and operational
  monitoring before live use.
- Agree authoritative reviewers and source provenance/evidence creation and revocation
  procedures.
- Add trusted versioned catalogue provenance and deterministic rendering for critical
  facts before answering those questions as factual.
- Validate Sinhala and Tamil privacy messages, generated explanations, and fallback
  wording with native speakers.
- Validate production Firestore IAM and bounded query/index behavior independently.
- Add semantic claim-grounding evaluation; citations alone cannot prove entailment.
- Later API wiring must pass server-built authorization and demo contexts and must not
  expose the internal demonstration authorization flag to clients.
