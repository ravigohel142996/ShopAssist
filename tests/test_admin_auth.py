import httpx
import pytest
from fastapi.testclient import TestClient

from app.admin_auth import COOKIE
from app.main import app
from tests.test_core import client


@pytest.fixture
def hosted(client, monkeypatch):
    monkeypatch.setenv('SUPABASE_URL', 'https://' + 'a'*20 + '.supabase.co')
    monkeypatch.setenv('SUPABASE_PUBLISHABLE_KEY', 'sb_publishable_fixture')
    return TestClient(app, base_url='https://testserver', follow_redirects=False)


def mock_auth(monkeypatch, user):
    def request(method, url, **kw):
        assert kw['headers']['apikey']=='sb_publishable_fixture'
        assert not kw['follow_redirects']
        req=httpx.Request(method, url)
        if url.endswith('/token?grant_type=password'):
            return httpx.Response(200, request=req, json={'access_token':'fixture.jwt.only','expires_in':300})
        assert kw['headers']['Authorization']=='Bearer fixture.jwt.only'
        if url.endswith('/logout?scope=local'):
            return httpx.Response(204, request=req)
        assert method=='GET' and url.endswith('/user')
        return httpx.Response(200, request=req, json=user)
    monkeypatch.setattr('app.admin_auth.httpx.request', request)


def test_staff_routes_require_identity(hosted):
    r=hosted.get('/admin')
    assert r.status_code==303 and r.headers['location']=='/admin/login'
    assert 'no-store' in r.headers['cache-control']
    assert hosted.get('/admin/login').status_code==200
    assert hosted.get('/admin/tickets').status_code==401
    assert hosted.get('/admin/tickets/1').status_code==401
    assert hosted.patch('/admin/tickets/1',json={'status':'resolved'}).status_code==401
    assert hosted.get('/').status_code==200
    assert hosted.post('/chat',json={'message':'my order'}).status_code==200


def test_staff_login_cookie_recheck_and_signout(hosted, monkeypatch):
    user={'id':'staff','email_confirmed_at':'2026-12-01','app_metadata':{'shopassist_admin':True}}
    mock_auth(monkeypatch, user)
    r=hosted.post('/admin/login',json={'email':'staff@example.com','password':'fixture-only'})
    assert r.status_code==204 and not r.content
    cookie=r.headers['set-cookie'].lower()
    assert all(x in cookie for x in ('httponly','samesite=strict','secure','max-age=300','path=/'))
    assert 'fixture.jwt' not in hosted.get('/admin').text
    assert hosted.get('/admin/tickets').status_code==200
    user['app_metadata'].clear()
    assert hosted.get('/admin/tickets').status_code==403
    assert hosted.post('/admin/logout').status_code==403
    assert hosted.post('/admin/logout',headers={'X-ShopAssist':'staff'}).status_code==204
    assert COOKIE not in hosted.cookies and hosted.get('/admin/tickets').status_code==401


@pytest.mark.parametrize('extra',[
    {'user_metadata':{'shopassist_admin':True}},
    {'app_metadata':{'shopassist_admin':'true'}},
    {'app_metadata':{'shopassist_admin':True},'is_anonymous':True},
    {'app_metadata':{'shopassist_admin':True},'email_confirmed_at':None}
])
def test_cannot_self_authorize(hosted, monkeypatch, extra):
    mock_auth(monkeypatch,{'id':'customer','email_confirmed_at':'2026-12-01',**extra})
    r=hosted.post('/admin/login',json={'email':'user@example.com','password':'fixture-only'})
    assert r.status_code==403 and COOKIE not in hosted.cookies
    assert hosted.get('/admin/tickets',headers={'Authorization':'Bearer fixture.jwt.only'}).status_code==403


def test_fail_closed_no_development_token_or_credential_echo(hosted, monkeypatch, caplog):
    monkeypatch.delenv('SUPABASE_PUBLISHABLE_KEY')
    r=hosted.get('/admin/tickets',headers={'Authorization':'Bearer test-secret'})
    assert r.status_code==503
    for data in ({'password':'fixture-only'}, {'password':['fixture-only'],'email':'bad'}):
        r=hosted.post('/admin/login',json=data)
        assert r.status_code==400 and 'fixture-only' not in r.text + caplog.text


def test_auth_service_timeout_is_redacted(hosted,monkeypatch,caplog):
    def timeout(*args,**kwargs):
        raise httpx.ReadTimeout('private-failure')
    monkeypatch.setattr('app.admin_auth.httpx.request',timeout)
    r=hosted.post('/admin/login',json={'email':'staff@example.com','password':'fixture-only'})
    assert r.status_code==503 and 'private-failure' not in r.text + caplog.text
