# Interview notes

- Why SQLite? Local setup and FTS5 are easy to reproduce; this prototype is not suitable for a serverless ephemeral filesystem. PostgreSQL runtime and CI coverage exist; the dedicated Supabase schema is provisioned, but data import and end-to-end cloud verification remain pending.
- Why deterministic authorization? An LLM must not decide whether customer/order identity matches. This prototype checks both order and customer email each time, rather than trusting a verification flag.
- Why extractive snippets? They avoid adding an LLM-generated claim. Keyword ranking does not prove that a snippet answers the question; table ordering and text extraction require review.
- Why item-level return results? An order can contain products with different returnability. Policy exceptions and condition checks need a human and this is only a preliminary assessment.
- What is missing? Strong customer/admin identity, verified deployment, robust client-aware rate limits, broader evidence extraction, live model evaluation and operational observability. No live model has been evaluated.

## Phase 4 trade-offs

The database adapter preserves the existing SQLite local workflow while switching search to PostgreSQL `tsvector`/GIN and binding all SQL values; PGlite provided an inexpensive PostgreSQL-wire check, not substitute evidence for actual Supabase, concurrent transactions or persistent restart. Atomic `INSERT ... ON CONFLICT` makes the rate counter shared, but its direct-peer key is unreliable behind a proxy. Independent browser cookies provide capability isolation, not verified customer identity. CSV imports intentionally do not update rows; document pages are replaced transactionally, and migration tracking, safe upgrades, pool sizing and production roles need more work. Provider quotes demonstrate provenance only; the live selector probe reports measured usage rather than conflating it with the deterministic evaluation.
