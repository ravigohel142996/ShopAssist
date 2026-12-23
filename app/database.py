"""Database connections: local SQLite and a PostgreSQL DB-API adapter."""
import os, sqlite3
from .ingest import DB

def postgres_options(dsn):
    """Use an explicitly configured Supavisor endpoint for a stored direct URI."""
    import re
    from pathlib import Path
    from urllib.parse import unquote

    pool = os.getenv('SUPABASE_POOLER_HOST', '')
    if not pool:
        return {'conninfo': dsn}

    # Only accept a Supabase host name, never an arbitrary URI or host list.
    if not re.fullmatch(r'aws-[0-9]+-[a-z0-9-]+\.pooler\.supabase\.com', pool):
        raise RuntimeError('Invalid Supabase pooler host')
    direct = re.fullmatch(
        r'postgres(?:ql)?://postgres:([^/?#\s]+)@db\.([a-z0-9]{20})\.supabase\.co'
        r'(?::5432)?/postgres(?:\?sslmode=require)?', dsn
    )
    if not direct:
        raise RuntimeError('Pooler override requires a Supabase direct database URL')
    # The final @ before the validated hostname ends the password. Pass fields
    # separately so libpq cannot mistake a literal @ for the host separator.
    try:
        password = unquote(direct[1], errors='strict')
    except UnicodeError:
        raise RuntimeError('Invalid database password encoding') from None
    return dict(user='postgres.'+direct[2], password=password, host=pool,
                port=6543, dbname='postgres', sslmode='verify-full',
                sslrootcert=str(Path(__file__).with_name('prod-ca-2021.crt')))


class Postgres:
    dialect='postgres'
    def __init__(self, dsn):
        import psycopg
        from psycopg.rows import dict_row
        self.conn=psycopg.connect(**postgres_options(dsn), row_factory=dict_row,
                                  connect_timeout=10, prepare_threshold=None)
        try:
            self.conn.execute('SET LOCAL search_path TO shopassist, public')
        except Exception:
            self.conn.close()
            raise
    def execute(self, sql, params=()):
        # Application SQL uses qmark placeholders; it contains no question-mark literals.
        return self.conn.execute(sql.replace('?', '%s'),params)
    def __enter__(self): return self
    def __exit__(self, typ, value, tb):
        try:
            if typ: self.conn.rollback()
            else: self.conn.commit()
        finally: self.conn.close()
    def close(self): self.conn.close()
    def rollback(self): self.conn.rollback()
    def commit(self): self.conn.commit()

def connect():
    dsn=os.getenv('DATABASE_URL','')
    if dsn:
        if not dsn.startswith(('postgresql://','postgres://')):
            raise RuntimeError('DATABASE_URL must be a PostgreSQL URL')
        return Postgres(dsn)
    db=sqlite3.connect(os.getenv('DATABASE_PATH',str(DB)),timeout=10)
    db.row_factory=sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    return db
