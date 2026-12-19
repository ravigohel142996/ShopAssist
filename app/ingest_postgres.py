"""Load supplied fictional CSVs and document pages into the private PostgreSQL schema.

All modifications, including replacing document pages, are committed atomically.
Existing CSV records are intentionally not updated by repeated imports.
"""
import csv, os, re, sys
from pathlib import Path
import pymupdf
import psycopg
from .ingest import ROOT, DATA, TABLES


def ingest_postgres(dsn, data=DATA):
    if not dsn.startswith(('postgres://','postgresql://')):
        raise ValueError('A PostgreSQL URL is required')
    # Apply DDL before opening the data-import transaction.
    with psycopg.connect(dsn,autocommit=True,prepare_threshold=None) as db:
        for migration in sorted((ROOT/'migrations/postgres').glob('*.sql')):
            db.execute(migration.read_text(),prepare=False)
        db.autocommit=False
        db.execute('SET search_path TO shopassist, public')
        for table in TABLES:
            with (data/f'{table}.csv').open(newline='',encoding='utf8') as f:
                reader=csv.DictReader(f); columns=reader.fieldnames
                sql=f"INSERT INTO {table} ({','.join(columns)}) VALUES ({','.join('%s' for _ in columns)}) ON CONFLICT DO NOTHING"
                values=[]
                for row in reader:
                    if table=='products': row['returnable']=row['returnable'].lower()=='true'
                    values.append([row[c] if row[c]!='' else None for c in columns])
                with db.cursor() as cur: cur.executemany(sql,values)
        db.execute('DELETE FROM doc_chunks')
        sql='INSERT INTO doc_chunks(document,page,section,content) VALUES(%s,%s,%s,%s)'
        for path in sorted((data/'manuals').glob('*.pdf')):
            try:
                with pymupdf.open(path) as doc:
                    for n,page in enumerate(doc,1):
                        text=page.get_text(sort=True).strip()
                        if text: db.execute(sql,(path.name,n,'Page '+str(n),text))
            except Exception as exc:
                print('PDF extraction failed:',path.name,type(exc).__name__,file=sys.stderr)
        for path in sorted((data/'policies').glob('*.md')):
            text=path.read_text(encoding='utf8')
            for section in re.split(r'(?=^## )',text,flags=re.M):
                if section.strip():
                    heading=section.splitlines()[0].strip('# ')
                    db.execute(sql,(path.name,1,heading,section.strip()))
        counts={table:db.execute(f'SELECT count(*) FROM {table}').fetchone()[0] for table in (*TABLES,'doc_chunks')}
        db.commit()
        return counts

if __name__=='__main__':
    url=os.getenv('DATABASE_URL')
    if not url: raise SystemExit('Set DATABASE_URL securely before running ingestion.')
    print(ingest_postgres(url))
