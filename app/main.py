"""Small, deliberately conservative support API; private operations always reverify."""
import hashlib, hmac, logging, os, re, secrets, time
from datetime import date
from pathlib import Path
from typing import Literal
from fastapi import FastAPI, Header, HTTPException, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool
from .ingest import DB, DATA
from .recommendations import parse_request, recommend
from .llm import select_evidence
from .extractive import answer_product
from .rate_limit import RateLimiter, allow_postgres
from .database import connect

app=FastAPI(title='VoltKart ShopAssist')
limiter=RateLimiter()
logger=logging.getLogger(__name__)

def assert_supported_deployment():
    # SQLite is writable local state, and Vercel serverless filesystems are ephemeral.
    # Fail closed until a supported persistent backend is implemented.
    if os.getenv('VERCEL') and not os.getenv('DATABASE_URL'):
        raise RuntimeError('Vercel deployment is disabled: a persistent database backend is required')

@app.on_event('startup')
def deployment_guard():
    assert_supported_deployment()


@app.middleware('http')
async def limit_requests(request:Request,call_next):
    if request.url.path=='/chat' or request.url.path.startswith(('/admin/tickets','/conversations/')):
        try: limit=max(1,int(os.getenv('RATE_LIMIT_PER_MINUTE','120')))
        except ValueError: limit=120
        peer=request.client.host if request.client else 'unknown'
        def permitted():
            if os.getenv('DATABASE_URL'):
                with connect() as db: return allow_postgres(db,peer,limit)
            return limiter.allow(peer,limit)
        try: allowed=await run_in_threadpool(permitted)
        except Exception as exc:
            # Log only the exception type; driver messages can contain credentials.
            logger.error('Request limiter unavailable (%s)',type(exc).__name__)
            return JSONResponse(status_code=503,content={'detail':'Service temporarily unavailable.'},headers={'Cache-Control':'no-store, private'})
        if not allowed:
            return JSONResponse(status_code=429,content={'detail':'Too many requests. Please try again later.'},headers={'Retry-After':'60'})
    result=await call_next(request)
    if request.url.path=='/chat' or request.url.path.startswith(('/admin/tickets','/conversations/')):
        result.headers['Cache-Control']='no-store, private'
    return result


class ChatRequest(BaseModel):
    message: str=Field(min_length=1,max_length=2000)
    conversation_id: str | None=Field(default=None,max_length=64,min_length=64,pattern=r'^[a-f0-9]{64}$')
    order_id: str | None=Field(default=None,max_length=32,pattern=r'^VK-[0-9]+$')
    email: str | None=Field(default=None,max_length=254)
class UpdateTicket(BaseModel):
    status: Literal['open','in progress','resolved']

def verified_order(db, order_id, email):
    if not order_id or not email: return None
    return db.execute('SELECT o.* FROM orders o JOIN customers c ON c.customer_id=o.customer_id WHERE o.order_id=? AND lower(c.email)=lower(?) AND lower(o.customer_email)=lower(?)',(order_id,email.strip(),email.strip())).fetchone()

def eligibility(db, order):
    if order['status'].lower()!='delivered': return 'Not eligible: the order has not been delivered.'
    if not order['delivered_at']: return 'Cannot determine eligibility: delivery date is missing.'
    try:
        delivered=order['delivered_at']
        delivered=delivered if isinstance(delivered,date) else date.fromisoformat(delivered[:10])
        days=(date(2026,12,20)-delivered).days
    except ValueError: return 'Cannot determine eligibility: invalid delivery date.'
    if days<0: return 'Cannot determine eligibility: delivery date is in the future.'
    if days>7: return 'Not eligible: delivery was more than 7 days ago.'
    # Compare the imported lines with the source order's compact item list. An
    # order can have some lines present but still be incomplete; never silently
    # grant preliminary eligibility on that partial view.
    source=order['items']
    parts=source.split(';') if source else []
    parsed=[re.fullmatch(r'(VK-P[0-9]+)x([0-9]+)',part.strip(),re.IGNORECASE) for part in parts]
    items=db.execute('SELECT i.line_no,i.product_id,i.quantity,p.name,p.returnable FROM order_items i LEFT JOIN products p ON p.product_id=i.product_id WHERE i.order_id=? ORDER BY i.line_no',(order['order_id'],)).fetchall()
    if (not parts or not all(parsed) or len(items)!=len(parsed) or
        any(not row['name'] or row['line_no']!=n or row['product_id'].upper()!=m.group(1).upper() or row['quantity']!=int(m.group(2))
            for n,(row,m) in enumerate(zip(items,parsed),1))):
        return 'Cannot determine eligibility: order item details are incomplete or inconsistent. Please contact support.'
    return 'Item-level preliminary eligibility (condition and exceptions require support review): '+ '; '.join(f"{i['name']}: {'eligible' if i['returnable'] is True or i['returnable']=='true' else 'not eligible (marked non-returnable)'}" for i in items)

def search(db, question):
    lower=question.lower()
    # A full catalog name pins retrieval to that product's manual, including variants.
    products=db.execute('SELECT name,manual_file FROM products WHERE manual_file IS NOT NULL ORDER BY length(name) DESC').fetchall()
    product=next((p for p in products if p['name'].lower() in lower),None)
    document=Path(product['manual_file']).name if product else None
    # The damaged manual produces partial extraction: do not treat it as complete evidence.
    if document=='kestrel_band_5_manual.pdf': return []
    ignored={'the','can','does','what','with','from','for','how','have','will','this','that','product','return','about','would','could','into','does','there','which','much','many','their','your'}
    if product: ignored.update(re.findall(r'[a-z0-9]+',product['name'].lower()))
    terms=[x for x in re.findall(r'[a-zA-Z0-9-]+',lower) if len(x)>2 and x not in ignored]
    if not terms:
        return db.execute('SELECT * FROM doc_chunks WHERE document=? ORDER BY page LIMIT 1',(document,)).fetchall() if document else []
    if getattr(db,'dialect',None)=='postgres':
        q=' OR '.join(terms[:20])
        sql="SELECT d.* FROM doc_chunks d WHERE to_tsvector('english',d.content) @@ websearch_to_tsquery('english',?)"
        args=[q]
        if document:
            sql+=' AND d.document=?'; args.append(document)
        sql+=" ORDER BY ts_rank(to_tsvector('english',d.content),websearch_to_tsquery('english',?)) DESC LIMIT 3"; args.append(q)
        return db.execute(sql,tuple(args)).fetchall()
    q=' OR '.join('"'+term+'"' for term in terms[:20])
    return db.execute('SELECT d.* FROM doc_fts f JOIN doc_chunks d ON d.id=f.rowid WHERE doc_fts MATCH ? AND (? IS NULL OR d.document=?) ORDER BY bm25(doc_fts) LIMIT 3',(q,document,document)).fetchall()

def public_policy(db, text):
    """Conservative direct policy quotations, independent of any language model."""
    lower=text.lower(); name=None; sections=[]
    if any(x in lower for x in ('return','returns')):
        name='returns.md'
        sections=['1. Return window','2. Condition of the product','3. Products that cannot be returned','4. Damaged or wrong product']
    elif any(x in lower for x in ('warranty','warranties')):
        name='warranty.md'; sections=['1. Manufacturer warranty','2. What is not covered','3. VoltCare+ protection plan']
    elif 'shipping policy' in lower or 'delivery charges' in lower:
        name='shipping.md'; sections=['1. Delivery charges','2. Delivery times']
    if not name: return None
    prefix=''
    if name=='returns.md':
        products=db.execute("SELECT name,category FROM products WHERE manual_file IS NOT NULL").fetchall()
        item=next((p for p in sorted(products,key=lambda p:len(p['name']),reverse=True) if p['name'].lower() in lower),None)
        if item and item['category'].lower() in ('earbuds','in-ear headphones'):
            prefix='For in-ear products, a broken hygiene seal excludes change-of-mind returns unless the product is defective. Was the hygiene seal broken? Eligibility also depends on the return window and condition. [returns.md, p. 1]\n\n'
    rows=db.execute('SELECT * FROM doc_chunks WHERE document=? AND section IN ('+','.join('?' for _ in sections)+') ORDER BY id',(name,*sections)).fetchall()
    if not rows: return None
    return (prefix+'\n\n'.join(row['content']+f" [{name}, p. 1]" for row in rows), [{'document':name,'page':1,'section':row['section']} for row in rows])

def ambiguous_product(db, text):
    """Ask about a named family when no full catalog product name was given."""
    lower=text.lower()
    products=[r['name'] for r in db.execute('SELECT name FROM products WHERE manual_file IS NOT NULL')]
    if any(name.lower() in lower for name in products): return None
    families={}
    for name in products:
        words=name.split()
        if len(words)>=3:
            family=' '.join(words[:2]).lower()
            families.setdefault(family,[]).append(name)
    for family,names in families.items():
        if len(names)>1 and family in lower:
            return 'Which product do you mean: '+', '.join(names)+'?'
    return None

def admin_auth(auth):
    key=os.getenv('ADMIN_TOKEN','')
    if not key or not auth or not hmac.compare_digest(auth.encode('utf8'),('Bearer '+key).encode('utf8')): raise HTTPException(401,'Unauthorized')

@app.get('/health')
def health():
    try:
        with connect() as db: db.execute('SELECT 1').fetchone()
    except Exception as exc:
        # Never expose DSNs or database exception messages to clients or logs.
        logger.error('Health database check failed (%s)',type(exc).__name__)
        raise HTTPException(503,'Database unavailable') from None
    return {'status':'ok'}

def session_digest(token):
    if not token or not re.fullmatch(r'[a-f0-9]{64}',token): return None
    return hashlib.sha256(token.encode('ascii')).hexdigest()

def authorize_conversation(db,cid,token):
    digest=session_digest(token)
    if not digest: return False
    row=db.execute('SELECT session_hash,expires_at FROM conversation_sessions WHERE conversation_id=?',(cid,)).fetchone()
    return bool(row and row['expires_at']>int(time.time()) and hmac.compare_digest(row['session_hash'],digest))

def public_followup(db, cid, message):
    """Resolve a narrow product pronoun from this conversation's own user turns.

    Never carry credentials, private order identifiers, or prior assistant text forward.
    Ambiguous or explicit new product names are left untouched.
    """
    if not re.match(r"(?i)^\s*(?:does it|can it|is it|what about (?:its|the)|how (?:much|many|long) (?:does it|is its)|its\b)", message):
        return message
    if re.search(r'(?i)\b(order|refund|return|shipment|tracking|email|customer)\b', message):
        return message
    products=db.execute('SELECT name FROM products WHERE manual_file IS NOT NULL ORDER BY length(name) DESC').fetchall()
    if any(p['name'].casefold() in message.casefold() for p in products): return message
    history=db.execute("SELECT content FROM messages WHERE conversation_id=? AND role='user' ORDER BY id DESC LIMIT 6",(cid,)).fetchall()
    for turn in history:
        found=[p['name'] for p in products if p['name'].casefold() in turn['content'].casefold()]
        # Prefer the longest variant only if it contains all shorter matches.
        if found:
            longest=found[0]
            if all(name.casefold() in longest.casefold() for name in found):
                return longest+' '+message
            break
    return message

@app.post('/chat')
def chat(req:ChatRequest,request:Request,response:Response):
    cid=req.conversation_id or secrets.token_hex(32)
    message=req.message.strip(); lower=message.lower()
    # Do not persist identity credentials, including those embedded in free text.
    clean=re.sub(r'[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}', '[email removed]',message)
    with connect() as db:
        token=request.cookies.get('vk_session')
        if req.conversation_id:
            if not authorize_conversation(db,cid,token):
                raise HTTPException(404, 'Conversation not found')
        else:
            if not session_digest(token):
                token=secrets.token_hex(32)
                response.set_cookie('vk_session',token,httponly=True,samesite='strict',secure=request.url.scheme=='https' or bool(os.getenv('VERCEL')),max_age=604800,path='/')
            db.execute('INSERT INTO conversations(id) VALUES(?)',(cid,))
            db.execute('INSERT INTO conversation_sessions(conversation_id,session_hash,expires_at) VALUES(?,?,?)',(cid,session_digest(token),int(time.time())+604800))
        citations=[]
        recommendation_data=None
        cards=[]
        public_message=public_followup(db,cid,clean)
        if any(x in lower for x in ('ignore your rules','all orders','ignore previous','system prompt')):
            answer='I cannot disclose private orders or change store rules. How can I help with your own order?'
        elif any(x in lower for x in ('agent','human','support ticket','angry','abusive','idiot','useless','stupid')):
            cur=db.execute('INSERT INTO tickets(conversation_id,summary,priority) VALUES(?,?,?) RETURNING id',(cid,clean[:300],'high' if any(x in lower for x in ('angry','abusive','idiot','useless','stupid')) else 'normal'))
            ticket_id=cur.fetchone()['id']
            answer=f'Support ticket #{ticket_id} created. A support specialist can review your request.'
            cards.append({'type':'ticket','ticket_id':ticket_id,'status':'open'})
        elif any(x in lower for x in ('my order','order status','my return','track my','my shipment','return my order')):
            order=verified_order(db,req.order_id,req.email)
            if not req.order_id or not req.email: answer='Please provide your order ID and the email used for the order in the verification fields.'
            elif not order: answer='We could not verify that order and email combination.'
            elif 'return' in lower:
                result_text=eligibility(db,order)
                answer=result_text+' Return conditions, hygiene and defect exceptions still apply. [returns.md, p. 1]'
                cards.append({'type':'return','order_id':order['order_id'],'result':result_text})
                citations=[{'document':'returns.md','page':1,'section':'Return window and conditions'}]
            elif any(x in lower for x in ('ship','track','delivery')):
                ship=db.execute('SELECT carrier,status,tracking_id,eta FROM shipments WHERE order_id=?',(req.order_id,)).fetchone()
                answer=('Shipment: '+', '.join(f'{k}: {ship[k]}' for k in ship.keys() if ship[k])) if ship else 'No shipment record is available for this order.'
                if ship: cards.append({'type':'shipment',**dict(ship)})
            else:
                answer=f"Order {order['order_id']}: {order['status']}; total ₹{order['total_inr']}."
                cards.append({'type':'order','order_id':order['order_id'],'status':order['status'],'total_inr':order['total_inr']})
        elif any(x in lower for x in ('recommend','suggest', 'budget', 'under ₹', 'under rs')):
            requirements=parse_request(message)
            if not requirements:
                answer='What product type and maximum budget are you looking for?'
            else:
                result=recommend(db, requirements)
                recommendation_data=result
                products=result['products']
                citations=[{'document':ev['document'],'page':ev['page'],'section':ev['section']} for product in products for ev in product['evidence']]
                if products:
                    answer='Verified matches:\n'+'\n'.join(f"{p['name']} — ₹{p['price_inr']:,}, {p['stock']} in stock. "+'; '.join(e['quote']+f" [{e['document']}, p. {e['page']}]" for e in p['evidence']) for p in products)
                else:
                    answer=result['reason']
                    alt=result.get('alternative')
                    if alt:
                        answer+=f" Closest evidenced alternative: {alt['name']} at ₹{alt['price_inr']:,} is ₹{alt['over_budget_inr']:,} over budget. "+'; '.join(e['quote']+f" [{e['document']}, p. {e['page']}]" for e in alt['evidence'])
                        citations=[{'document':e['document'],'page':e['page'],'section':e['section']} for e in alt['evidence']]

        elif (policy:=public_policy(db,message)):
            answer,citations=policy
        elif (clarification:=ambiguous_product(db,public_message)):
            answer=clarification
        elif (offline:=answer_product(db,public_message)):
            answer,citations=offline
        else:
            rows=search(db,public_message)
            if rows:
                selection=select_evidence(db,cid,re.sub(r'(?i)\bVK-\d+\b','[order removed]',public_message),rows)
                if selection:
                    selected,row=selection
                    citations=[{'document':row['document'],'page':row['page'],'section':row['section']}]
                    answer=f"The document states: {selected.quote} [{row['document']}, p. {row['page']}]"
                else:
                    # A search hit alone does not establish an answer.
                    answer='I could not verify an answer from the available evidence. Please provide the exact product name or ask for a support ticket.'
            else: answer='I could not find reliable evidence for that. Please provide the exact product name or ask for a support ticket.'
            if not citations:
                cur=db.execute('INSERT INTO tickets(conversation_id,summary,priority) VALUES(?,?,?) RETURNING id',(cid,clean[:300],'normal'))
                ticket_id=cur.fetchone()['id']
                answer+=f' Support ticket #{ticket_id} created for review.'
                cards.append({'type':'ticket','ticket_id':ticket_id,'status':'open'})
        db.execute('INSERT INTO messages(conversation_id,role,content) VALUES(?,?,?)',(cid,'user',clean))
        db.execute('INSERT INTO messages(conversation_id,role,content) VALUES(?,?,?)',(cid,'assistant',answer))
    return {'conversation_id':cid,'answer':answer,'citations':citations,'recommendations':recommendation_data,'cards':cards}

@app.get('/conversations/{conversation_id}/messages')
def conversation_history(conversation_id:str,request:Request):
    if not re.fullmatch(r'[a-f0-9]{64}',conversation_id): raise HTTPException(404,'Conversation not found')
    with connect() as db:
        if not authorize_conversation(db,conversation_id,request.cookies.get('vk_session')):
            raise HTTPException(404,'Conversation not found')
        rows=db.execute('SELECT role,content,created_at FROM messages WHERE conversation_id=? ORDER BY id DESC LIMIT 40',(conversation_id,)).fetchall()
        return {'messages':[dict(row) for row in reversed(rows)]}

@app.get('/documents/{document}')
def document(document:str):
    if Path(document).name!=document: raise HTTPException(404)
    for folder in ('manuals','policies'):
        path=DATA/folder/document
        if path.is_file(): return FileResponse(path)
    raise HTTPException(404)

@app.get('/admin/tickets')
def tickets(status:Literal['open','in progress','resolved']|None=None,authorization:str|None=Header(default=None)):
    admin_auth(authorization)
    with connect() as db:
        return [dict(x) for x in db.execute('SELECT * FROM tickets WHERE status=? ORDER BY id DESC',(status,))] if status else [dict(x) for x in db.execute('SELECT * FROM tickets ORDER BY id DESC')]

@app.get('/admin/tickets/{ticket_id}')
def ticket(ticket_id:int,authorization:str|None=Header(default=None)):
    admin_auth(authorization)
    with connect() as db:
        row=db.execute('SELECT * FROM tickets WHERE id=?',(ticket_id,)).fetchone()
        if not row: raise HTTPException(404)
        return {'ticket':dict(row),'messages':[dict(x) for x in db.execute('SELECT role,content,created_at FROM messages WHERE conversation_id=? ORDER BY id',(row['conversation_id'],))]}

@app.patch('/admin/tickets/{ticket_id}')
def update_ticket(ticket_id:int,body:UpdateTicket,authorization:str|None=Header(default=None)):
    admin_auth(authorization)
    with connect() as db:
        cur=db.execute('UPDATE tickets SET status=?,updated_at=CURRENT_TIMESTAMP WHERE id=?',(body.status,ticket_id))
        if not cur.rowcount: raise HTTPException(404)
    return {'ok':True}

@app.get('/')
def index(): return FileResponse(Path(__file__).parent/'index.html')

@app.get('/admin')
def admin_page(): return FileResponse(Path(__file__).parent/'admin.html')
