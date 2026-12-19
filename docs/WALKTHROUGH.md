# Five-minute walkthrough script (recording not yet made)

1. (0:00–0:45) Introduce the fictional VoltKart scenario, goals and explicitly state this is an incomplete prototype, not a production deployment.
2. (0:45–1:30) Run ingestion twice and show identical counts. Explain PDF page chunks, FTS and the damaged Band 5 extraction warning.
3. (1:30–2:15) Open the customer page and ask for a policy; follow the citation to the original document. Explain that excerpts are not verified answers.
4. (2:15–3:00) Demonstrate a wrong email denial and a matching order/email using the fictional dataset. Show return eligibility and the fixed reference date.
5. (3:00–3:45) Create a support ticket, open `/admin`, authenticate, inspect and update it.
6. (3:45–4:30) Run `python -m pytest -q` and open the raw evaluation outputs. Explain that recommendation and official answer verification remain incomplete.
7. (4:30–5:00) Explain the lack of production session authentication/rate limiting, LLM, scalable database and deployment; do not present as production-ready.
