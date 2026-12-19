# ShopAssist / VoltKart — prototype, not production-ready

A small FastAPI and SQLite prototype for the fictional VoltKart support assignment. This is **not a complete submission**: document answers are unverified extracts, recommendations are unavailable, and multiple security and deployment requirements remain open. See [raw evaluation outputs](docs/EVALUATION_OUTPUTS.md), [data audit](docs/DATA_AUDIT.md), [walkthrough script](docs/WALKTHROUGH.md), and [interview notes](docs/INTERVIEW.md).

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

SQLite is used for local reproducibility, not persistent cloud deployment. The UI uses plain HTML/CSS/JS rather than React to minimize dependencies. No LLM is integrated; search returns literal snippets, not synthesized answers. The Supabase and Vercel connectors were inspected, but no project or deployment was created.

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

`POST /chat` accepts `{message, conversation_id?, order_id?, email?}`. Each private order operation re-checks the order ID and email against both the order and customer rows. Return eligibility checks delivery state, missing/future dates, a seven-day window using the fixed date, and each line's returnable flag. It is preliminary: physical condition, hygiene seals and defective-item exceptions require support review. No model can override it because there is no model. Order, shipping and return access do not use a model-generated authorization flag.

`GET /health` checks database connectivity. `/documents/{name}` serves supplied documents. `/admin/tickets` (GET with optional status), `/admin/tickets/{id}` (GET and PATCH) require `Authorization: Bearer <ADMIN_TOKEN>`. The admin page keeps the entered token in page memory. Ticket data and messages persist locally in SQLite. `llm_usage` is reserved but unused. No refunds are implemented.

## Evaluation and costs

The 10 official questions and four recommendation requests were executed via the API; raw output is in `docs/EVALUATION_OUTPUTS.md`. They have **not** been manually verified against original documents, so no pass score is claimed. Recommendation requests are not supported. Automated tests: 7 passed, 6 warnings locally; see CI for subsequent results. Two custom checks (wrong email and prompt injection) are covered, but the required out-of-scope, abusive and ambiguous product checks are not complete. There are no live model calls; provider token usage, latency and cost per chat are **not measured**. There is no answer cache or provider configuration.

## Security and limitations

This is a prototype for fictional data only. Email+order ID is the brief's minimum check, not strong customer authentication. There is no rate limiting, session authentication, expiry, CSRF protection, real admin identity management or brute-force protection. A caller can supply arbitrary conversation IDs, so do not assume conversation isolation or expose real data. Email addresses in messages are redacted, but other sensitive content may remain. FTS output can be irrelevant, incomplete, or misleading; it must not be treated as a verified answer. No prompt-injection defense beyond a narrow keyword refusal is claimed. Markdown served directly may download rather than open at a page. No natural language requirement extraction, recommendation ranking, Hindi support, structured tool calling, LLM context memory, public answer cache, real refunds, or comprehensive automated security suite has been implemented.

For deployment, first implement a proper authenticated session and admin identity, rate limits, secure logging, safe document handling and complete evaluation; migrate to a dedicated persistent PostgreSQL service and adapt schema, ingestion and full-text search. Run the API on a persistent service behind HTTPS, configure secrets in its secret manager, and serve the UI on the same origin or configure explicit trusted origins. Vercel's ephemeral filesystem cannot persist this SQLite database. No deployment URL is claimed.
