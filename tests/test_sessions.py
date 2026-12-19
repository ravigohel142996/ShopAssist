from fastapi.testclient import TestClient
from tests.test_core import client
from app.main import app, connect

def test_conversation_requires_independent_session_cookie(client):
    result=client.post('/chat',json={'message':'my order','order_id':'VK-100001','email':'ishaan.agarwal@example.com'}).json()
    cid=result['conversation_id']
    assert client.get(f'/conversations/{cid}/messages').status_code==200
    attacker=TestClient(app)
    assert attacker.get(f'/conversations/{cid}/messages').status_code==404
    assert attacker.post('/chat',json={'message':'my order','conversation_id':cid}).status_code==404
    attacker.post('/chat',json={'message':'hello'})
    assert attacker.get(f'/conversations/{cid}/messages').status_code==404
    db=connect(); row=db.execute('SELECT session_hash FROM conversation_sessions WHERE conversation_id=?',(cid,)).fetchone(); db.close()
    assert row['session_hash'] != client.cookies.get('vk_session')

def test_expired_session_cannot_read_or_continue(client):
    cid=client.post('/chat',json={'message':'hello'}).json()['conversation_id']
    with connect() as db: db.execute('UPDATE conversation_sessions SET expires_at=0 WHERE conversation_id=?',(cid,))
    assert client.get(f'/conversations/{cid}/messages').status_code==404
    assert client.post('/chat',json={'message':'hello','conversation_id':cid}).status_code==404
