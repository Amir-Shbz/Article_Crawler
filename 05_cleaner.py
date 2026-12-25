from common import *

seen = {}
kept = []
removed = []
for r in sorted(read('records.jsonl'),key=lambda x:len(x['text']),reverse=True):
    keys=[(k,r[k]) for k in ('pmid','doi') if r[k]]
    if not keys and r['year'] and r['title']:
        keys = [('title-year',(' '.join(tokens(r['title'])),r['year']))]
    match = next((seen[k] for k in keys if k in seen),None)
    if match:
        removed.append(dict(line=r['line'],duplicate_of=match))
    else:
        kept.append(r)

    for k in keys:
        seen[k] = match or r['line']

save('unique.jsonl',kept);save('duplicates.jsonl',removed)
