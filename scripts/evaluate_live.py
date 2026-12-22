"""Opt-in live-provider probe. Does not grade answers or log credentials.

Runs each official question through the configured provider's validated evidence
selection. Provider usage is persisted to llm_usage. Run only with fictional data.
"""
import json, os, secrets
from app.database import connect
from app.ingest import DATA
from app.main import search, public_policy
from app.llm import select_evidence

if not os.getenv('LLM_API_KEY'):
    raise SystemExit('Set LLM_API_KEY securely in the backend environment; do not send it in chat.')
questions=json.loads((DATA/'eval_questions.json').read_text())
measurements=[]
for item in questions:
    cid=secrets.token_hex(32)
    with connect() as db:
        db.execute('INSERT INTO conversations(id) VALUES(?)',(cid,))
        policy=public_policy(db,item['question'])
        if policy:
            refs=policy[1][:3]
            rows=[]
            for ref in refs:
                row=db.execute('SELECT * FROM doc_chunks WHERE document=? AND page=? AND section=?',(ref['document'],ref['page'],ref['section'])).fetchone()
                if row: rows.append(row)
        else: rows=search(db,item['question'])
        selected=select_evidence(db,cid,item['question'],rows)
        usage=db.execute('SELECT model,input_tokens,output_tokens,estimated_cost,latency_ms FROM llm_usage WHERE conversation_id=? ORDER BY id DESC LIMIT 1',(cid,)).fetchone()
        result={'id':item['id'],'provider_response':bool(usage),'usage':dict(usage) if usage else None}
        if selected:
            choice,row=selected
            result.update(quote=choice.quote,citation={'document':row['document'],'page':row['page'],'section':row['section']})
        else: result['quote']=None
        measurements.append(result)
        print(json.dumps(result,default=str,ensure_ascii=False))
recorded=[x['usage'] for x in measurements if x['usage']]
complete=[x for x in recorded if x['input_tokens'] is not None and x['output_tokens'] is not None]
known_cost=[x for x in recorded if x['estimated_cost'] is not None]
summary={'questions':len(questions),'provider_responses':len(recorded),
         'average_tokens_per_reported_call':sum(x['input_tokens']+x['output_tokens'] for x in complete)/len(complete) if complete else None,
         'average_estimated_usd_per_priced_call':sum(float(x['estimated_cost']) for x in known_cost)/len(known_cost) if known_cost else None}
print(json.dumps({'summary':summary},ensure_ascii=False))
