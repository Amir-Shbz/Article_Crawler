from common import *
from collections import Counter

rows = list(read('ranked.jsonl'))
decisions = {}
if (folder/'review.csv').exists():
    with (folder/'review.csv').open(encoding='utf-8-sig') as f:decisions={d['pmid']:d for d in csv.DictReader(f)}

for r in rows:
    outside = r['year'] and not plan['year_from']<=int(r['year'])<=plan['year_to']
    d = decisions.get(r['pmid'],{})
    r.update(decision='exclude' if outside else d.get('decision') or 'pending',reason='خارج از بازه زمانی' if outside else d.get('reason',''))

save('screened.jsonl',rows)

cols = 'line pmid doi year title authors journal bm25 decision reason citations kind url'.split()
table('analysis.csv',cols,([r[k] for k in cols] for r in rows))
if not (folder/'review.csv').exists():
    table('review.csv',['pmid']+plan['manual_fields'],([r['pmid']]+['']*len(plan['manual_fields']) for r in rows if r['pmid']))

counts = Counter(r['decision'] for r in rows)
summary = dict(raw=sum(1 for x in read('raw.jsonl')),unique=len(rows),decisions=counts,missing_year=sum(not r['year'] for r in rows),available_citation_counts=sum(r['citations'] is not None for r in rows))

(folder/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf8')
print(summary)
