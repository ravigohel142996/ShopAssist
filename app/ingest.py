"""Import the supplied fictional dataset. Rebuild the public document index atomically."""
import csv, re, sqlite3, sys
from pathlib import Path
import pymupdf
ROOT=Path(__file__).resolve().parent.parent
DATA=ROOT/'data/voltkart_sample_data'
DB=ROOT/'shopassist.db'
TABLES=('products','customers','orders','order_items','shipments')

def ingest(db=DB, data=DATA):
    db=sqlite3.connect(db)
    db.executescript((ROOT/'schema.sql').read_text())
    with db:
        for table in TABLES:
            with (data/f'{table}.csv').open(newline='',encoding='utf8') as f:
                reader=csv.DictReader(f); columns=reader.fieldnames
                sql=f"INSERT OR IGNORE INTO {table} ({','.join(columns)}) VALUES ({','.join('?' for _ in columns)})"
                db.executemany(sql,([r[c] or None for c in columns] for r in reader))
        db.execute('DELETE FROM doc_chunks')
        for path in sorted((data/'manuals').glob('*.pdf')):
            try:
                with pymupdf.open(path) as doc:
                    for n,page in enumerate(doc,1):
                        text=page.get_text(sort=True).strip()
                        if text:
                            # Keep each page intact, preserving table row/column text as extracted.
                            db.execute('INSERT INTO doc_chunks(document,page,section,content) VALUES(?,?,?,?)',(path.name,n,'Page '+str(n),text))
            except Exception as exc:
                print('PDF extraction failed:',path.name,type(exc).__name__,file=sys.stderr)
        for path in sorted((data/'policies').glob('*.md')):
            text=path.read_text(encoding='utf8')
            for section in re.split(r'(?=^## )',text,flags=re.M):
                if section.strip():
                    heading=section.splitlines()[0].strip('# ')
                    db.execute('INSERT INTO doc_chunks(document,page,section,content) VALUES(?,?,?,?)',(path.name,1,heading,section.strip()))
        db.execute("INSERT INTO doc_fts(doc_fts) VALUES('rebuild')")
    counts={t:db.execute(f'SELECT count(*) FROM {t}').fetchone()[0] for t in (*TABLES,'doc_chunks')}
    db.close(); return counts
if __name__=='__main__': print(ingest())
