# Demonstration readiness and verification report

## Scope and preflight

The owner requested no further ingestion. Fresh read-only Supabase connector counts: 300 products, 500 customers, 1,000 orders, **1,290/1,665 order items**, **928/956 shipments**, 215 chunks. A subsequent aggregate query found 225 orders have no item lines and 72 have no shipment rows (44 of the absent shipment rows also do not exist in the original supplied dataset). The remaining 28 shipments and 375 item rows were not imported. Based on line counts, no orders with some lines had a different count from their source `orders.items`; this count-only check does not independently verify all values. Do not import further without approval. Missing data affects which tracking and return examples can be evaluated; do not claim a full cloud evaluation.

## Changes from this audit

Return eligibility now compares normalized order lines with the source order's compact items string, including line number, product ID and quantity. Missing, partial or inconsistent lines fail closed rather than producing preliminary eligibility; the return decision still checks status and date first. Missing shipment already reports no available record and does not fabricate a tracking number. Automated regressions simulate partial item rows, missing shipment and wrong email. The tracking shortcut now sends a tracking request, and chat controls are disabled during an in-flight request to avoid cross-conversation races.

## Verified and not verified

- Local SQLite: `pytest -q` **34 passed, 5 skipped, 8 warnings**. Skips require `TEST_DATABASE_URL`. The new partial-order PostgreSQL test passed separately against local PGlite; PostgreSQL 16 CI on the preceding commit passed four integration tests. Check the latest PR run for this revision.
- Ten official questions and four recommendations rerun against the **complete local SQLite dataset**, all returned HTTP 200; response text was unchanged from the earlier run. HTTP success is not a correctness score. Prior manual source check and Q04 qualification remain in EVALUATION.md; it is not a live model or partial Supabase evaluation.
- Local HTTP `/health`, `/`, `/admin` returned 200. jsdom with actual local HTTP tested navigation language, track shortcut, citation link creation, ticket creation, new chat, admin load/detail/status update. This is DOM integration, not a real browser, visual layout, keyboard/accessibility or responsive device test; no browser executable was available.
- Existing Vercel Preview for `aba367e` was READY, build events used Python 3.12 and reported no build error. `/health` returned the Vercel login page, not application health. The connector has no runtime log or authorized Preview request tool. Therefore Vercel backend-to-Supabase connectivity, deployed workflows and runtime errors remain unverified. Check latest PR Vercel status for the newest commit. No security controls were disabled.
- `DATABASE_URL` and `ADMIN_TOKEN` exist as sensitive Preview variables; their contents and validity were not examined. No LLM variables were listed in the project environment; live provider calls, actual token usage, latency and costs are **not measured**.
- Demo is a prototype, not production-ready. Order ID and email are weak identity, admin uses a shared token, and rate limiting is based on the direct network peer. Refunds are not implemented.

## Architecture

```mermaid
flowchart LR
  Browser[Customer / admin browser] -->|same-origin HTTP; session cookie| API[FastAPI on Vercel Preview]
  API -->|PostgreSQL; private schema| DB[(Dedicated Supabase)]
  API -->|optional public evidence only| LLM[Optional LLM evidence selector]
  API --> Docs[Bundled manuals / policies]
  CI[GitHub Actions] -->|SQLite and disposable PostgreSQL tests| API
```

LLM selection cannot authorize orders or decide returns. Source excerpts are cited, but provenance alone does not establish semantic correctness. Private request responses use no-store headers. Deployment protection remains enabled.

## Remaining demonstration checklist

1. Sign in to Vercel and open the latest branch Preview `/health`; check application runtime logs, and confirm the configured database connection works without sharing credentials. The connector can inspect builds but cannot perform an authenticated app request or fetch runtime logs.
2. Exercise customer and admin paths against that Preview using only the fictional dataset, including a known missing-item and missing-shipment order, authorization failures and source links. Use desktop and mobile viewports plus keyboard navigation.
3. If live LLM assessment is wanted, configure `LLM_API_KEY`, `LLM_BASE_URL` and `LLM_MODEL` as sensitive server-side Preview variables in Vercel. Set verified input/output prices only if cost reporting is desired. Do not send secrets via chat. Check provider/free-tier terms first; successful live calls may incur charges. Rerun the opt-in evaluation and record real values.
4. Do not merge, promote, externally submit or resume ingestion without approval. Record the five-minute demo only after the relevant environment and workflow checks pass.

## Owner-observed Preview error and final review

The owner supplied a screenshot showing the Preview page loads but both a greeting and the tracking shortcut return “We couldn’t complete that request.” This is **a confirmed UI-observed failure**, not a verified database diagnosis. Build logs and Supabase service health alone do not establish the cause. Vercel's connector exposes build events, not runtime request logs, and Preview protection prevents an authenticated request from this environment. The final code makes a database failure return a safe HTTP 503 and logs only the exception class; it does not fix or identify the underlying deployment configuration. Review the Preview's runtime logs and authenticated `/health`, without sharing DSNs, credentials, or raw logs that may contain secrets.

A clean `git archive` of the prior commit, overlaid with the final code changes and using the existing virtual environment, produced full local SQLite counts and 35 passed / 5 skipped. This is not a fresh dependency installation or a hosted Supabase test. A limited scan of tracked text files for common credential patterns and private-key headers found no matches; it is not a comprehensive secret audit. The supplied data is fictional according to its README; redistribution permission has not been independently verified.
