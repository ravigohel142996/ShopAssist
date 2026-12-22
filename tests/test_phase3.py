from tests.test_core import client
from app.main import connect
from app.extractive import answer_product

def test_extracts_generic_specs_without_variant_mixing(client):
    db=connect()
    a,c=answer_product(db,'How many external displays can the Kestrel Forge 16 connect?')
    assert 'display' in a.lower() and all(x['document']=='kestrel_forge_16_manual.pdf' for x in c)
    a,c=answer_product(db,'Can the Voltra AeroBook 14 Lite connect external monitors?')
    assert '1 external display' in a and c[0]['page']==1
    db.close()

def test_cross_page_error_and_unspecified_spec(client):
    db=connect()
    a,c=answer_product(db,'What does Voltra ProStation E-087 mean?')
    assert '100 °C' in a and {v['page'] for v in c}=={28,29}
    a,c=answer_product(db,'What is the video playback battery life in hours for Nimbus Phone 9?')
    assert 'do not state' in a and c[0]['page']==1
    db.close()

def test_box_list_conflict_is_disclosed(client):
    res=client.post('/chat',json={'message':'Is a charger in the box of the Nimbus Phone 9?'}).json()
    assert 'may be inconsistent' in res['answer']
    assert len(res['citations'])==2

def test_return_seal_follow_up(client):
    res=client.post('/chat',json={'message':'Can I return opened Auron Buds Air 2?' }).json()
    assert 'hygiene seal' in res['answer'] and '?' in res['answer']

def test_numerical_refresh_constraint_and_stock(client):
    from app.recommendations import parse_request,recommend
    db=connect()
    req=parse_request('Suggest a monitor under ₹30000 with at least 144 Hz')
    assert req.min_refresh_hz==144 and 'unsupported' not in req.features
    products=recommend(db,req)['products']
    assert products and all(x['price_inr']<=30000 and x['stock']>0 for x in products)
    req=parse_request('Suggest a monitor under ₹30000 with at least 240 Hz')
    assert not recommend(db,req)['products']
    db.close()

def test_local_rate_limiter(client,monkeypatch):
    from app.main import limiter
    limiter.buckets.clear(); monkeypatch.setenv('RATE_LIMIT_PER_MINUTE','2')
    assert client.post('/chat',json={'message':'hello'}).status_code==200
    assert client.post('/chat',json={'message':'hello'}).status_code==200
    assert client.post('/chat',json={'message':'hello'}).status_code==429
    limiter.buckets.clear()

def test_conversation_and_order_reverification(client):
    first=client.post('/chat',json={'message':'my order','order_id':'VK-100001','email':'ishaan.agarwal@example.com'}).json()
    assert 'VK-100001' in first['answer']
    second=client.post('/chat',json={'message':'my order','conversation_id':first['conversation_id'],'order_id':'VK-100001','email':'wrong@example.com'}).json()
    assert 'could not verify' in second['answer'].lower() and '₹' not in second['answer']
    assert client.get('/admin/tickets').status_code==401

def test_vercel_sqlite_fails_closed(monkeypatch):
    import pytest
    from app.main import assert_supported_deployment
    monkeypatch.setenv('VERCEL','1')
    with pytest.raises(RuntimeError,match='persistent database'):
        assert_supported_deployment()

def test_gemini_compatible_endpoint_payload(client,monkeypatch):
    from app.llm import select_evidence
    db=connect(); db.execute("INSERT INTO conversations(id) VALUES('testgemini')")
    row=db.execute("SELECT * FROM doc_chunks WHERE document='returns.md' AND section='1. Return window'").fetchone()
    captured={}
    class Reply:
        def raise_for_status(self): pass
        def json(self): return {'model':'fake','usage':{},'choices':[{'message':{'tool_calls':[{'function':{'name':'select_evidence','arguments':'{"index":0,"quote":"You can return most products within **7 days of delivery**."}'}}]}}]}
    def fake_post(url,**kwargs): captured.update(url=url,kwargs=kwargs); return Reply()
    monkeypatch.setenv('LLM_API_KEY','test-only')
    monkeypatch.setenv('LLM_BASE_URL','https://generativelanguage.googleapis.com/v1beta/openai/')
    monkeypatch.setenv('LLM_MODEL','gemini-2.5-flash')
    monkeypatch.setattr('app.llm.httpx.post',fake_post)
    assert select_evidence(db,'testgemini','returns',[row])
    assert captured['url'].endswith('/v1beta/openai/chat/completions') and captured['kwargs']['json']['model']=='gemini-2.5-flash'
    db.rollback(); db.close()
