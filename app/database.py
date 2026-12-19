"""Database connections: local SQLite and a PostgreSQL DB-API adapter."""
import os, sqlite3
from .ingest import DB

class Postgres:
    dialect='postgres'
    def __init__(self, dsn):
        import psycopg
        from psycopg.rows import dict_row
        self.conn=psycopg.connect(dsn, row_factory=dict_row, connect_timeout=10, prepare_threshold=None)
        self.conn.execute('SET search_path TO shopassist, public')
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
