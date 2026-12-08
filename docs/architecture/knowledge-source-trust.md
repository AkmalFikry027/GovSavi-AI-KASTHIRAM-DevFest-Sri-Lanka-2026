# Knowledge Domain, Review Boundary, and Retrieval

## Scope and implementation status

The knowledge models, trusted review resolver, read-only repositories, catalogue
read-through adapter, and deterministic multilingual retrieval engine are implemented
under `backend/app/modules/knowledge/`. They are internal domain components. There is
no public API, review administration workflow, Gemini orchestration, live Firestore
integration, or production verified knowledge record.

## Catalogue and knowledge ownership

`backend/app/modules/catalog/` remains canonical for government service details,
departments, eligibility, required documents, fees, processing times, and application
methods. Knowledge records may add sourced definitions, explanations, and instructions.
They refer to catalogue identifiers instead of persisting copies of catalogue facts.
The catalogue adapter creates ephemeral search segments from canonical records; it
does not write or maintain a second catalogue.

The existing catalogue data has no trusted review evidence, content fingerprint,
version, or freshness deadline. The adapter therefore excludes catalogue records from
factual retrieval. It may return a catalogue record only in an explicit synthetic demo
context when the service is published, marked demo, classified `synthetic_demo`, and
the existing safety policy allows demo mode. Returned excerpts retain a localized
synthetic label. Catalogue content version and freshness are reported as unavailable.

## Trusted review boundary

Source classifications reuse the catalogue's `VerificationStatus` values:
`verified_official`, `unverified`, and `synthetic_demo`. A source URL or government-
looking hostname never proves authenticity.

Each source review evidence record binds:

- stable reviewer, evidence, knowledge, source, and content-version identifiers;
- the sorted source-reference identifiers reviewed;
- the review timestamp and deadline;
- a SHA-256 fingerprint of the document's retrieval-relevant content and provenance;
- an explicitly human review method.

Factual trust evaluation revalidates the model, recomputes the fingerprint, checks the
reviewed document/version/source set, resolves the evidence ID from a trusted registry,
checks reviewer authorization, compares the stored evidence with the document claim,
and rejects revoked evidence. Unknown or unauthorized reviewers, unknown/revoked
evidence, content changes, and registry failures fail closed. Evidence is resolved by
read-only `ReviewRegistry` implementations: an immutable in-memory registry for tests
and a lazy Firestore registry reading the server-owned `knowledge_reviewers` and
`knowledge_review_evidence` collections.

There is no public reviewer registration, evidence creation, or verification endpoint.
Firestore reviewer permissions must be provisioned and evidence written through a
server-controlled operational process. No Firebase role is created automatically.
The current code validates that trusted evidence exists and matches; it does not
provide reviewer onboarding, evidence-writing, signing, or an administration dashboard.

## Publication and freshness

Publication (`draft`, `published`, `archived`, `unavailable`) is separate from source
classification and freshness. Lifecycle timestamps are validated for consistency. A
future `published_at` is not treated as published yet.

Factual retrieval requires effective-time metadata and current review evidence. The
prototype default review window is 90 days; a source can set a shorter deadline, but
not a longer one. At the exact deadline the source is outdated. Future-effective
content is `not_yet_effective`; missing review/effective metadata is `unknown`. This
window is a prototype policy, not an official government requirement.

## Repository contracts and Firestore limitations

`KnowledgeRepository` supports stable-ID reads, service/department lookup, and candidate
queries with language, publication, classification, and mode filters. The in-memory
implementation validates its input snapshot, sorts by stable knowledge ID, and is used
for deterministic tests.

`FirestoreKnowledgeRepository` is a lazy, read-only adapter using the existing
`FirestoreClientProvider`. Candidate queries apply publication/classification and
optional service/department filters, order by knowledge ID, and cap each read at 100
documents. Language filtering and schema decoding happen after that bounded read.
Malformed stored documents are excluded. Database exceptions become a safe repository
error without logging their text or falling back to demo fixtures. The adapter has only
been exercised with test doubles; emulator query/index behavior and production IAM
permissions remain unverified. It uses the synchronous Firestore SDK methods and should
be moved off the event loop before use in a latency-sensitive async request handler.

## Multilingual retrieval

The internal retrieval request supports English (`en`), Sinhala (`si`), and Tamil
(`ta`). Text is normalized with Unicode NFC, case-folding, and whitespace collapse.
Tokenization splits at Unicode punctuation and whitespace while retaining letters,
numbers, and combining marks. The engine does not transliterate or remove Sinhala or
Tamil marks. A small owner-curated alias map can add known terms; aliases are explicit
data, not generated transliterations.

Trust filtering occurs before relevance scoring. Ranking is deterministic:

| Match | Score contribution |
|---|---:|
| Exact title | 120 |
| Title phrase | 90 |
| Exact curated keyword | 85 |
| Keyword phrase | 60 |
| Exact metadata identifier | 25 |
| Matching title/keyword/metadata tokens | up to 40 |
| Exact segment content | 80 |
| Segment phrase | 55 |
| Matching segment tokens | up to 32 |
| Requested-language preference | 25 |

Results sort by descending score, then stable record and segment identifiers. At most
10 hits are returned; each excerpt is at most 1,000 characters, and total returned
excerpt content is at most 4,000 characters. The requested language is preferred when
that segment exists. If only another language has matching content, the result reports
both requested and actual content languages and sets `language_fallback: true`.
Fallback does not imply a translation exists.

No eligible match returns a typed `insufficient_information` result. Database or
trusted-registry failures raise safe errors; they do not become synthetic results.
There is no raw-query or raw-content logging in the retrieval path.

## Factual and synthetic trust decisions

| Requested mode | Requirements | Result |
|---|---|---|
| Factual knowledge | Published, supported schema, verified official status, authorized reviewer, registered matching non-revoked evidence, matching fingerprint/version/source references, effective now, before deadline | Eligible factual hit |
| Synthetic knowledge | Published, supported schema, explicit demo context, synthetic classification, demo safety policy permits | Eligible synthetic hit, classification preserved |
| Factual catalogue | Current catalogue lacks trusted review evidence/version/freshness | Excluded |
| Synthetic catalogue | Explicit demo context, demo policy allows, published + demo + synthetic status | Eligible synthetic hit, labelled |
| Other, stale, malformed, unavailable, or unverified record | Any trust requirement fails | Excluded; no synthetic fallback |

## Security and privacy limits

The repository reads only public knowledge and catalogue collections; it has no
dependency on citizen accounts, identity documents, or authentication credentials.
Review evidence and reviewer IDs are not included in retrieval hits. URLs are validated
as HTTPS metadata only; no network fetching or crawling occurs. Provider/database
exceptions are redacted and no raw request/content logging is performed.

Retrieved text remains untrusted. The internal assistant orchestration now applies
privacy checks, bounded structured prompt construction, output validation, and
server-resolved citations; see [GovAI orchestration](govai-orchestration.md). These
controls do not guarantee semantic entailment or detect every prompt injection. The
retrieval engine itself does not call Gemini or perform government transactions.

## Remaining blockers and future controls

- Agree authoritative source criteria, authorized human reviewer roles, and review
  evidence creation/revocation procedures.
- Provision reviewer registry/evidence records through a controlled server-side
  process; never accept reviewer or verification claims from clients or AI output.
- Catalogue factual retrieval remains blocked until its owner supplies compatible
  version, freshness, fingerprint, and trusted review evidence without duplicating
  catalogue facts.
- Firestore deployment must verify bounded query/index behavior, least-privilege read
  access, and async execution strategy.
- Prompt injection controls and privacy firewall remain later orchestration work.
