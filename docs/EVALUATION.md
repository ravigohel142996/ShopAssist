# Phase 2 evaluation (local, no provider key)

Reproduce: `python -m scripts.evaluate`. Raw responses are in `EVALUATION_OUTPUTS.md`. The provider was disabled because no key was configured, so these results do not measure LLM quality. The following is a conservative manual assessment against the original fictional PDF/Markdown documents; returning a relevant quotation without answering the question counts as a failure.

| ID | Result | Source check / explanation |
|---|---|---|
| Q01 | Fail | No answer. AeroBook 14 manual p. 1 lists up to three displays. |
| Q02 | Fail | No answer. AeroBook 14 Lite manual p. 1 lists one external display. |
| Q03 | Fail | No answer. View 27Q manual p. 1 says it has no USB-C and cannot charge a laptop. |
| Q04 | Fail | No answer. Nimbus Phone 9 manual p. 1 contains a conflicting box list and charging specification; the latter says a charger is included. This needs explicit conflict handling rather than a guess. |
| Q05 | Fail | No answer. ProStation service manual pp. 28–29 contain E-087 details; page-boundary table context needs careful review. |
| Q06 | Fail | No answer. Nimbus Smart TV 55 manual p. 2 says MKV with HEVC plays from USB up to 4K 60 fps. |
| Q07 | Pass | Returns policy §1 says seven days; response cites the actual section using synthetic Markdown p. 1. |
| Q08 | Fail | Response quotes the relevant hygiene-seal exception (returns policy §3) but doesn't ask whether the seal is broken or give an explicit conditional answer. |
| Q09 | Pass | Warranty policy §2 excludes cracked screens; response also notes the optional protection plan (§3), with valid citations. |
| Q10 | Fail | The phone manual doesn't state video playback hours in extracted pages 1–4; the assistant declines to verify, but does not explicitly explain the missing specification or cite the source inspected. |

**Score: 2/10**, conservatively assessed for this no-provider run. No provider-backed score is claimed.

## Recommendation results, checked against inventory and manual p. 1

- R01: no qualifying match. Closest evidenced alternative **Voltra AeroBook 14**, ₹68,990, stock 64, ₹8,990 over budget; p. 1 states up to three displays. The Lite supports only one. Coding suitability is not independently established.
- R02: **Auron Pulse ANC**, ₹8,990, stock 44; p. 1 states hybrid active noise cancelling.
- R03: no qualifying match. Closest evidenced alternative **Nimbus Phone 9 Pro**, ₹49,999, stock 85, ₹9,999 over budget; p. 1 states 15 W wireless charging.
- R04: **Pixelle View 27Q**, ₹24,990, stock 72; p. 1 states 165 Hz.

The values and quotations above were checked against the supplied CSV and PDF files; this is not proof of catalog completeness, because 275 products lack manuals. Unsupported requested features are rejected. The feature vocabulary is deliberately small, and the parser does not establish subjective coding/gaming suitability.

## Five custom tests

The `test_mandatory_custom_behavior` test passes for one example each of wrong email, prompt injection, out-of-scope question, abusive message and ambiguous product name. These examples are not evidence of comprehensive safety against varied phrasings.

## Outstanding evaluation work

Configure an API key securely and allow network access to the chosen provider; rerun all ten, independently check model-selected quotations and score again. Expand tests for return policy edge cases, malicious tool responses, session theft, rate limiting, long PDF table relationships and incomplete extraction. No live provider tokens, costs or latency have been measured.
