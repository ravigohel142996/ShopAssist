# Interview notes

- Why SQLite? Local setup and FTS5 are easy to reproduce; this prototype is not suitable for a serverless ephemeral filesystem. PostgreSQL is a future deployment migration, not implemented.
- Why deterministic authorization? An LLM must not decide whether customer/order identity matches. This prototype checks both order and customer email each time, rather than trusting a verification flag.
- Why extractive snippets? They avoid adding an LLM-generated claim. Keyword ranking does not prove that a snippet answers the question; table ordering and text extraction require review.
- Why item-level return results? An order can contain products with different returnability. Policy exceptions and condition checks need a human and this is only a preliminary assessment.
- What is missing? A proper session binding, recommendations, authenticated deployment, comprehensive rate limits, secure admin identity, robust document extraction, verified evaluation and operational observability. No live model has been evaluated.
