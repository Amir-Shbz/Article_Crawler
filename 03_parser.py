from common import *

meta = {
    r['pmid']:r['meta'] 
    for r in read('html_log.jsonl') 
    if 'meta' in r
    } if (folder/'html_log.jsonl').exists() else {}

def parse():
    for i,item in enumerate(read('raw.jsonl'),1):
        r = item['record']; pid=str(r.get('pmid') or ''); m=meta.get(pid,{})
        def get(k):return m.get('citation_'+k,[''])[0]
        text = clean(r.get('abstractText') or r.get('snippet'))
        year = re.search(r'\b(?:19|20)\d{2}\b',str(r.get('pubYear') or get('publication_date') or get('date') or (text[:50] if text.startswith('by ') else '')))
        doi = re.sub(r'^(https?://(dx\.)?doi.org/|doi:\s*)','',clean(r.get('doi') or get('doi')).lower())
        yield dict(source=item.get('source','Europe PMC'),paper_id=r.get('paperId') or '',line=i,pmid=pid,doi=doi,title=clean(get('title') or r.get('title')),year=year[0] if year else '',authors=clean(r.get('authorString') or '; '.join(m.get('citation_author',[]))),journal=clean(r.get('journalTitle') or get('journal_title') or (((r.get('journalInfo') or {}).get('journal') or {}).get('title'))),text=text,kind='abstract' if r.get('abstractText') else 'snippet' if text else 'title',citations=r.get('citedByCount'),url=f'https://pubmed.ncbi.nlm.nih.gov/{pid}/' if pid else 'https://doi.org/'+doi if doi else r.get('url',''))

save('parsed.jsonl',parse())
