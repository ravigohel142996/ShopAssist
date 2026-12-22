import logging
from fastapi.testclient import TestClient
from app.main import app


def test_database_failure_is_safe_and_actionable(monkeypatch,caplog):
    import app.main as main
    monkeypatch.setenv('DATABASE_URL','postgresql://invalid')
    def fail(): raise RuntimeError('SENSITIVE-EXAMPLE-DO-NOT-LOG')
    monkeypatch.setattr(main,'connect',fail)
    with caplog.at_level(logging.ERROR):
        health=TestClient(app).get('/health')
        chat=TestClient(app).post('/chat',json={'message':'hello'})
    assert health.status_code==503 and health.json()['detail']=='Database unavailable'
    assert chat.status_code==503 and 'no-store' in chat.headers['cache-control']
    assert 'SENSITIVE-EXAMPLE-DO-NOT-LOG' not in caplog.text
    assert 'RuntimeError' in caplog.text
