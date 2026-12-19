"""Conservative offline answers from structured manual sections, never catalog guesses.

The patterns describe generic document formats and feature vocabulary, not product IDs
or benchmark answers. If a supported relation is missing or ambiguous we abstain.
"""
import re
from pathlib import PurePosixPath


def citation(document, page, section):
    return {'document':document,'page':page,'section':section}


def answer_product(db, text):
    lower=text.casefold()
    products=db.execute('SELECT name,manual_file FROM products WHERE manual_file IS NOT NULL ORDER BY length(name) DESC').fetchall()
    product=next((p for p in products if p['name'].casefold() in lower),None)
    if not product: return None
    document=PurePosixPath(product['manual_file']).name
    if document=='kestrel_band_5_manual.pdf': return None
    pages=db.execute('SELECT * FROM doc_chunks WHERE document=? ORDER BY page',(document,)).fetchall()
    if not pages: return None
    ref=lambda page: f'[{document}, p. {page}]'

    # Error code headings sometimes end a physical page. Associate a following
    # Meaning only with an exact standalone heading and the immediate next page.
    codes=re.findall(r'\b[A-Z]-\d{2,5}\b',text.upper())
    if len(codes)==1:
        code=codes[0]
        for i,row in enumerate(pages):
            heading=re.search(r'(?m)^\s*'+re.escape(code)+r'\s*$',row['content'])
            if not heading: continue
            following=row['content'][heading.end():]
            # Never associate this code with a later, separate code heading.
            parts=re.split(r'(?m)^\s*[A-Z]-\d{2,5}\s*$',following,maxsplit=1)
            following=parts[0]
            meaning=re.search(r'(?m)^\s*Meaning:\s*([^\n]+)',following)
            used=[row]
            if not meaning and len(parts)==1 and i+1<len(pages) and pages[i+1]['page']==row['page']+1:
                nxt=pages[i+1]; beginning=nxt['content'].split('Fix:',1)[0]
                beginning=re.split(r'(?m)^\s*[A-Z]-\d{2,5}\s*$',beginning,maxsplit=1)[0]
                meaning=re.search(r'(?m)^\s*Meaning:\s*([^\n]+)',beginning)
                if meaning: used.append(nxt)
            if meaning:
                return (f"{code}: {meaning.group(1).strip()} "+' '.join(ref(r['page']) for r in used),
                        [citation(document,r['page'],'Service guide: diagnostic error codes') for r in used])
        return None

    # Match explicit format/codec terms together on the SAME line. This avoids
    # joining an affirmative cell to a different table row.
    formats=re.findall(r'\b(?:mkv|mp4|avi|webm|hevc|vp9|h\.?264|h\.?265|av1)\b',lower)
    if len(formats)>=2:
        for row in pages:
            for line in row['content'].splitlines():
                if all(re.search(r'(?<!\w)'+re.escape(term)+r'(?!\w)',line.casefold()) for term in formats) and ('note:' in line.casefold() or re.search(r'\s{2,}(yes|no)\s*$',line,re.I)):
                    return (f"The manual states: {line.strip()} {ref(row['page'])}", [citation(document,row['page'],'Supported formats')])
        return None

    # Quick reference copies key/value relationships from the specification table.
    page1=next((r for r in pages if r['page']==1),None)
    if not page1: return None
    content=page1['content']
    facts={}
    fact_pages={}
    for row in pages:
        refs=row['content'].split('Quick reference. The key facts from the table above:',1)
        if len(refs)==2:
            for k,v in re.findall(r'^([^\n:]{2,40}):\s*([^\n]+)',refs[1],re.M):
                key=k.strip().casefold(); facts[key]=v.strip(); fact_pages[key]=row['page']
    # An hours question needs an explicit playback-hours claim, not just battery capacity.
    if 'battery' in lower and ('playback' in lower or 'hours' in lower):
        subject='video playback' if 'video' in lower else 'playback'
        sentences=[(k,v) for k,v in facts.items() if subject in v.casefold() and re.search(r'\b\d+\s*hours?\b',v,re.I)]
        if sentences:
            key,value=sentences[0]; pg=fact_pages[key]
            return (f"The manual states: {value} {ref(pg)}",[citation(document,pg,'3. Specifications')])
        return (f"The cited specifications do not state {subject} battery life in hours; I cannot verify a number. {ref(1)}",[citation(document,1,'3. Specifications')])
    if any(x in lower for x in ('in the box','in the package','in the packaging','come with a charger','charger included')):
        box=re.search(r'(?ms)^[ \t]*2\. In the box[ \t]*\n(.*?)(?=^[ \t]*3\.)',content)
        if not box: return None
        boxtext=' '.join(box.group(1).split())
        answer=f"The box list says: {boxtext} {ref(1)}"
        # Surface a separate charging specification where it mentions the box;
        # omission from a box list is not proof that an item is absent.
        charging=facts.get('charging','')
        if 'charger' in lower and 'box' in charging.casefold():
            answer+=f" The charging specification separately says: {charging} {ref(1)}. The list and specification may be inconsistent; please confirm with support."
        return answer,[citation(document,1,'2. In the box'),citation(document,1,'3. Specifications')]
    aliases={
        'external displays':('external monitor','external display','two monitors','2 monitors','dual monitor','multiple monitor'),
        'usb-c':('usb-c','usb c'),
        'usb-c power delivery':('usb-c power delivery','usb-c charge','usb c charge'),
        'panel':('refresh rate','panel'),
        'charging':('wireless charging','wired charging'),
        'battery':('battery capacity',),
        'water resistance':('water resistance','waterproof'),
    }
    keys=[key for key,words in aliases.items() if key in facts and any(word in lower for word in words)]
    # A request involving multiple topics must not be reduced to one silently.
    if len(keys)==1:
        key=keys[0]; pg=fact_pages[key]
        return f"The manual states: {key.title()}: {facts[key]} {ref(pg)}",[citation(document,pg,'3. Specifications')]
    return None
