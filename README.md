# ShopAssist

### A customer-support assistant for the fictional VoltKart electronics store

ShopAssist is a **FastAPI prototype** that answers product and policy questions using the supplied documents, helps customers with orders, and creates support tickets. It combines deterministic application logic with an optional LLM-based evidence selector.

> **Prototype only:** Use fictional sample data, not real customer information. Order ID and email are weak identity checks, and the application has not received a production security audit.

[Demo](#demo-and-verification) · [Features](#features) · [Quick start](#quick-start) · [Architecture](#architecture) · [Testing](#testing-and-evaluation) · [Limitations](#limitations) · [Documentation](#documentation)

## Demo and verification

- **Repository:** [github.com/ravigohel142996/ShopAssist](https://github.com/ravigohel142996/ShopAssist)
- **Previously verified Production deployment:** [Open ShopAssist](https://shopassist-voltkart-5ptfl0qeg-ravigohel142996s-projects.vercel.app) — Vercel authentication is required. This is a deployment-specific URL; it may not contain changes merged later.
- **Verified by the owner on that deployment:** `/health` returned `{"status":"ok"}` and a product question returned an answer with a manual citation.
- **Verified on Preview:** order tracking with matching sample credentials and rejection with an incorrect email. Other Production workflows and hosted staff sign-in still require verification.

A Ready deployment indicates a successful build, not necessarily a working database or completed functional tests. Reviewers need authorized access to the protected demo.

## Features

| Capability | What it does |
| --- | --- |
| **Product and policy answers** | Retrieves relevant passages and links to the supplied manuals or policies. |
| **Recommendations** | Applies supported budget, stock and feature constraints, with document evidence where available. |
| **Order tracking** | Checks the order ID and checkout email before returning order or shipment details. |
| **Preliminary returns** | Applies deterministic rules using a fixed reference date; incomplete or inconsistent item details fail closed. |
| **Support tickets** | Creates tickets from customer requests and provides a staff dashboard for review and status updates. |
| **Conversation context** | Maintains conversation history with a session cookie; private operations still require order verification. |
| **Optional LLM** | Uses an OpenAI-compatible evidence selector when configured; deterministic paths work without a provider key. |

## Quick start

### Prerequisites

- Python **3.11 or later**, with SQLite FTS5 available.
- The fictional sample dataset included in `data/voltkart_sample_data/`.

### Run locally

```bash
git clone https://github.com/ravigohel142996/ShopAssist.git
cd ShopAssist
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m app.ingest
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

On Windows, activate the environment with `.venv\Scripts\activate` in Command Prompt. The ingestion command creates `shopassist.db` locally; `DATABASE_PATH` can override the runtime database path but does not change the ingestion command's output path.

| Page | Local address |
| --- | --- |
| Customer chat | [localhost:8000](http://127.0.0.1:8000/) |
| Staff dashboard | [localhost:8000/admin](http://127.0.0.1:8000/admin) |
| API documentation | [localhost:8000/docs](http://127.0.0.1:8000/docs) |
| Database health | [localhost:8000/health](http://127.0.0.1:8000/health) |

For **local staff API access**, set a long random `ADMIN_TOKEN` in your shell before starting the server; the dashboard uses that token. Do not commit it or share it in screenshots. The local token fallback is disabled on Vercel; hosted staff access requires Supabase Auth configuration and an authorized staff user. See [staff authentication](docs/STAFF_AUTH.md).

### Try these questions

1. **Product:** “Does the Voltra AeroBook 14 support two external monitors?”
2. **Recommendation:** “Suggest noise cancelling headphones under ₹10,000.”
3. **Tracking:** Enter fictional order `VK-100773` and `karan.joshi2@example.com`, then select **Track my order**.
4. **Return:** Start a new chat, enter fictional order `VK-100313` and `kabir.das2@example.com`, then select **Check a return**.
5. **Ticket:** “Please create a support ticket for a damaged monitor.”

Tracking and returns depend on the data available in the selected database. A ticket request writes a ticket. More examples and their verification status are in the [walkthrough](docs/WALKTHROUGH.md).

## Architecture

```mermaid
flowchart LR
    Data[Sample CSVs, manuals and policies] --> Ingest[Ingestion]
    Ingest --> DB[(SQLite locally / PostgreSQL when configured)]
    Browser[Customer or staff browser] --> API[FastAPI backend]
    API --> DB
    API --> Docs[Source documents]
    API -. Optional evidence selector .-> LLM[LLM provider]
```

- **Backend:** Python, FastAPI and psycopg; SQLite for local development and PostgreSQL for hosted persistence.
- **Retrieval:** SQLite FTS5 or PostgreSQL full-text search over ingested document chunks. Answers link to source documents; a citation establishes provenance, not necessarily semantic correctness.
- **Safety boundaries:** Order ID and email are checked for protected order operations. Return eligibility is determined by application rules, not the LLM.
- **Staff access:** Hosted ticket management uses server-verified Supabase Auth with an administrator-managed staff flag. Local-only development supports an `ADMIN_TOKEN` fallback.
- **Schema:** `schema.sql` and `migrations/postgres/` cover catalog, orders, documents, conversations, tickets, sessions and request limits.

## Configuration and deployment

`.env.example` lists local and optional provider settings. Environment variables are not automatically loaded by the commands above; set them in your shell or deployment platform. Keep credentials server-side and never commit them.

| Variable | Purpose |
| --- | --- |
| `DATABASE_PATH` | Optional local SQLite runtime path. |
| `DATABASE_URL` | Server-side PostgreSQL connection URL for hosted persistence. |
| `ADMIN_TOKEN` | Local-only staff API token when Supabase Auth is not configured. |
| `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY` | Hosted staff sign-in configuration; staff authorization must also be granted. |
| `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL` | Optional OpenAI-compatible evidence selector. |
| `RATE_LIMIT_PER_MINUTE` | Request limit based on the direct network peer. |

For Vercel, Supabase transaction-pooler settings, TLS, and secure secret handling, follow the [deployment guide](docs/DEPLOYMENT.md). Do not run ingestion or migrations against an existing cloud database without authorization. The dedicated cloud import is intentionally paused.

## Testing and evaluation

After local ingestion:

```bash
python -m pytest -q
python -m scripts.evaluate
python -m scripts.audit
```

The GitHub Actions workflow tests SQLite and a disposable PostgreSQL 16 instance. PostgreSQL integration tests need `TEST_DATABASE_URL`; never point them at the hosted application database. Previous local and CI results are described in [readiness](docs/READINESS.md).

A [manual source review](docs/EVALUATION.md) reported 10/10 on the ten supplied questions, including one qualified pass. This is an **offline, limited example set**, not a general accuracy score or live-model evaluation. Live LLM token usage, latency and cost have not been measured. See [evaluation outputs](docs/EVALUATION_OUTPUTS.md) for the recorded answers.

## Limitations

- **Partial cloud data:** The recorded import contains 1,290 of 1,665 order items and 928 of 956 shipments. Some return and tracking answers may be unavailable; ingestion remains paused.
- **Security:** Order ID plus email is not strong authentication. The direct-peer rate limiter can group users behind a proxy. Staff configuration and reviewer access must be verified in the target deployment.
- **Returns:** Results are preliminary and use the fixed reference date **20 December 2026**. Refund processing is not implemented.
- **Evidence coverage:** Many products lack manuals; the damaged Kestrel Band 5 manual is excluded. Recommendations and extraction support bounded feature vocabulary, not every possible request.
- **Language:** Navigation labels do not imply full Hindi or Hinglish answer support.
- **Data rights:** The supplied dataset is included for the assignment; redistribution rights beyond that use have not been independently verified.

## Documentation

- [Deployment and database configuration](docs/DEPLOYMENT.md) · [Staff authentication](docs/STAFF_AUTH.md)
- [Readiness and sample inputs](docs/READINESS.md) · [Requirements status](docs/REQUIREMENTS_STATUS.md)
- [Data audit](docs/DATA_AUDIT.md) · [Evaluation](docs/EVALUATION.md) · [Raw evaluation outputs](docs/EVALUATION_OUTPUTS.md)
- [Five-minute walkthrough](docs/WALKTHROUGH.md) · [Submission index](docs/SUBMISSION.md) · [Interview preparation](docs/INTERVIEW.md)
