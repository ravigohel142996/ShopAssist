from fastapi.testclient import TestClient
from tests.test_core import client
from app.main import app

def test_unanswered_request_creates_ticket(client):
    r=client.post('/chat',json={'message':'Explain quantum gravity'})
    assert r.status_code==200 and 'could not' in r.json()['answer'].lower()
    assert r.json()['cards'][0]['type']=='ticket'
    tid=r.json()['cards'][0]['ticket_id']
    assert client.get(f'/admin/tickets/{tid}',headers={'Authorization':'Bearer test-secret'}).status_code==200

def test_public_product_followup_is_scoped_to_conversation(client):
    first=client.post('/chat',json={'message':'Does the Voltra AeroBook 14 support two external monitors?'}).json()
    r=client.post('/chat',json={'conversation_id':first['conversation_id'],'message':'Does it support two monitors?'}).json()
    assert 'voltra_aerobook_14_manual.pdf' in r['answer']
    other=client.post('/chat',json={'message':'Does it support two monitors?'}).json()
    assert 'voltra_aerobook_14_manual.pdf' not in other['answer']
    outsider=TestClient(app)
    assert outsider.post('/chat',json={'conversation_id':first['conversation_id'],'message':'Does it support two monitors?'}).status_code==404

def test_private_responses_have_no_store(client):
    r=client.post('/chat',json={'message':'my order'})
    assert 'no-store' in r.headers['cache-control']
    r=client.get('/conversations/'+r.json()['conversation_id']+'/messages')
    assert 'no-store' in r.headers['cache-control']
    assert 'no-store' in client.get('/admin/tickets',headers={'Authorization':'Bearer test-secret'}).headers['cache-control']

def test_order_identifiers_are_not_sent_to_provider(client,monkeypatch):
    import app.main as main
    captured=[]
    def fake(db,cid,question,rows):
        captured.append(question)
        return None
    monkeypatch.setattr(main,'select_evidence',fake)
    monkeypatch.setattr(main,'search',lambda db,question: [{'content':'example public source'}])
    r=client.post('/chat',json={'message':'Is the Voltra AeroBook 14 compatible with some unusual accessory VK-100001?'})
    assert r.status_code==200 and captured and 'VK-100001' not in captured[0]
