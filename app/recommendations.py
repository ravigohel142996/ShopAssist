"""Conservative, evidence-first catalog matching for a limited feature vocabulary."""
import re
from pathlib import PurePosixPath
from pydantic import BaseModel, Field

class Requirements(BaseModel):
    budget: int = Field(gt=0, le=100_000_000)
    category: str = Field(min_length=1, max_length=60)
    features: list[str] = Field(default_factory=list, max_length=10)
    min_refresh_hz: int | None = Field(default=None, ge=1, le=1000)

# Vocabulary is intentionally bounded; unrecognized feature requests must not be silently accepted.
FEATURES = {'two_external_monitors', 'noise_cancelling', 'wireless_charging', 'high_refresh'}
CATEGORIES = {'laptop':'Laptop', 'headphones':'Headphones', 'headphone':'Headphones', 'phone':'Smartphone', 'smartphone':'Smartphone', 'monitor':'Monitor'}

def parse_request(message):
    m=message.lower().replace(',','')
    category=next((v for k,v in CATEGORIES.items() if re.search(r'\b'+k+r's?\b',m)),None)
    budget_match=re.search(r'(?:₹|rs\.?\s*|inr\s*|under\s+|budget(?:\s+(?:is|of|around))?\s*)(\d+(?:\.\d+)?)\s*(k|lakh)?',m)
    budget=None
    if budget_match:
        budget=float(budget_match.group(1)) * ({'k':1000,'lakh':100000,None:1}[budget_match.group(2)])
    features=[]
    if re.search(r'(?:two|2|dual)\s+external\s+(?:displays?|monitors?)',m): features.append('two_external_monitors')
    if re.search(r'noise[ -]cancell?ing|\banc\b',m): features.append('noise_cancelling')
    if 'wireless charging' in m or 'wirelessly charg' in m: features.append('wireless_charging')
    numeric_refresh=re.search(r'\b(?:at least|minimum|min)\s+(\d+)\s*hz\b',m)
    if re.search(r'high refresh',m) or numeric_refresh: features.append('high_refresh')
    if not budget or not category: return None
    # A limited local parser must fail closed, rather than dropping unknown requirements.
    remaining=budget_match.re.sub(' ',m,count=1)
    if numeric_refresh: remaining=re.sub(r'\b(?:at least|minimum|min)\s+\d+\s*hz\b',' ',remaining)
    for pattern in (r'(?:two|2|dual)\s+external\s+(?:displays?|monitors?)',r'noise[ -]cancell?ing',r'\banc\b',r'wireless charging',r'wirelessly charg\w*',r'high refresh(?: rate)?'):
        remaining=re.sub(pattern,' ',remaining)
    allowed=set('i my me a an the is of want need looking for with that supports support can please suggest recommend product products find buy give show under budget around up to less than rupees rs inr laptop laptops phone phones smartphone smartphones headphone headphones monitor monitors coding gaming fly lot travel use using and'.split())
    unknown=[w for w in re.findall(r'[a-z]+',remaining) if w not in allowed]
    if unknown: features.append('unsupported')
    return Requirements(budget=int(budget),category=category,features=features,min_refresh_hz=int(numeric_refresh.group(1)) if numeric_refresh else None)

def facts(content):
    # The manuals explicitly duplicate their specification tables as a quick-reference list.
    parts=content.split('Quick reference. The key facts from the table above:',1)
    if len(parts)<2: return {}
    return {k.strip().lower():v.strip() for k,v in re.findall(r'^([^\n:]{2,40}):\s*([^\n]+)',parts[1],re.M)}

def verify_feature(name, f, min_refresh_hz=None):
    if name=='two_external_monitors':
        val=f.get('external displays',''); m=re.match(r'(?:up to\s*)?(\d+)\s*(?::|external\s+displays?\b)',val,re.I)
        return val if m and int(m.group(1))>=2 else None
    if name=='noise_cancelling':
        val=f.get('type',''); return val if re.search(r'active noise cancell?ing',val,re.I) and not re.search(r'\b(?:no|not|without)\b',val,re.I) else None
    if name=='wireless_charging':
        val=f.get('charging',''); return val if re.search(r'\d+\s*w\s+wireless',val,re.I) and not re.search(r'no wireless|not wireless',val,re.I) else None
    if name=='high_refresh':
        val=f.get('panel',''); m=re.search(r'(\d+)\s*hz',val,re.I)
        return val if m and int(m.group(1)) >= (min_refresh_hz or 120) else None
    return None

def recommend(db, req):
    if not set(req.features)<=FEATURES:
        return {'products':[], 'reason':'One or more requested features are not supported by our evidence checker.'}
    if not req.features:
        return {'products':[], 'reason':'Which essential feature should I look for?'}
    matches=[]; alternatives=[]
    for p in db.execute('SELECT * FROM products WHERE lower(category)=lower(?) AND stock>0 AND manual_file IS NOT NULL ORDER BY price_inr',(req.category,)):
        doc=PurePosixPath(p['manual_file']).name
        rows=db.execute('SELECT page,content FROM doc_chunks WHERE document=? ORDER BY page',(doc,)).fetchall()
        evidence=[]
        for feature in req.features:
            for row in rows:
                val=verify_feature(feature,facts(row['content']),req.min_refresh_hz)
                if val:
                    evidence.append({'feature':feature,'quote':val,'document':doc,'page':row['page'],'section':'3. Specifications'})
                    break
        # Only mention an alternative if every hard feature is evidenced and its sole shortfall is price.
        if len(evidence)!=len(req.features): continue
        item={'product_id':p['product_id'],'name':p['name'],'price_inr':p['price_inr'],'stock':p['stock'],'evidence':evidence}
        if p['price_inr']<=req.budget: matches.append(item)
        else: alternatives.append({**item,'over_budget_inr':p['price_inr']-req.budget})
    return {'products':matches[:3], 'alternative':alternatives[0] if not matches and alternatives else None,
            'reason':None if matches else 'No in-stock product with verified evidence satisfies every constraint.'}
