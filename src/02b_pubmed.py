import json, re, sys, time, heapq, urllib.request, urllib.robotparser
from html.parser import HTMLParser
from pathlib import Path

BASE = 'https://pubmed.ncbi.nlm.nih.gov/'
AGENT = 'StudentLiteratureReview/1.0'
folder = Path(sys.argv[1])

'''
Tags:
    citation_title
    citation_author
    citation_doi
    citation_journal_title
    citation_date
'''

# HTML Parser
class Parser(HTMLParser):
    def handle_starttag(self,tag,attrs):
        a = dict(attrs)
        k = a.get('name','') or ''
        if tag == 'meta' and k.startswith('citation_'):
            self.meta.setdefault(k,[]).append(a.get('content',''))

def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':AGENT}),timeout=8) as r:
        return r.read().decode('utf8','replace')

robots = urllib.robotparser.RobotFileParser()
robots.parse(
    fetch(BASE+'robots.txt').splitlines()
)

# URL Frontier
queue = []
for line in (folder/'raw.jsonl').read_text(encoding='utf8').splitlines():
    r = json.loads(line)['record']
    pid = str(r.get('pmid',''))
    if re.fullmatch('[0-9]+',pid):
        score = len(
            re.findall(
                'language|disorder|transformer|ESM|CAID',
                str(r),
                re.I
            )
        )
        # Priority Queue
        heapq.heappush(queue,(-score,pid))

seen = set()
with (folder/'html_log.jsonl').open('a',encoding='utf8') as f:
    while queue:
        score,pid = heapq.heappop(queue)
        if pid in seen:
            continue
        seen.add(pid)
        url = BASE+pid+'/'
        row = {'pmid':pid,
               'url':url,
               'priority':-score,
               'utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())
              }
        try:
            if not robots.can_fetch(AGENT,url):
                raise PermissionError('robots')
            time.sleep(
                max(2,int(robots.crawl_delay(AGENT)) or 0)
            )
            parser = Parser()
            parser.meta = {}
            parser.feed(fetch(url))
            m = parser.meta
            if not m.get('citation_title'):
                raise ValueError('no citation metadata')
            row['meta'] = {k:v for k,v in m.items() if k in ['citation_author','citation_title','citation_doi','citation_journal_title','citation_date','citation_publication_date']}
        except Exception as e:
            row['error'] = str(e)
        print(json.dumps(row,ensure_ascii=False),file=f,flush=True)
        print(pid,row.get('error','ok'),flush=True)
        if '429' in row.get('error',''):
            break
