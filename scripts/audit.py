import csv, json, collections, pathlib
import pymupdf
D=pathlib.Path('data/voltkart_sample_data')
print('# Dataset audit\n\nGenerated from supplied fictional data; CSV values are strings unless converted on import.\n')
tables={}
for p in sorted(D.glob('*.csv')):
    rows=list(csv.DictReader(p.open(newline='',encoding='utf8'))); tables[p.stem]=rows
    print(f'## {p.name}: {len(rows)} rows\n')
    print('Columns:', ', '.join(rows[0].keys()))
    print('\nMissing:', ', '.join(f'{k}: {sum(not r[k] for r in rows)}' for k in rows[0]))
    print('\nExact duplicate rows:',len(rows)-len({tuple(r.items()) for r in rows}),'\n')
print('## Relationships and categories\n')
print('Keys: products.product_id, customers.customer_id, orders.order_id, order_items.(order_id,line_no), shipments.tracking_id. Foreign keys: orders.customer_id → customers, order_items.order_id → orders, order_items.product_id → products, shipments.order_id → orders.\n')
print('Orders without a shipment:',len({r['order_id'] for r in tables['orders']}-{r['order_id'] for r in tables['shipments']}))
print('\nCategories:',dict(collections.Counter(r['category'] for r in tables['products'])))
print('\nProducts with manual link:',sum(bool(r['manual_file']) for r in tables['products']))
print('\n## PDFs\n')
for p in sorted((D/'manuals').glob('*.pdf')):
    try:
        doc=pymupdf.open(p); counts=[len(page.get_text()) for page in doc]; print(f'- {p.name}: {len(doc)} pages, {sum(counts)} extracted characters')
    except Exception as e: print(f'- {p.name}: extraction failed ({type(e).__name__})')
print('\nKestrel Band 5 emits MuPDF syntax/stream errors and may have incomplete text. ProStation is the long 108-page manual. Table extraction fidelity has not been independently validated.\n')
for name in ['eval_questions.json','recommendation_questions.json']:
    print('## '+name+'\n'); print('\n'.join('- '+r['id']+': '+r['question'] for r in json.loads((D/name).read_text())))
print('\n## Return policy\nSeven-day window; unused, original packaging and accessories required; hygiene-sealed in-ear items, digital products, non-returnable products and customer damage excluded. Damaged, defective or wrong items reported within 48 hours are exceptions. See policies/returns.md for full wording.\n')
