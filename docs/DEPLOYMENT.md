# Deploying ShopAssist on Vercel

The app runs on Python 3.12 with FastAPI and psycopg 3.2.9. Vercel discovers the app through `api/index.py`. The database is PostgreSQL in the dedicated [Supabase project](https://supabase.com/dashboard/project/pkfjvkurmjvpystlqfra). Do not run ingestion, migrations or integration tests against that project. The partial import is intentional.

## Choose one database configuration

In [Vercel environment variables](https://vercel.com/ravigohel142996s-projects/shopassist-voltkart/settings/environment-variables), check Preview and Production separately. Store the database URI as a sensitive server-side value. Never put credentials in a PR, a browser bundle, a screenshot or a chat.

* **New configuration.** In Supabase, select Connect → Transaction pooler and use its exact URI for `DATABASE_URL`. Keep the username including the project reference, the assigned hostname, port 6543 and database postgres. Percent-encode only the password once. For example, an at sign becomes `%40`. Require TLS. Leave `SUPABASE_POOLER_HOST` unset.
* **Existing direct URI stored as a Vercel secret.** Set `SUPABASE_POOLER_HOST` to just the Host field from the same project's Transaction pooler panel. Never derive it from the region. The runtime accepts a direct Supabase URI with user postgres, a 20-character project reference, default port 5432, database postgres and optional sslmode=require. It passes the password to psycopg separately, so a literal at sign cannot split the hostname. Other reserved characters must still be encoded. It selects the corresponding project user and port 6543, verifies the hostname and TLS certificate against the [official Supabase CA](https://supabase-downloads.s3-ap-southeast-1.amazonaws.com/prod/ssl/prod-ca-2021.crt), and rejects unsupported URI shapes. Remove this override if switching to a ready-made pooled URI. The importer does not use the override.

The bundled public root CA expires on 26 April 2031. Check Supabase's [SSL guide](https://supabase.com/docs/guides/platform/ssl-enforcement) for rotation instructions. Keep prepared statements off for the shared transaction pooler. Search path configuration is transaction-local.

## Release checks

1. Deploy an approved branch as a protected Preview. A variable change only affects a new deployment. Verify that the commit and target match before testing.
2. Require HTTP 200 and `{"status":"ok"}` from `/health`. This exercises the connection and a simple query. Also verify a cited product response, a rejected order lookup, a verified order lookup, an incomplete return and a ticket. Confirm persistence through a separate request and check session isolation.
3. Verify that ticket access is denied to unauthorised users. The database change leaves existing admin authentication in place. The separate Supabase staff change has its own rollout instructions.
4. Keep the Production secret independent. Verify its configuration privately before any authorised rollout. After approval, repeat the checks on the Production alias. Do not share a protected deployment with reviewers unless they have access.

The deterministic path runs without an LLM key. Optional provider settings are listed in `.env.example`. Unmeasured provider costs and token usage must remain unreported.

## Incident evidence

At commit `3428a04`, Production health and the chat rate limiter logged `OperationalError`. On the previous Preview configuration a literal at sign in the password caused libpq to parse an invalid host. A controlled test that fixed only escaping then resolved an IPv6-only direct endpoint and failed as unreachable. These observations concern separate sensitive environment variables. The Production variable cannot be read back to prove that the two strings are identical.


After PR #3 was merged as `5c5cac0`, the owner configured the Production pooler override and reported `/health` returning `{ "status": "ok" }` and a cited product chat response. Preview health, product chat, successful tracking and wrong-email rejection were also owner-verified. This does not establish that the separate Production URI had precisely the same formatting defects observed in Preview; only its original database access failure and recovery after the pooler fix are established.
