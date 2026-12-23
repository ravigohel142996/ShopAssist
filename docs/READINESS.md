# Submission readiness

The original deployment of `3428a04` returned HTTP 503 on health and on chat. The rate limiter failed on the first database operation. The original main-branch [GitHub run](https://github.com/ravigohel142996/ShopAssist/actions/runs/51035674344) passed both jobs. See [deployment](DEPLOYMENT.md) for the connection change and release checks.

## Test scope

The repository includes the complete fictional data. With the pinned dependencies on Python 3.12, the baseline passed 35 tests with five PostgreSQL tests skipped. Enabling a disposable PostgreSQL 16 instance yielded 40 passes. The database patch adds four adapter tests. The full local suite with PostgreSQL passed 44 tests. The GitHub workflow uses Python 3.11. The optional LLM provider was not used.

The dedicated cloud database holds 300 products, 500 customers, 1,000 orders, 1,290 of 1,665 item lines, 928 of 956 shipments and 215 chunks. Of 72 orders without shipments, 44 are cancelled. There are 225 orders without item lines. Do not re-import this dataset without approval.

## Demonstration inputs

Enter the ID and email in the order fields and start a fresh conversation when changing customers. All examples are fictional. The expected outcomes below are checks for the partial cloud data.

| Question | Order fields | Expected outcome |
| --- | --- | --- |
| Does the Voltra AeroBook 14 support two external monitors? | Leave blank | Manual page 1 describes support for up to three displays. |
| Suggest noise cancelling headphones under ₹10,000. | Leave blank | Auron Pulse ANC at ₹8,990, with page 1 evidence. |
| Track my order. | VK-100773, karan.joshi2@example.com | Shipment in transit. Try an incorrect email first to verify denial. |
| Can I return my order? | VK-100313, kabir.das2@example.com | Preliminary eligibility for the Kestrel Forge 16 using the store date of 20 December 2026. |
| Please create a support ticket for a damaged monitor. | Leave blank | An open ticket and its generated reference. |

For a missing shipment, track VK-100001 with ishaan.agarwal@example.com. For an incomplete return, use VK-100801 with ira.fernandes@example.com. The assistant must withhold eligibility for missing item details. These two edge cases differ from the fully imported local database.

## Release limits

Continue to use fictional data. The order check is a demonstration of matching an ID and email. The rate limiter uses the immediate peer, which may represent multiple users behind a proxy. No refunds are processed. A working Preview must be independently checked after any configuration change. The owner must authorise merging and promoting. Reviewer access to the private repository must be arranged separately.
