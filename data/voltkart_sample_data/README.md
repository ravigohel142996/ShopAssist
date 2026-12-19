# VoltKart sample data

Everything here is fictional: the store, the brands, the products, the customers, the emails and the payment ids.

| Path | What it is |
|---|---|
| `manuals/` | 25 product manuals (PDF). Some are long, some have big tables, and not all of them are in perfect shape. |
| `policies/` | Store policies in Markdown: returns, refunds, warranty, shipping |
| `products.csv` | 300 products. `manual_file` links a product to its manual. |
| `customers.csv` | 500 customers |
| `orders.csv` | 1,000 orders. `items` lists `product_id x quantity`, separated by `;`. `razorpay_payment_id` is empty for cash on delivery orders. |
| `order_items.csv` | The same order lines, one per row, with the unit price at the time of purchase |
| `shipments.csv` | Tracking id, carrier and shipping status for every order that was not cancelled |
| `eval_questions.json` | 10 test questions. Work out the right answers and sources from the documents yourself. |
| `recommendation_questions.json` | 4 test requests with a budget and needs, for the product suggestion feature |

**Dates.** All dates are relative to the store's "today", **2026-12-20**. Use that date (make it configurable, e.g. `STORE_TODAY=2026-12-20`) for the 7 day return window, so your results match ours.

**Money.** All amounts are in Indian rupees (₹), GST included.
