# Requirement matrix — 2026-12-19

| Requirement | Evidence | Status / qualification |
|---|---|---|
| Inspect actual supplied data, relationships, PDFs | DATA_AUDIT.md; ingest scripts | Done locally; one damaged PDF handled conservatively |
| Idempotent schema/ingestion | tests/test_core.py; app/ingest_postgres.py; DEPLOYMENT.md | Repeated local SQLite and PGlite counts stable; CSV existing records are not refreshed; real Supabase unverified |
| Evidence-backed product answers | EVALUATION.md, EVALUATION_OUTPUTS.md | 10/10 manual local assessment; bounded extraction and damaged-PDF abstention, not a general QA proof |
| Deterministic protected order & return | app/main.py; tests/test_core.py, tests/test_postgres_integration.py | Order/email verified per request; weak identity; fixed date and preliminary return conditions |
| In-stock/budget recommendations & citations | app/recommendations.py; docs/EVALUATION.md | Bounded vocabulary and evidence requirements; alternatives explicitly disclose shortfalls |
| Persistent tickets & admin | app/main.py; integration tests | Local PGlite exercised; shared admin token, no real identity provider or deployment |
| LLM with usage/cost & ten live questions | app/llm.py; scripts/evaluate_live.py | Mock tested only; Gemini connection, live answers, tokens, latency and costs not measured |
| Database deployment | docs/DEPLOYMENT.md | Vercel Preview builds; Supabase has a partial sample import; Preview health and backend connectivity remain unverified due to protection; real persistence/restart not tested |
| Session isolation / rate limiting | tests/test_sessions.py, test_postgres_integration.py | Cookie/session isolation and shared DB counter tested locally; customer identity and trusted proxy/gateway remain missing |
| UI, history, cards and quick actions | app/index.html | Implemented; no browser/mobile accessibility audit. Navigation translated; arbitrary Hindi/Hinglish answers not supported |
| Refunds | No implementation | Deferred; no test-mode credentials or verified transaction; never enabled live |
| Tests and delivery | README.md; docs/DEPLOYMENT.md; draft PR #1 | Local tests pass; not merged or submitted; cloud and live evaluation incomplete |
