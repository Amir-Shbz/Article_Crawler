import datetime, json, os, sys, time
from pathlib import Path
from urllib import parse, request, robotparser

ROOT = Path(__file__).resolve().parent.parent
config = json.loads((ROOT/'config.json').read_text(encoding='utf8'))
opts = config['crawl']
EPC, S2 = 'Europe PMC', 'Semantic Scholar'
API = {EPC:'https://www.ebi.ac.uk/europepmc/webservices/rest/search',
       S2:'https://api.semanticscholar.org/graph/v1/paper/search/bulk'}
AGENT = 'StudentLiteratureReview/1.1'


def fetch(url, delay, authenticated=False):
    headers = {'User-Agent':AGENT}
    if authenticated and os.getenv('S2_API_KEY'):
        headers['x-api-key'] = os.environ['S2_API_KEY']
    for attempt in range(opts['max_retries']+1):
        time.sleep(delay * 2**attempt)
        try:
            with request.urlopen(request.Request(url, headers=headers), timeout=opts['timeout_seconds']) as response:
                return response.read().decode('utf8')
        except OSError as exc:
            code = getattr(exc, 'code', None)
            if attempt == opts['max_retries'] or (code and code < 500 and code != 429):
                raise
            if code == 429:
                wait = exc.headers.get('Retry-After', '')
                time.sleep(int(wait) if wait.isdigit() else 60)

def save(fp, row):
    fp.write(json.dumps(row, ensure_ascii=False)+'\n')
    fp.flush()

def plan(topic):
    groups = config['keyword_groups']
    if topic:
        groups = [[topic.replace('"','')]]
        if topic in ('پروتئین‌های نامنظم','پروتئین های نامنظم'):
            groups = [['intrinsically disordered proteins','intrinsic protein disorder']]
    def expression(prefix, either, both):
        return both.join('('+either.join(f'{prefix}"{t}"' for t in group)+')' for group in groups)
    start, end = config['year_from'], config['year_to']
    queries = {EPC:expression('TITLE_ABS:', ' OR ', ' AND ')+f' AND SRC:MED AND PUB_YEAR:[{start} TO {end}]',
               S2:expression('', ' | ', ' + ')}
    return dict(topic=topic or config['thesis_title'], terms=sum(groups, []), queries=queries, year=f'{start}-{end}')

def normalize(p):
    ids = p.get('externalIds') or {}
    return dict(paperId=p['paperId'], title=p.get('title'), doi=ids.get('DOI'), pmid=ids.get('PubMed') or '',
                abstractText=p.get('abstract'), pubYear=p.get('year'), citedByCount=p.get('citationCount'),
                journalTitle=(p.get('journal') or {}).get('name') or p.get('venue'), url=p.get('url') or '',
                authorString='; '.join(a.get('name') or '' for a in p.get('authors') or []))

def collect(source, spec, raw, log):
    url = API[source]
    delay = opts['delay_seconds']
    rules = robotparser.RobotFileParser()
    try:
        rules.parse(fetch(parse.urljoin(url, '/robots.txt'), delay).splitlines())
    except OSError as exc:
        if getattr(exc,'code',None) != 404:
            raise
        rules.parse([])
    delay = max(delay, rules.crawl_delay(AGENT) or 0)
    params = dict(query=spec['queries'][source])
    size = opts['page_size']
    limit = size * opts['max_pages_per_query']
    if source == EPC:
        params.update(cursorMark='*', pageSize=size, resultType='core', format='json')
    else:
        params.update(year=spec['year'], fields='title,authors,abstract,externalIds,year,journal,venue,url,citationCount')
    received = 0
    for page in range(1, opts['max_pages_per_query']+1):
        target = url+'?'+parse.urlencode(params)
        if not rules.can_fetch(AGENT, target):
            raise PermissionError('robots.txt disallows this URL')
        data = json.loads(fetch(target, delay, source == S2))
        if source == EPC:
            items = data['resultList'].get('result', [])
            key, cursor, hits = 'cursorMark', data.get('nextCursorMark'), data['hitCount']
        else:
            items = data['data']
            key, cursor, hits = 'token', data.get('token'), data.get('total')
        batch = items[:limit-received]
        for item in batch:
            save(raw, dict(source=source, page=page, record=item if source == EPC else normalize(item)))
        received += len(batch)
        more = bool(cursor and cursor != params.get(key) and items)
        capped = len(items)>len(batch) or (more and (received>=limit or page==opts['max_pages_per_query']))
        save(log, dict(source=source,page=page,hits=hits,received=len(batch),capped=capped))
        print(source, 'page', page, 'saved', len(batch), flush=True)
        if capped or not more:
            break
        params[key] = cursor

def run(folder, topic=''):
    folder.mkdir()
    spec = plan(topic)
    (folder/'topic.json').write_text(json.dumps(spec,ensure_ascii=False,indent=2), encoding='utf8')
    with (folder/'crawl_log.jsonl').open('w', encoding='utf8') as log, (folder/'raw.jsonl').open('w', encoding='utf8') as raw:
        for source in config['candidate_sources']:
            try:
                collect(source, spec, raw, log)
            except Exception as exc:
                save(log, dict(source=source,error=str(exc),incomplete=True))
                print(source, 'failed:', exc, flush=True)

if __name__ == '__main__':
    folder = Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/datetime.datetime.now().strftime('run_%Y%m%d_%H%M%S_%f')
    run(folder, ' '.join(sys.argv[2:]))
