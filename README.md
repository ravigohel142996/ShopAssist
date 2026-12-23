# ShopAssist / VoltKart

A FastAPI prototype for the fictional VoltKart electronics-support assignment. It provides cited product and policy answers, evidence-limited recommendations, order/email-verified tracking and preliminary returns, support tickets, and a simple admin page. It is **not production-ready** and must not be used with real customer data.

**Release status.** [Production demo](https://shopassist-voltkart-5ptfl0qeg-ravigohel142996s-projects.vercel.app) is protected by Vercel authentication. The owner confirmed production `/health` returned `{"status":"ok"}` and a cited product answer worked. Production order, return, recommendation and ticket workflows have not yet been verified in this release. See [readiness](docs/READINESS.md) for the test scope and demo inputs, [deployment](docs/DEPLOYMENT.md) for the Supabase connection fix, and the [submission index](docs/SUBMISSION.md) for the deliverables. The cloud import is intentionally partial. No live LLM usage or cost was measured.

## Local setup

Python 3.11+ and SQLite with FTS5 are required. The provided fictional dataset is committed under `data/voltkart_sample_data/`; redistribution rights beyond the assignment have not been independently verified. The GitHub repository is public; reviewer access to the protected demo must be arranged separately.

```sh
git clone https://github.com/ravigohel142996/ShopAssist.git
cd ShopAssist
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python -m app.ingest
export ADMIN_TOKEN='replace-with-a-long-random-secret'
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/`, `/admin`, or `/docs`. For Windows, activate with `.venv\Scripts\activate` and set the token with `set ADMIN_TOKEN=...` in Command Prompt. Keep credentials out of Git and chat. `DATABASE_PATH` overrides the SQLite runtime path; the module ingestion command writes `shopassist.db`. The local admin token is required only for the admin API.

```sh
python -m pytest -q
python -m scripts.evaluate
python -m scripts.audit
```

A clean exported repository plus the current changes ingested locally with counts **300 products, 500 customers, 1,000 orders, 1,665 items, 956 shipments, 215 document chunks**; the database branch passed **44 tests** with a disposable PostgreSQL 16 server. Without `TEST_DATABASE_URL`, five PostgreSQL cases are skipped. Use an isolated database only. PDF extraction emits warnings for the damaged Kestrel Band 5 manual; its evidence is excluded from answers.

## Architecture and data

```mermaid
flowchart LR
 CSV[Sample CSVs] --> Ingest[Idempotent ingestion]
 PDF[Manuals and policies] --> Ingest
 Ingest --> DB[(SQLite locally / PostgreSQL on Preview)]
 UI[Customer and admin browser] --> API[FastAPI]
 API --> DB
 API --> Docs[Original documents]
 API -. optional public evidence .-> LLM[Evidence selector]
```

`schema.sql` and `migrations/postgres/` define products, customers, orders, order_items, shipments, document chunks, conversations, messages, tickets, usage, sessions and request limits. Primary and foreign keys protect relationships; category/stock, customer, product, document, conversation and ticket indexes support lookups, with SQLite FTS5 or PostgreSQL full-text search for document content. CSV ingestion uses conflict-ignore, so existing changed rows are **not refreshed**; PDF chunks are rebuilt. Markdown citations use synthetic page 1.

Every private order request checks order ID and email. Return decisions are deterministic and preliminary, using fixed reference date **2026-12-20**; missing or inconsistent item lines fail closed. Missing shipment records are reported as unavailable. Order ID plus email is weak identity; hosted staff access uses [Supabase Auth](docs/STAFF_AUTH.md), with a token for local development only; rate limiting uses the direct peer and may be inaccurate behind a proxy. No refunds are implemented.

## Evaluation and limitations

The ten official questions and four recommendation prompts were run locally with the provider disabled. The existing [manual source review](docs/EVALUATION.md) reports 10/10 on those examples, including a qualified pass for conflicting source statements; this is not a general-accuracy or live-model score. [Raw outputs](docs/EVALUATION_OUTPUTS.md) show the answers. Recommendations use bounded feature vocabulary and original-document evidence; 275 products have no manual. Citation provenance does not guarantee semantic correctness. Hindi/Hinglish navigation labels do not imply multilingual answer support.

The dedicated Supabase project has **300 products, 500 customers, 1,000 orders, 1,290/1,665 order items, 928/956 shipments and 215 document chunks**. Some orders cannot be evaluated for returns or tracking. No further ingestion should occur without the owner's approval.

The optional OpenAI-compatible selector uses `LLM_API_KEY`, `LLM_BASE_URL`, and `LLM_MODEL` as backend-only environment variables. Estimated cost additionally requires both price variables in `.env.example`. No live provider was tested; tokens, latency and cost are unavailable. The deployed backend uses sensitive server-side database and admin settings. Production health and one cited product response were owner-verified; other production workflows remain unverified. Do not expose them to the browser or share them in chat.

## Handoff

- [Data audit](docs/DATA_AUDIT.md) · [Requirement matrix](docs/REQUIREMENTS_STATUS.md) · [Deployment guide](docs/DEPLOYMENT.md)
- [Five-minute demonstration script](docs/WALKTHROUGH.md) · [Interview preparation](docs/INTERVIEW.md) · [Submission index](docs/SUBMISSION.md)
- [Merged prototype PR](https://github.com/ravigohel142996/ShopAssist/pull/1)
