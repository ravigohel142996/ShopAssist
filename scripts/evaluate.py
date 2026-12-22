"""Record real outputs, not automatic claims of correctness."""
import json, os, shutil, tempfile
from pathlib import Path
from fastapi.testclient import TestClient
from app.main import app
from app.ingest import DATA,DB
with tempfile.TemporaryDirectory() as td:
    db=Path(td)/'eval.db'; shutil.copy(DB,db); os.environ['DATABASE_PATH']=str(db)
    client=TestClient(app)
    print('# Evaluation outputs\n\nThese are raw API outputs, not manually verified correct answers. Citation correctness and answers require review against original documents.\n')
    for name in ('eval_questions.json','recommendation_questions.json'):
        print('## '+name+'\n')
        for item in json.loads((DATA/name).read_text()):
            response=client.post('/chat',json={'message':item['question']})
            print('### '+item['id']+' — '+item['question']+'\n')
            print('HTTP',response.status_code,'\n\n',response.json().get('answer'),'\n')
            print('Citations:',json.dumps(response.json().get('citations'),ensure_ascii=False),'\n')
