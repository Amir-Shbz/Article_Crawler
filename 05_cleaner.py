from common import *

seen = {}
by_line = {}
kept = []
removed = []
for r in sorted(read('records.jsonl'),key=lambda x:len(x['text']),reverse=True):
    keys = [(k,r[k]) for k in ('pmid','doi','paper_id') if r[k]]
    r['sources'] = r['source']
    if not keys and r['year'] and r['title']:
        keys=[('title-year',(' '.join(tokens(r['title'])),r['year']))]
    match = next((seen[k] for k in keys if k in seen),None)
    if match:
        original = by_line[match]
        original['sources'] = '; '.join(dict.fromkeys(original['sources'].split('; ')+[r['source']]))
        for field in ('pmid','doi','paper_id','year','journal','authors','url'):
            original[field] = original[field] or r[field]
        removed.append(dict(line=r['line'],duplicate_of=match))
    else:
        kept.append(r)
        by_line[r['line']] = r
    for k in keys:
        seen[k] = match or r['line']

save('unique.jsonl',kept)
save('duplicates.jsonl',removed)
