# ShopAssist / VoltKart — prototype, not production-ready

A small FastAPI and SQLite prototype for the fictional VoltKart support assignment. This is **not a complete submission**: document answers are not reliably verified, recommendations support only a limited feature vocabulary, and multiple security and deployment requirements remain open. See [raw evaluation outputs](docs/EVALUATION_OUTPUTS.md), [data audit](docs/DATA_AUDIT.md), [walkthrough script](docs/WALKTHROUGH.md), and [interview notes](docs/INTERVIEW.md).

## Architecture

```mermaid
flowchart LR
  CSV[Sample CSVs] --> I[Idempotent ingestion]
  PDF[Manual PDFs and Markdown policies] --> I
  I --> DB[(SQLite + FTS5)]
  UI[Customer and admin pages] --> API[FastAPI]
  API --> DB
  API --> DOC[Original documents]
```

SQLite is used for local reproducibility, not persistent cloud deployment. The UI uses plain HTML/CSS/JS rather than React to minimize dependencies. An optional OpenAI-compatible model may select a verbatim evidence quote through a validated tool call; without a configured provider, supported specification and policy questions use bounded extractive rules and other product questions fail closed. The integration is mocked in tests but has not been tested against a live provider. Supabase is connected but its only existing project is unrelated. A preliminary PostgreSQL schema is provided but has not been applied or tested; the runtime and ingestion still use SQLite. No project or deployment was created. A startup guard rejects Vercel until persistent storage is implemented.

## Local setup

Python 3.11+ and SQLite with FTS5 are required. The fictional dataset is included under `data/voltkart_sample_data`.

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python -m app.ingest
export ADMIN_TOKEN='replace-with-a-long-random-secret'
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/`; API documentation is at `/docs`, and the admin page at `/admin`. Never use this demo server for real customer data. Run `python -m pytest -q`, `python -m scripts.evaluate` and `python scripts/audit.py`. The evaluation script uses a temporary copy of the database.

Environment variables: `ADMIN_TOKEN` is required for the admin API and has no default; `DATABASE_PATH` optionally overrides the SQLite database path (ingestion currently always writes `shopassist.db` when run as a module). The reference date is fixed in code to 2026-12-20, not configurable.

## Database and ingestion

`schema.sql` contains constraints and tables for products, customers, orders, order_items, shipments, doc_chunks, conversations, messages, tickets and llm_usage. Ingestion inserts CSV records with `INSERT OR IGNORE` and rebuilds the public document index. It is intended for a static dataset: existing CSV records are **not updated** when source values change.

Indexes: `idx_orders_customer` helps customer/order joins; `idx_order_items_product` supports product lookups; `idx_products_category_stock` supports future catalog filtering; `idx_chunks_document` helps document/page access; `idx_messages_conversation` supports ticket transcript inspection; `idx_tickets_status` supports filtering. Primary-key and unique indexes enforce identity and shipment uniqueness. FTS5 indexes public text.

On two successive imports, actual counts were unchanged: products 300, customers 500, orders 1,000, order items 1,665, shipments 956, doc chunks 215. The damaged Kestrel Band 5 produces MuPDF stream errors; extraction may be partial. The 108-page ProStation manual is processed page by page. Markdown sections use page **1** as a consistent synthetic page; PDF pages use physical 1-based page numbers. Extracted text is indexed by physical page, not structured PDF tables; table relationships and citation relevance are not guaranteed. A retrieved page is cited directly and linked to the original file, but citations are not yet semantically validated.

## API and business rules

`POST /chat` accepts `{message, conversation_id?, order_id?, email?}`. Each private order operation re-checks the order ID and email against both the order and customer rows. Return eligibility checks delivery state, missing/future dates, a seven-day window using the fixed date, and each line's returnable flag. It is preliminary: physical condition, hygiene seals and defective-item exceptions require support review. Model tools cannot invoke or override private order operations. Order, shipping and return access do not use a model-generated authorization flag.

`GET /health` checks database connectivity. `/documents/{name}` serves supplied documents. `/admin/tickets` (GET with optional status), `/admin/tickets/{id}` (GET and PATCH) require `Authorization: Bearer <ADMIN_TOKEN>`. The admin page keeps the entered token in page memory. Ticket data and messages persist locally in SQLite. `llm_usage` stores provider-reported token counts, latency and an estimated cost when both prices are configured. No refunds are implemented.

## Evaluation and costs

The 10 official questions and four recommendation requests were executed with the provider disabled; raw output is in `docs/EVALUATION_OUTPUTS.md` and manual source checks in `docs/EVALUATION.md`. Manual local official-question assessment: 10/10 (Q04 qualified due to conflicting source statements); recommendation results include two qualifying products and two over-budget alternatives. The five specified custom examples are automated. Automated suite: 25 passed, 8 warnings locally. There are no live model calls; real provider usage and cost per chat are **not measured**. There is no answer cache.

## Security and limitations

This is a prototype for fictional data only. Email+order ID is the brief's minimum check, not strong customer authentication. A per-process, direct-peer request limit protects chat and ticket endpoints locally; it is not distributed and does not substitute for a trusted gateway, session authentication, expiry, CSRF protection, real admin identity management or production brute-force protection. New conversations receive a server-generated 256-bit bearer identifier; existing conversation IDs must already exist. Possession of this identifier grants access to that conversation, so it must be treated as a secret. There is no independent authenticated session or expiration; do not expose real data. Email addresses in messages are redacted, but other sensitive content may remain. FTS output can be irrelevant or incomplete; exact quote validation confirms provenance, not semantic correctness. It must not be treated as a verified answer. No prompt-injection defense beyond a narrow keyword refusal is claimed. Markdown served directly may download rather than open at a page. Recommendation extraction is a conservative local parser with a small feature vocabulary and fail-closed unknown terms; it does not capture arbitrary natural language needs. Hindi support, general tool calling, LLM conversation memory, public answer cache, real refunds, and a comprehensive security suite remain unimplemented.

For deployment, first implement a proper authenticated session and admin identity, rate limits, secure logging, safe document handling and complete evaluation; migrate to a dedicated persistent PostgreSQL service and adapt schema, ingestion and full-text search. Run the API on a persistent service behind HTTPS, configure secrets in its secret manager, and serve the UI on the same origin or configure explicit trusted origins. Vercel's ephemeral filesystem cannot persist this SQLite database. No deployment URL is claimed.

## Phase 2 provider configuration

Optionally configure `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL`, `LLM_INPUT_USD_PER_MILLION`, and `LLM_OUTPUT_USD_PER_MILLION` as secure environment variables. Do not enter credentials in chat or commit them. The model receives a redacted question and at most three public document pages (4,000 characters per page); its only allowed tool is a Pydantic-validated selection of an exact quote from one page. The server validates the quote against that page before returning it and derives the citation itself. These checks prevent invented references, but **do not prove the quote answers the question**. Missing key, network failure, or invalid tool output fails closed. Provider-reported usage is stored only after successful HTTP responses, and cost is an estimate only if both prices are configured. A live provider has not been tested; this sandbox's outbound host restriction also blocks the default provider endpoint.

## Phase 2 continuation checklist

1. Provide a provider key through a secure environment and run live provider tests in an environment with outbound access; review all ten answers and citations.
2. Add provider-backed structured requirement extraction with a secure unknown-feature fallback; expand the evidence model beyond quick-reference fields. Verify manual table row context and handle ambiguous product families comprehensively.
3. Implement independently authenticated, expiring sessions, throttling, robust prompt-injection controls, safe context memory, caching, and production-grade admin auth.
4. Migrate SQLite and FTS to dedicated PostgreSQL with durable storage, migrations, backups and access policies; implement and verify deployment.
5. Complete responsive cards, multilingual flows, expanded security tests, comprehensive policy handling and optional test-mode refunds.

## Gemini-compatible provider setup (not live-tested)

Configure `LLM_API_KEY`, `LLM_BASE_URL`, and `LLM_MODEL` **in the environment of the backend process**, through your local OS secret store or the backend host's secret manager. Never put the key in frontend code, a committed `.env`, GitHub, or chat. For Gemini's OpenAI-compatible API, set `LLM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/` and choose an available Gemini Flash model (for example `gemini-2.5-flash`) in `LLM_MODEL`; set `LLM_API_KEY` privately in that same backend environment. For an eventual Vercel-compatible backend, set these under that dedicated project's **Settings → Environment Variables**, scoped to the intended environment; do not create a frontend-exposed `NEXT_PUBLIC_` variable. This application is **not currently deployable to Vercel**. The key and actual API calls have not been tested. The sandbox allows outbound connections only to specific hosts and does not allow the Gemini host.

`migrations/postgres/001_initial.sql` is a preliminary isolated-schema DDL with row-level security enabled and a GIN text index. It is **not applied, integration-tested or used by the application**. PostgreSQL ingestion, connection pooling, search queries, role grants, migrations and authenticated session storage must be completed and tested before deployment. The `RATE_LIMIT_PER_MINUTE` local limit defaults to 120 per direct peer in each process and must be replaced with an atomic shared limiter behind a trusted proxy before horizontal scaling.
