from common import *
from collections import Counter
from math import log

rows = list(read('enriched.jsonl'))
query = set(tokens('protein language model models intrinsic intrinsically disorder disordered prediction regions residue embeddings transformer transformers ProtT5 ESM CAID2'))

if (folder/'topic.json').exists():
    query = set(tokens(' '.join(json.loads((folder/'topic.json').read_text(encoding='utf8'))['terms'])))
docs = [Counter(tokens(r['title']+' '+r['text'])) for r in rows]
N = len(rows); avg=sum(map(lambda d:sum(d.values()),docs))/max(N,1) or 1
df = Counter(t for d in docs for t in d)

for row,d in zip(rows,docs):
    norm=1.5*(.25+.75*sum(d.values())/avg)
    row['bm25']=round(sum(log(1+(N-df[t]+.5)/(df[t]+.5))*2.5*d[t]/(d[t]+norm) for t in query),4)

save('ranked.jsonl',sorted(rows,key=lambda r:-r['bm25']))
