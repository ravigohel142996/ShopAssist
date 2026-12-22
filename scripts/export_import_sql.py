"""Produce a rerunnable fictional-data SQL import for a dedicated PostgreSQL schema.

Run only against a new, dedicated ShopAssist database. CSV conflicts are not updated;
document chunks are updated on their unique document/page/section key. No secrets
are included. The generated output is intentionally ignored by Git.
"""
import sqlite3
import tempfile
from pathlib import Path
from app.ingest import ingest, TABLES


def literal(value):
    if value is None: return 'NULL'
    if isinstance(value, (int, float)): return str(value)
    if '\x00' in value: raise ValueError('NUL is not valid in PostgreSQL text')
    # E strings make backslashes explicit independent of server settings.
    return "E'" + value.replace('\\', '\\\\').replace("'", "''") + "'"


def export(path):
    with tempfile.TemporaryDirectory() as td:
        dbpath=Path(td)/'dataset.db'; counts=ingest(dbpath)
        with sqlite3.connect(dbpath) as db, Path(path).open('w',encoding='utf-8',newline='\n') as out:
            out.write('-- Fictional VoltKart data only; run against the dedicated ShopAssist database.\n')
            out.write('BEGIN;\nSET LOCAL search_path TO shopassist, pg_catalog;\n')
            for table in (*TABLES,'doc_chunks'):
                cur=db.execute(f'SELECT * FROM {table}')
                columns=[d[0] for d in cur.description]
                if table=='doc_chunks': columns.remove('id')
                indices=[i for i,d in enumerate(cur.description) if d[0] in columns]
                suffix=' ON CONFLICT DO NOTHING' if table!='doc_chunks' else ' ON CONFLICT (document,page,section) DO UPDATE SET content=EXCLUDED.content'
                out.write('-- '+table+'\n')
                for row in cur:
                    values=[row[i] for i in indices]
                    if table=='products':
                        idx=columns.index('returnable'); values[idx]=values[idx].lower()=='true'
                    vals=[('TRUE' if v else 'FALSE') if isinstance(v,bool) else literal(v) for v in values]
                    out.write('INSERT INTO '+table+' ('+','.join(columns)+') VALUES ('+','.join(vals)+')'+suffix+';\n')
            out.write('COMMIT;\n')
            out.write("SELECT 'products' AS table_name, count(*) AS rows FROM shopassist.products UNION ALL SELECT 'customers',count(*) FROM shopassist.customers UNION ALL SELECT 'orders',count(*) FROM shopassist.orders UNION ALL SELECT 'order_items',count(*) FROM shopassist.order_items UNION ALL SELECT 'shipments',count(*) FROM shopassist.shipments UNION ALL SELECT 'doc_chunks',count(*) FROM shopassist.doc_chunks;\n")
    return counts

if __name__=='__main__':
    import sys
    if len(sys.argv)!=2: raise SystemExit('Usage: python -m scripts.export_import_sql OUTPUT.sql')
    print(export(sys.argv[1]))
