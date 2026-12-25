from common import *
from collections import Counter

def review_id(r):
    return r['pmid'] or r['doi']

rows = list(read('ranked.jsonl')); decisions={}
if (folder/'review.csv').exists():
    with (folder/'review.csv').open(encoding='utf-8-sig') as f:decisions={d.get('review_id') or d.get('pmid'):d for d in csv.DictReader(f)}

for r in rows:
    r['citation_status']='unavailable' if r['citations'] is None else 'reported_zero' if r['citations']==0 else 'reported_positive'
    outside=r['year'] and not plan['year_from']<=int(r['year'])<=plan['year_to']
    d=decisions.get(review_id(r),{})
    r.update(decision='exclude' if outside else d.get('decision') or 'pending',reason='خارج از بازه زمانی' if outside else d.get('reason',''))

save('screened.jsonl',rows)
cols = 'line pmid doi year title authors journal bm25 decision reason source citations citation_status citations_epmc citations_crossref citation_source crossref_status references_crossref publisher kind url'.split()
table('analysis.csv',cols,([r[k] for k in cols] for r in rows))
if not (folder/'review.csv').exists():
    table('review.csv',['review_id','pmid']+plan['manual_fields'],([review_id(r),r['pmid']]+['']*len(plan['manual_fields']) for r in rows if review_id(r)))

counts = Counter(r['decision'] for r in rows)
summary = dict(raw=sum(1 for x in read('raw.jsonl')),unique=len(rows),decisions=counts,missing_year=sum(not r['year'] for r in rows),available_citation_counts=sum(r['citations'] is not None for r in rows))
journals = {}
for r in rows:
    name = r['journal'].strip()
    if name:
        journals.setdefault(name.casefold(),[]).append(r)
groups = []
for articles in journals.values():
    years = [a['year'] for a in articles if a['year']]
    groups.append([articles[0]['journal'],len(articles),min(years,default=''),max(years,default='')])
groups.sort(key=lambda g:(-g[1],g[0].casefold()))
table('journals.csv',['journal','articles','first_year','last_year'],groups)
summary.update(journals=groups,missing_journal=sum(not r['journal'] for r in rows))
(folder/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf8'); print(summary)
