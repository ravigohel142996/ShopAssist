"""No outside connections or credentials are used in these adapter tests."""
from unittest.mock import MagicMock

import psycopg
import pytest

from app.database import Postgres, postgres_options

REF = 'a' * 20
POOL = 'aws-1-eu-west-1.pooler.supabase.com'


@pytest.mark.parametrize('literal', ['demo@value', 'demo%40value'])
def test_supavisor_preserves_the_password_and_routes_the_project(monkeypatch, literal):
    monkeypatch.setenv('SUPABASE_POOLER_HOST', POOL)
    conn = MagicMock()
    dial = MagicMock(return_value=conn)
    monkeypatch.setattr(psycopg, 'connect', dial)
    with Postgres(f'postgresql://postgres:{literal}@db.{REF}.supabase.co:5432/postgres'):
        pass
    opts = dial.call_args.kwargs
    assert opts['password'] == 'demo@value' and opts['user'] == 'postgres.' + REF
    assert (opts['host'], opts['port'], opts['dbname']) == (POOL, 6543, 'postgres')
    assert opts['sslmode'] == 'verify-full' and opts['prepare_threshold'] is None
    import ssl
    assert ssl.create_default_context(cafile=opts['sslrootcert']).get_ca_certs()
    assert 'conninfo' not in opts
    conn.execute.assert_called_once_with('SET LOCAL search_path TO shopassist, public')
    conn.commit.assert_called_once()
    conn.close.assert_called_once()


def test_other_databases_unchanged_unless_explicitly_configured(monkeypatch):
    monkeypatch.delenv('SUPABASE_POOLER_HOST', raising=False)
    dsn = 'postgresql://localhost/shopassist_test'
    assert postgres_options(dsn) == {'conninfo': dsn}
    monkeypatch.setenv('SUPABASE_POOLER_HOST', POOL)
    with pytest.raises(RuntimeError):
        postgres_options(dsn)
    monkeypatch.setenv('SUPABASE_POOLER_HOST', POOL + '.invalid')
    with pytest.raises(RuntimeError):
        postgres_options(f'postgresql://postgres:demo@db.{REF}.supabase.co/postgres')


def test_connection_closed_when_initialization_fails(monkeypatch):
    monkeypatch.delenv('SUPABASE_POOLER_HOST', raising=False)
    conn = MagicMock()
    conn.execute.side_effect = psycopg.OperationalError()
    monkeypatch.setattr(psycopg, 'connect', MagicMock(return_value=conn))
    with pytest.raises(psycopg.OperationalError):
        Postgres('postgresql://localhost/shopassist_test')
    conn.close.assert_called_once()
