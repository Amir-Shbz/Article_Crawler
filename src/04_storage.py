from common import *

rows = list(read('parsed.jsonl'))
if not rows:
    raise SystemExit('No records: check crawl_log.jsonl')

for row in rows:
    if not row['title'] and not row['pmid'] and not row['doi']:
        raise ValueError(row['line'])

save('records.jsonl',rows)
print('Input:',len(rows))
