# Phase 5 pre-flight — fresh evidence

Audit baseline: branch `arena/93285fd5-shopassist`, commit `7b0d129`, clean tree, open draft PR #1; GitHub CI SQLite and PostgreSQL 16 jobs passed. Official assignment PDF re-read in full. Supplied files inspected with `scripts.audit`: 300 products, 500 customers, 1,000 orders, 1,665 lines, 956 shipments, 25 PDFs including 108-page manual and a damaged PDF; warnings from damaged document are reproducible. Full source, tests, schema, migrations, frontend and documentation reviewed. Dependency installation succeeded.

Fresh local baseline: 27 passed, 2 skipped PostgreSQL integration tests, 8 warnings; database URL and provider variables absent. SQLite ingestion twice on a new temporary database yielded 300/500/1000/1665/956/215 and did not crash on damaged PDF. Fourteen supplied prompts returned HTTP 200, but HTTP status is not a semantic grade; local outputs match existing checked report apart from whitespace. Custom probes: wrong email refused; injection refused; unrelated question abstained; abusive message created ticket; ambiguous product prompted clarification. API checks for UI, admin, health, document, authorization pass. Full mouse/keyboard interaction and desktop/mobile visual review **not performed** because no browser binary is installed; do not claim them verified. No actual screen recording exists.

Infrastructure: dedicated Supabase reports healthy but fresh query shows 0 products, customers, orders and chunks. Schema alone does not demonstrate persistence/import or runtime connection. Vercel project has no deployment or linked repository. Environment variables in the sandbox are unset; Vercel secret values were not read. Gemini TLS connection failed from sandbox; no key or live call. GitHub CI PostgreSQL 16 tests passed, but Supabase application connectivity and ingestion have not been tested.

## Requirement gap matrix at baseline

| Area | Classification | Evidence / gap |
|---|---|---|
| Dataset/schema/indexes, repeat local ingestion | COMPLETE locally | Fresh temporary SQLite import twice; cloud data absent |
| Document citations / 10 supplied answers | PARTIAL | Existing source-checked report; bounded heuristics and PDF damage; no general semantic guarantee |
| Per-request order/email and return rules | PARTIAL | Valid/invalid identity and boundary tests pass; weak customer identity, condition/exception handling preliminary |
| Multi-turn context | BROKEN | History saved but previous product is not used for follow-up interpretation |
| Structured tool calling | PARTIAL | Deterministic Python routing plus single evidence-selector tool; no general LLM function orchestration |
| Tickets when unable to help | BROKEN | Explicit human/abusive triggers create tickets, unanswered requests only suggest asking for one |
| Recommendations | PARTIAL | Four official requests replay; bounded feature vocabulary, use cases such as coding/gaming are not proved |
| LLM usage, cache, token/cost reporting | BLOCKED / PARTIAL | Mock only, no provider credentials or reachable provider; failure logging and repeated-question cache missing |
| Admin and session isolation | PARTIAL | Endpoint tests pass; shared admin secret, cookie capability not customer identity, proxy rate limit is not per-user |
| Frontend and languages | PARTIAL | HTML/CSS/JS served; no browser interaction/visual audit; translated navigation only, not free-form Hindi support |
| Cloud deployment | BLOCKED | No data in Supabase, no deployment, no secret availability in sandbox; no live URL |
| Refunds | MISSING | Optional; no test credentials or verified transactions |
| Documentation | PARTIAL | Some stale statements conflict; no actual recording; previous 10/10 deterministic report is not live-model evidence |

Security limitations: no strong independent customer/admin identity; direct-peer rate limiting may aggregate clients behind serverless proxy; backend owner bypasses RLS. These prohibit representing the prototype as production-ready.

## Changes and fresh recheck

- Narrow public product pronoun follow-ups now use only the last six user turns within the authorized conversation; no private order state is reused. This does not implement general conversational reasoning.
- Unanswered generic requests now create a normal-priority support ticket instead of only suggesting one; explicit escalation and abusive priority remain. This is not a substitute for a comprehensive escalation policy and may create spam.
- Private chat, history and ticket HTTP responses now carry `Cache-Control: no-store, private`; order IDs and emails are redacted before the optional evidence selector. Other user-supplied sensitive information is not automatically detected.
- 31 passed, 3 PostgreSQL integration tests skipped, 8 warnings after changes (baseline 27 passed, 2 skipped); CI PostgreSQL 16 previously passed before these changes and must run again. Fourteen official/recommendation prompt outputs match the earlier manually reviewed outputs except trailing whitespace. The earlier local 10/10 remains a source-checked deterministic assessment, not a live LLM grade.
- Submission remains **not ready**: Supabase data import, deployment, live-provider connectivity and metrics, broad multilingual support, actual recording, browser/mobile interaction review and stronger identity/rate limits remain incomplete. No production or externally accessible demo URL is claimed. Refunds are not implemented.
- Additional PostgreSQL-wire recheck: a full run had **33 passed, 1 failed** when the PGlite socket unexpectedly closed a connection in the shared-limiter test. The two original PostgreSQL tests passed in a separate run, and the new follow-up/escalation PostgreSQL test passed separately. PGlite multiplexing is not a real PostgreSQL server; do not treat these results as a clean full PostgreSQL run. The new GitHub PostgreSQL 16 CI run is required.
