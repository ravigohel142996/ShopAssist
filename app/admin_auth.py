"""Server-only Supabase Auth for staff. No service-role key or client-side JWT storage."""
import hmac
import os
import re
from pathlib import Path

import httpx
from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from starlette.concurrency import run_in_threadpool

router = APIRouter()
COOKIE = '__Host-shopassist-staff'
HERE = Path(__file__).parent


def use_supabase():
    # A missing or partial hosted configuration must never enable the development token.
    return any(os.getenv(k) for k in ('VERCEL', 'SUPABASE_URL', 'SUPABASE_PUBLISHABLE_KEY'))


def auth_request(method, path, *, token=None, credentials=None):
    url = os.getenv('SUPABASE_URL', '').rstrip('/')
    key = os.getenv('SUPABASE_PUBLISHABLE_KEY', '')
    if not re.fullmatch(r'https://[a-z0-9]{20}\.supabase\.co', url) or not key.startswith('sb_publishable_'):
        raise HTTPException(503, 'Staff authentication unavailable')
    headers = {'apikey': key}
    if token:
        headers['Authorization'] = 'Bearer ' + token
    try:
        reply = httpx.request(method, url + '/auth/v1/' + path, headers=headers,
                              json=credentials, timeout=6.0, follow_redirects=False)
        if reply.status_code in (400, 401, 403, 422):
            raise HTTPException(401, 'Unauthorized')
        if reply.status_code == 429:
            raise HTTPException(429, 'Please try again later')
        reply.raise_for_status()
        data = reply.json() if reply.content else {}
        if not isinstance(data, dict):
            raise ValueError
        return data
    except (httpx.HTTPError, ValueError):
        raise HTTPException(503, 'Staff authentication unavailable') from None


def verify_staff(token):
    if not token or not re.fullmatch(r'[a-zA-Z0-9_.-]{1,4096}', token):
        raise HTTPException(401, 'Unauthorized')
    # Fetch the current account each time. Self-editable user_metadata is never trusted.
    user = auth_request('GET', 'user', token=token)
    metadata = user.get('app_metadata')
    if (not user.get('id') or user.get('is_anonymous') or not user.get('email_confirmed_at')
            or not isinstance(metadata, dict) or metadata.get('shopassist_admin') is not True):
        raise HTTPException(403, 'Staff access required')


def admin_auth(request: Request):
    auth = request.headers.get('authorization', '')
    if use_supabase():
        token = auth.removeprefix('Bearer ') if auth else request.cookies.get(COOKIE)
        if auth and not auth.startswith('Bearer '):
            raise HTTPException(401, 'Unauthorized')
        verify_staff(token)
        return
    key = os.getenv('ADMIN_TOKEN', '')
    if not key or not hmac.compare_digest(auth.encode(), ('Bearer ' + key).encode()):
        raise HTTPException(401, 'Unauthorized')


@router.get('/admin')
def admin_page(request: Request):
    if not use_supabase():
        return FileResponse(HERE / 'admin.html')
    try:
        admin_auth(request)
    except HTTPException as exc:
        if exc.status_code == 401:
            return RedirectResponse('/admin/login', status_code=303)
        raise
    html = (HERE / 'admin.html').read_text(encoding='utf-8')
    return HTMLResponse(html.replace('data-auth="local"', 'data-auth="supabase"'))


@router.get('/admin/login')
def login_page():
    if not use_supabase():
        return RedirectResponse('/admin', status_code=303)
    return FileResponse(HERE / 'admin_login.html')


def start_session(email, password):
    data = auth_request('POST', 'token?grant_type=password',
                        credentials={'email': email, 'password': password})
    token = data.get('access_token')
    expires = data.get('expires_in')
    if not isinstance(token, str) or not isinstance(expires, int) or expires <= 0:
        raise HTTPException(401, 'Unauthorized')
    verify_staff(token)
    response = Response(status_code=204)
    response.set_cookie(COOKIE, token, secure=True, httponly=True, samesite='strict',
                        max_age=min(expires, 3600), path='/')
    return response


@router.post('/admin/login')
async def login(request: Request):
    # Reject form submissions and avoid FastAPI echoing credential inputs on validation errors.
    if not use_supabase() or request.headers.get('content-type', '').split(';')[0] != 'application/json':
        raise HTTPException(400, 'Invalid sign-in request')
    try:
        payload = await request.json()
        email, password = payload['email'], payload['password']
        if not (isinstance(email, str) and 0 < len(email) <= 254 and
                isinstance(password, str) and 0 < len(password) <= 1024):
            raise ValueError
    except (ValueError, TypeError, KeyError):
        raise HTTPException(400, 'Invalid sign-in request') from None
    return await run_in_threadpool(start_session, email, password)


@router.post('/admin/logout')
def logout(request: Request):
    if request.headers.get('x-shopassist') != 'staff':
        raise HTTPException(403, 'Forbidden')
    token = request.cookies.get(COOKIE)
    response = Response(status_code=204)
    if token and use_supabase():
        try:
            auth_request('POST', 'logout?scope=local', token=token)
        except HTTPException as exc:
            if exc.status_code != 401:
                response.status_code = exc.status_code
    response.delete_cookie(COOKIE, path='/', secure=True, httponly=True, samesite='strict')
    return response
