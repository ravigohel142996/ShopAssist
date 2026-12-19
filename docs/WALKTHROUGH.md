# Five-minute walkthrough script (recording not yet made)

1. (0:00–0:45) Introduce the fictional VoltKart scenario, goals and explicitly state this is an incomplete prototype, not a production deployment.
2. (0:45–1:30) Run ingestion twice and show identical counts. Explain PDF page chunks, FTS and the damaged Band 5 extraction warning.
3. (1:30–2:15) Open the customer page and ask for a policy; follow the citation to the original document. Explain that excerpts are not verified answers.
4. (2:15–3:00) Demonstrate a wrong email denial and a matching order/email using the fictional dataset. Show return eligibility and the fixed reference date.
5. (3:00–3:45) Create a support ticket, open `/admin`, authenticate, inspect and update it.
6. (3:45–4:30) Run `python -m pytest -q` and open the raw evaluation outputs. Explain that recommendation and official answer verification remain incomplete.
7. (4:30–5:00) Explain the lack of production session authentication/rate limiting, LLM, scalable database and deployment; do not present as production-ready.

## Updated five-minute recording outline (do not imply cloud deployment)

- 0:00–0:35: Introduce fictional VoltKart support and local-only preview; state cloud and live Gemini are pending.
- 0:35–1:25: Ask a supported manual question, expand its citation, and open the original page; show conservative abstention on an unknown fact.
- 1:25–2:10: Show a recommendation and its stock, price, manual evidence and any budget shortfall.
- 2:10–2:55: Enter an example fictional order ID/email from the local dataset; demonstrate verification, preliminary return result and wrong-email refusal without displaying real data.
- 2:55–3:35: Create a support ticket and show admin using a preconfigured server-side test token; avoid displaying secrets.
- 3:35–4:20: Explain SQLite versus locally tested PGlite/PostgreSQL, private schema and cookie isolation. Explicitly say real Supabase persistence and Vercel deployment are unverified.
- 4:20–5:00: Show tests and source-checked deterministic evaluation; say no live token, latency or cost results exist, and point to deployment blockers and the requirement matrix.
