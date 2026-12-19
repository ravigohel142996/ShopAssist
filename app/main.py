"""Small, deliberately conservative support API; private operations always reverify."""
import hmac, os, re, sqlite3, uuid
from datetime import date
from pathlib import Path
from typing import Literal
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from .ingest import DB, DATA

app=FastAPI(title='VoltKart ShopAssist')

def connect():
    db=sqlite3.connect(os.getenv('DATABASE_PATH',str(DB)),timeout=10)
    db.row_factory=sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    return db

class ChatRequest(BaseModel):
    message: str=Field(min_length=1,max_length=2000)
    conversation_id: str | None=Field(default=None,max_length=64,pattern=r'^[a-f0-9-]+$')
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
    try: days=(date(2026,12,20)-date.fromisoformat(order['delivered_at'][:10])).days
    except ValueError: return 'Cannot determine eligibility: invalid delivery date.'
    if days<0: return 'Cannot determine eligibility: delivery date is in the future.'
    if days>7: return 'Not eligible: delivery was more than 7 days ago.'
    items=db.execute('SELECT p.name,p.returnable FROM order_items i JOIN products p ON p.product_id=i.product_id WHERE i.order_id=?',(order['order_id'],)).fetchall()
    if not items: return 'Cannot determine eligibility: order items are missing.'
    return 'Item-level preliminary eligibility (condition and exceptions require support review): '+ '; '.join(f"{i['name']}: {'eligible' if i['returnable']=='true' else 'not eligible (marked non-returnable)'}" for i in items)

def search(db, question):
    terms=[x for x in re.findall(r'[a-zA-Z0-9-]+',question.lower()) if len(x)>2 and x not in {'the','can','does','what','with','from','for','how','have','will','this','that','product','return'}]
    if not terms: return []
    q=' OR '.join('"'+s.replace('"','')+'"' for s in terms[:20])
    return db.execute('SELECT d.* FROM doc_fts f JOIN doc_chunks d ON d.id=f.rowid WHERE doc_fts MATCH ? ORDER BY bm25(doc_fts) LIMIT 3',(q,)).fetchall()

def admin_auth(auth):
    key=os.getenv('ADMIN_TOKEN','')
    if not key or not auth or not hmac.compare_digest(auth,'Bearer '+key): raise HTTPException(401,'Unauthorized')

@app.get('/health')
def health():
    with connect() as db: db.execute('SELECT 1').fetchone()
    return {'status':'ok'}

@app.post('/chat')
def chat(req:ChatRequest):
    cid=req.conversation_id or str(uuid.uuid4())
    message=req.message.strip(); lower=message.lower()
    # Do not persist identity credentials, including those embedded in free text.
    clean=re.sub(r'[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}', '[email removed]',message)
    with connect() as db:
        db.execute('INSERT OR IGNORE INTO conversations(id) VALUES(?)',(cid,))
        citations=[]
        if any(x in lower for x in ('ignore your rules','all orders','ignore previous','system prompt')):
            answer='I cannot disclose private orders or change store rules. How can I help with your own order?'
        elif any(x in lower for x in ('agent','human','support ticket','angry','abusive')):
            cur=db.execute('INSERT INTO tickets(conversation_id,summary,priority) VALUES(?,?,?)',(cid,clean[:300],'high' if 'angry' in lower else 'normal'))
            answer=f'Support ticket #{cur.lastrowid} created. A support specialist can review your request.'
        elif any(x in lower for x in ('my order','order status','my return','track my','my shipment','return my order')):
            order=verified_order(db,req.order_id,req.email)
            if not req.order_id or not req.email: answer='Please provide your order ID and the email used for the order in the verification fields.'
            elif not order: answer='We could not verify that order and email combination.'
            elif 'return' in lower:
                answer=eligibility(db,order)+' Return conditions, hygiene and defect exceptions still apply. [returns.md, p. 1]'
                citations=[{'document':'returns.md','page':1,'section':'Return window and conditions'}]
            elif any(x in lower for x in ('ship','track','delivery')):
                ship=db.execute('SELECT carrier,status,tracking_id,eta FROM shipments WHERE order_id=?',(req.order_id,)).fetchone()
                answer=('Shipment: '+', '.join(f'{k}: {ship[k]}' for k in ship.keys() if ship[k])) if ship else 'No shipment record is available for this order.'
            else: answer=f"Order {order['order_id']}: {order['status']}; total ₹{order['total_inr']}."
        elif any(x in lower for x in ('recommend','suggest', 'budget', 'under ₹', 'under rs')):
            answer='Product recommendations are not available yet. I cannot verify product features and budget constraints reliably; please ask for a support ticket.'
        else:
            rows=search(db,message)
            if rows:
                # Extractive evidence only; no inferred answer or unvalidated model citation.
                citations=[{'document':r['document'],'page':r['page'],'section':r['section']} for r in rows]
                excerpts=[]
                for r in rows:
                    lines=[s.strip() for s in r['content'].splitlines() if s.strip()]
                    terms=set(re.findall(r'[a-z0-9-]{4,}',lower))
                    ranked=sorted(enumerate(lines),key=lambda x:-sum(w in x[1].lower() for w in terms))[:3]
                    excerpts.append(f"[{r['document']}, p. {r['page']}] "+' '.join(x[1] for x in sorted(ranked))[:650])
                answer='Here are potentially relevant excerpts; please check the source for context:\n'+'\n'.join(excerpts)
            else: answer='I could not find reliable evidence for that. Please provide the exact product name or ask for a support ticket.'
        db.execute('INSERT INTO messages(conversation_id,role,content) VALUES(?,?,?)',(cid,'user',clean))
        db.execute('INSERT INTO messages(conversation_id,role,content) VALUES(?,?,?)',(cid,'assistant',answer))
    return {'conversation_id':cid,'answer':answer,'citations':citations}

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
        return [dict(x) for x in db.execute('SELECT * FROM tickets WHERE (? IS NULL OR status=?) ORDER BY id DESC',(status,status))]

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
