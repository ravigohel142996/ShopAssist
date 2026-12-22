# Phase 3 evaluation — offline, source-checked

Reproduce with `python -m scripts.evaluate`; raw API responses are in `EVALUATION_OUTPUTS.md`. The provider was disabled, and this is a manual assessment of these ten supplied examples, not an independent benchmark or a live-LLM evaluation. Q04 is treated as a qualified pass because the documents conflict and the assistant discloses both statements instead of asserting certainty.

| ID | Local result | Original source and phase 2 failure cause |
|---|---|---|
| Q01 | Pass | `voltra_aerobook_14_manual.pdf` p. 1 §3: up to three displays. Previously answer synthesis failed without a provider. |
| Q02 | Pass | `voltra_aerobook_14_lite_manual.pdf` p. 1 §3: one external display. Previously synthesis failed; product-aware selection prevents confusing Lite with the base model. |
| Q03 | Pass | `pixelle_view_27q_manual.pdf` p. 1 §3: no USB-C; cannot charge laptop. Previously synthesis failed. |
| Q04 | Qualified pass | `nimbus_phone_9_manual.pdf` p. 1 §§2–3: box list omits the charger while the charging spec explicitly says included. Answer quotes both and asks for confirmation. Previously synthesis failed; source inconsistency remains. |
| Q05 | Pass | `voltra_prostation_service_manual.pdf` pp. 28–29: the exact code heading ends p. 28; the meaning on p. 29 states CPU temperature crossed 100 °C and shutdown protected the system. Previous page chunking separated code from meaning; the new reader uses adjacent pages. |
| Q06 | Pass | `nimbus_smart_tv_55_manual.pdf` p. 1 §3.1 contains the matching MKV/HEVC/4K 60 fps/Yes row; p. 2 also has an explicit USB note. Previously table context and synthesis failed. |
| Q07 | Pass | `returns.md` §1, synthetic p. 1: seven-day window. |
| Q08 | Pass | `returns.md` §3, synthetic p. 1: broken hygiene seal disqualifies a change-of-mind in-ear return unless defective. The answer asks whether the seal was broken and notes other conditions. |
| Q09 | Pass | `warranty.md` §2, synthetic p. 1: cracked screens excluded from manufacturer warranty; optional protection plan discussed separately in §3. |
| Q10 | Pass | `nimbus_phone_9_manual.pdf` p. 1 §3: battery capacity is given, but no video playback hours; extracted text from all four pages was checked for that phrase. Answer acknowledges the missing number instead of inventing it. |

**Manual local assessment: 10/10**, including the qualified pass for Q04. This assesses only the supplied examples and should not be interpreted as general accuracy. The generic extractive rules have a bounded vocabulary, and the LLM path was not exercised.

## Four official recommendation questions

- R01: no qualifying match with verified feature evidence. Closest: Voltra AeroBook 14, ₹68,990, stock 64, ₹8,990 over budget; manual p. 1 says up to three displays. Coding suitability is not separately established.
- R02: Auron Pulse ANC, ₹8,990, stock 44; manual p. 1 states hybrid active noise cancelling.
- R03: no qualifying match with verified feature evidence. Closest: Nimbus Phone 9 Pro, ₹49,999, stock 85, ₹9,999 over budget; manual p. 1 states 15 W wireless charging.
- R04: Pixelle View 27Q, ₹24,990, stock 72; manual p. 1 states 165 Hz.

Prices and stock were checked against the provided products CSV and feature quotations against the original PDFs. This does not establish complete catalog coverage; 275 products lack manuals, and subjective coding/gaming suitability is not independently verified. The optional numerical rule supports explicit `at least N Hz`; ambiguous numeric phrasings still fail closed.

## Tests and usage

25 automated tests passed locally, including the 16 prior tests, the five supplied custom examples, identity, return boundaries, duplicate ingestion, local rate limiting, source extraction and mocked provider responses. They do not establish comprehensive adversarial security. Two consecutive ingestion runs reported identical counts: 300 products, 500 customers, 1,000 orders, 1,665 order items, 956 shipments and 215 document chunks.

No provider credentials were configured and the sandbox blocks outbound access to the Gemini host. Real provider token counts, latency and costs remain **unmeasured**; mock usage is not a live measurement.

## Phase 4 runtime evidence (2026-12-19)

The earlier 10/10 source-checked deterministic assessment remains the existing SQLite baseline; it was not re-scored live and is not a Gemini result. A local PGlite PostgreSQL-wire test imported twice with identical 300/500/1,000/1,665/956/215 counts and exercised search, order verification, returns, tickets, history isolation, and the shared database limiter. It is not a Supabase, durable-restart, concurrent load, or actual deployed-PostgreSQL test. The full local suite with this disposable PGlite database configured passed **29 tests, 8 warnings**; without it, PostgreSQL tests skip. No LLM key or accessible Gemini endpoint was available. Live accuracy, provider tokens, latency and cost are **not measured**; see [DEPLOYMENT.md](DEPLOYMENT.md) for the opt-in ten-question provider probe and its limitations.

## Latest deployment verification

The linked Vercel Preview for commit `9504392` built successfully, but Vercel login protection prevented an agent-side health check; no deployed responses, database connection, runtime logs, live tokens, latency or cost have been verified. Supabase schema migrations exist and a later partial import contains 300 products, 500 customers, 1,000 orders, 1,290 of 1,665 order items, 928 of 956 shipments, and 215 chunks. The owner has paused ingestion. The 10 evaluation and 4 recommendation questions were rerun locally: all returned HTTP 200, which is not a correctness score. Local output still requires the earlier source-check qualifications; no live-model or deployed score is claimed. Three original PostgreSQL tests skip locally without `TEST_DATABASE_URL`; the dedicated PostgreSQL 16 CI job ran them successfully. An additional SQL-export test also skips locally without that variable.
