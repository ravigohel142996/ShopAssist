# Dataset audit

Generated from supplied fictional data; CSV values are strings unless converted on import.

## customers.csv: 500 rows

Columns: customer_id, full_name, email, phone, city, created_at

Missing: customer_id: 0, full_name: 0, email: 0, phone: 0, city: 0, created_at: 0

Exact duplicate rows: 0

## order_items.csv: 1665 rows

Columns: order_id, line_no, product_id, quantity, unit_price_inr

Missing: order_id: 0, line_no: 0, product_id: 0, quantity: 0, unit_price_inr: 0

Exact duplicate rows: 0

## orders.csv: 1000 rows

Columns: order_id, customer_id, customer_email, order_date, status, delivered_at, total_inr, payment_method, razorpay_payment_id, shipping_city, items

Missing: order_id: 0, customer_id: 0, customer_email: 0, order_date: 0, status: 0, delivered_at: 77, total_inr: 0, payment_method: 0, razorpay_payment_id: 70, shipping_city: 0, items: 0

Exact duplicate rows: 0

## products.csv: 300 rows

Columns: product_id, name, brand, category, price_inr, mrp_inr, warranty_months, returnable, stock, manual_file, short_description

Missing: product_id: 0, name: 0, brand: 0, category: 0, price_inr: 0, mrp_inr: 0, warranty_months: 0, returnable: 0, stock: 0, manual_file: 275, short_description: 275

Exact duplicate rows: 0

## shipments.csv: 956 rows

Columns: tracking_id, order_id, carrier, status, last_update, eta

Missing: tracking_id: 0, order_id: 0, carrier: 0, status: 0, last_update: 0, eta: 923

Exact duplicate rows: 0

## Relationships and categories

Keys: products.product_id, customers.customer_id, orders.order_id, order_items.(order_id,line_no), shipments.tracking_id. Foreign keys: orders.customer_id → customers, order_items.order_id → orders, order_items.product_id → products, shipments.order_id → orders.

Orders without a shipment: 44

Categories: {'Laptop': 6, 'Monitor': 4, 'Headphones': 2, 'Earbuds': 2, 'Speaker': 1, 'Soundbar': 1, 'Smartphone': 4, 'Tablet': 1, 'Smartwatch': 2, 'Fitness band': 1, 'Router': 2, 'Keyboard': 1, 'Mouse': 1, 'Webcam': 15, 'Action camera': 1, 'Power bank': 1, 'Charger': 11, 'Desktop': 1, 'Television': 1, 'Storage': 40, 'Cable': 39, 'Strap': 15, 'Bag': 28, 'Case': 18, 'Audio': 16, 'Mouse pad': 12, 'Smart home': 21, 'Stand': 13, 'Pen': 11, 'Hub': 8, 'Screen guard': 21}

Products with manual link: 25

## PDFs

- auron_boom_mini_manual.pdf: 3 pages, 6026 extracted characters
- auron_buds_air_2_manual.pdf: 3 pages, 6496 extracted characters
- auron_pulse_anc_manual.pdf: 4 pages, 7901 extracted characters
- auron_soundbar_s5_manual.pdf: 3 pages, 6095 extracted characters
MuPDF error: format error: bad data in a85d: ''

MuPDF error: syntax error: syntax error in content stream

MuPDF error: format error: object out of range (14 0 R); xref size 14

- kestrel_band_5_manual.pdf: 3 pages, 1354 extracted characters
- kestrel_fit_watch_3_manual.pdf: 3 pages, 6843 extracted characters
- kestrel_forge_16_manual.pdf: 5 pages, 12819 extracted characters
- kestrel_glide_m3_manual.pdf: 3 pages, 5390 extracted characters
- kestrel_mech_k2_manual.pdf: 3 pages, 5701 extracted characters
- nimbus_chromebook_go_11_manual.pdf: 4 pages, 8615 extracted characters
- nimbus_phone_9_manual.pdf: 4 pages, 7342 extracted characters
- nimbus_phone_9_pro_manual.pdf: 4 pages, 7455 extracted characters
- nimbus_smart_tv_55_manual.pdf: 5 pages, 8267 extracted characters
- nimbus_tab_11_manual.pdf: 3 pages, 6083 extracted characters
- pixelle_cam_4k_manual.pdf: 3 pages, 5897 extracted characters
- pixelle_snap_x_manual.pdf: 3 pages, 5605 extracted characters
- pixelle_view_27q_manual.pdf: 4 pages, 7776 extracted characters
- pixelle_view_32u_manual.pdf: 4 pages, 7792 extracted characters
- voltra_aerobook_14_lite_manual.pdf: 4 pages, 9971 extracted characters
- voltra_aerobook_14_manual.pdf: 4 pages, 10119 extracted characters
- voltra_charge_duo_65w_manual.pdf: 3 pages, 5452 extracted characters
- voltra_mesh_ax3000_manual.pdf: 3 pages, 6887 extracted characters
- voltra_powercube_20000_manual.pdf: 3 pages, 5790 extracted characters
- voltra_prostation_service_manual.pdf: 108 pages, 363034 extracted characters
- voltra_router_ax1800_manual.pdf: 3 pages, 5580 extracted characters

Kestrel Band 5 emits MuPDF syntax/stream errors and may have incomplete text. ProStation is the long 108-page manual. Table extraction fidelity has not been independently validated.

## eval_questions.json

- Q01: Does the Voltra AeroBook 14 support two external monitors?
- Q02: Can I connect two monitors to the Voltra AeroBook 14 Lite?
- Q03: Can the Pixelle View 27Q charge my laptop over USB-C?
- Q04: Does the Nimbus Phone 9 come with a charger in the box?
- Q05: My Voltra ProStation shows error E-087. What does it mean?
- Q06: Will the Nimbus Smart TV 55 play an MKV file with HEVC video from a USB drive?
- Q07: How many days do I have to return a product?
- Q08: I opened my Auron Buds Air 2 and don't like them. Can I return them?
- Q09: Is a cracked screen covered by warranty?
- Q10: What is the video playback battery life of the Nimbus Phone 9 in hours?
## recommendation_questions.json

- R01: My budget is ₹60,000. I need a laptop for coding and I want to use two external monitors.
- R02: I fly a lot. Suggest noise cancelling headphones under ₹10,000.
- R03: I want a phone under ₹40,000 that supports wireless charging.
- R04: Need a monitor for gaming with a high refresh rate, budget around ₹30,000.

## Return policy
Seven-day window; unused, original packaging and accessories required; hygiene-sealed in-ear items, digital products, non-returnable products and customer damage excluded. Damaged, defective or wrong items reported within 48 hours are exceptions. See policies/returns.md for full wording.
