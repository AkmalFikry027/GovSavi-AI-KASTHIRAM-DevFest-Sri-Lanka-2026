# ADR 0003: Privacy-first grounded GovAI orchestration

- **Status:** Accepted for prototype implementation
- **Date:** 2026-12-08

## Context

GovSavi needs an assistant boundary that minimizes question data, uses only trusted
retrieval context, validates provider output, and prevents synthetic information from
appearing factual. The existing Gemini provider is lazy, and the knowledge module has
separate factual and synthetic trust decisions. Catalogue facts are not yet eligible
for factual retrieval.

## Decision

Implement the assistant as an internal service with a pre-retrieval privacy firewall,
server-built authorization/demo context, bounded deterministic prompt builder, narrow
async generation interface, strict provider response schema, server-resolved citation
aliases, and post-generation trust revalidation. Keep live AI disabled by default and
conversation persistence absent. Return localized deterministic fallbacks for missing
information and critical service facts until trusted structured catalogue provenance
is available. Emit only allowlisted operational AI metadata.

## Consequences

- Tests use fake providers and do not require credentials, network, or cloud services.
- Provider output cannot select arbitrary sources, URLs, tools, or database records.
- Citation matching identifies supplied sources but cannot prove semantic entailment.
- Pattern-based PII detection is incomplete and requires broader privacy controls.
- Live use still requires provider handling approval, rate/cost controls, trusted
  catalogue facts, operational review procedures, and native-language validation.
