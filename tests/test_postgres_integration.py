"""Opt-in: run only against a dedicated disposable PostgreSQL database."""
import os
import pytest
from fastapi.testclient import TestClient
from app.main import app, connect, search

@pytest.fixture
def pg(monkeypatch):
    url=os.getenv('TEST_DATABASE_URL')
    if not url: pytest.skip('TEST_DATABASE_URL not configured')
    monkeypatch.setenv('DATABASE_URL',url); monkeypatch.setenv('ADMIN_TOKEN','test-only')
    return TestClient(app)

def test_postgres_chat_search_admin_and_isolation(pg):
    with connect() as db:
        assert len(search(db,'My Voltra ProStation shows error E-087'))>0
        order=db.execute("SELECT order_id,customer_email FROM orders WHERE status='delivered' LIMIT 1").fetchone()
    response=pg.post('/chat',json={'message':'my order','order_id':order['order_id'],'email':order['customer_email']})
    assert response.status_code==200 and order['order_id'] in response.json()['answer']
    cid=response.json()['conversation_id']
    assert TestClient(app).get(f'/conversations/{cid}/messages').status_code==404
    assert pg.get(f'/conversations/{cid}/messages').status_code==200
    t=pg.post('/chat',json={'message':'I need a human support ticket'}); assert t.status_code==200
    assert pg.get('/admin/tickets').status_code==401
    headers={'Authorization':'Bearer test-only'}
    tickets=pg.get('/admin/tickets',headers=headers).json(); ticket=tickets[0]['id']
    assert pg.patch(f'/admin/tickets/{ticket}',headers=headers,json={'status':'resolved'}).status_code==200
    assert pg.get(f'/admin/tickets/{ticket}',headers=headers).status_code==200

def test_postgres_limiter_shared_across_connections(pg):
    from app.rate_limit import allow_postgres
    from secrets import token_hex
    peer=token_hex(16)
    with connect() as db:
        assert allow_postgres(db,peer,2,now=120)
    with connect() as db:
        assert allow_postgres(db,peer,2,now=121)
    with connect() as db:
        assert not allow_postgres(db,peer,2,now=122)
    with connect() as db:
        assert allow_postgres(db,peer,2,now=180)

def test_postgres_unanswered_escalates_and_followup_stays_scoped(pg):
    first=pg.post('/chat',json={'message':'Does the Voltra AeroBook 14 support two external monitors?'}).json()
    follow=pg.post('/chat',json={'conversation_id':first['conversation_id'],'message':'Does it support two monitors?'}).json()
    assert 'voltra_aerobook_14_manual.pdf' in follow['answer']
    unknown=pg.post('/chat',json={'message':'Explain quantum gravity'}).json()
    assert unknown['cards'][0]['type']=='ticket'

def test_exported_sql_is_idempotent_on_postgres(pg,tmp_path):
    from scripts.export_import_sql import export
    import psycopg
    path=tmp_path/'import.sql'; expected=export(path)
    with psycopg.connect(os.environ['TEST_DATABASE_URL'],autocommit=True,prepare_threshold=None) as db:
        for _ in range(2):
            db.execute(path.read_text(encoding='utf8'),prepare=False)
            rows=db.execute("SELECT (SELECT count(*) FROM shopassist.products), (SELECT count(*) FROM shopassist.customers), (SELECT count(*) FROM shopassist.orders), (SELECT count(*) FROM shopassist.order_items), (SELECT count(*) FROM shopassist.shipments), (SELECT count(*) FROM shopassist.doc_chunks)").fetchone()
            assert rows==tuple(expected[k] for k in ('products','customers','orders','order_items','shipments','doc_chunks'))

def test_postgres_partial_order_fails_closed(pg):
    from app.main import eligibility
    with connect() as db:
        order=dict(db.execute("SELECT * FROM orders WHERE order_id IN (SELECT order_id FROM order_items GROUP BY order_id HAVING count(*)>1) LIMIT 1").fetchone())
        order['status']='delivered'; order['delivered_at']='2026-12-19'
        assert 'preliminary' in eligibility(db,order).lower()
        db.execute('DELETE FROM order_items WHERE order_id=? AND line_no=1',(order['order_id'],))
        assert 'cannot determine' in eligibility(db,order).lower()
        db.rollback()
