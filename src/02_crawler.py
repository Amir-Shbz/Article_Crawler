"""Collect Europe PMC metadata (MED records only)."""
import datetime, json, sys, time
from pathlib import Path
from urllib import parse, request, robotparser

ROOT = Path(__file__).resolve().parent.parent
config = json.loads((ROOT/'config.json').read_text(encoding='utf8'))
opts = config['crawl']
API = 'https://www.ebi.ac.uk/europepmc/webservices/rest/search'
AGENT = 'StudentLiteratureReview/1.2'
SOURCE = 'Europe PMC'


def fetch(url, delay):
    for attempt in range(opts['max_retries']+1):
        time.sleep(delay * 2**attempt)
        try:
            req = request.Request(url, headers={'User-Agent':AGENT})
            with request.urlopen(req, timeout=opts['timeout_seconds']) as response:
                return response.read().decode('utf8')
        except OSError as exc:
            code = getattr(exc, 'code', None)
            if attempt == opts['max_retries'] or (code and code < 500 and code != 429):
                raise
            if code == 429:
                wait = exc.headers.get('Retry-After', '')
                time.sleep(int(wait) if wait.isdigit() else 60)


def save(fp, **fields):
    fp.write(json.dumps(dict(source=SOURCE, **fields), ensure_ascii=False)+'\n')
    fp.flush()


def plan(topic):
    groups = config['keyword_groups']
    if topic:
        groups = [[topic.replace('"','')]]
        if topic in ('پروتئین‌های نامنظم','پروتئین های نامنظم'):
            groups = [['intrinsically disordered proteins','intrinsic protein disorder']]
    query = ' AND '.join('('+' OR '.join(f'TITLE_ABS:"{t}"' for t in group)+')' for group in groups)
    start, end = config['year_from'], config['year_to']
    query += f' AND SRC:MED AND PUB_YEAR:[{start} TO {end}]'
    return dict(topic=topic or config.get('english_title') or config['thesis_title'], terms=sum(groups, []), queries={SOURCE:query}, year=f'{start}-{end}')


def collect(spec, raw, log):
    delay = opts['delay_seconds']
    rules = robotparser.RobotFileParser()
    try:
        rules.parse(fetch(parse.urljoin(API, '/robots.txt'), delay).splitlines())
    except OSError as exc:
        if getattr(exc,'code',None) != 404:
            raise
        rules.parse([])
    delay = max(delay, rules.crawl_delay(AGENT) or 0)
    params = dict(query=spec['queries'][SOURCE], cursorMark='*', pageSize=opts['page_size'], resultType='core', format='json')
    received = 0
    for page in range(1, opts['max_pages_per_query']+1):
        target = API+'?'+parse.urlencode(params)
        if not rules.can_fetch(AGENT, target):
            raise PermissionError('robots.txt disallows this URL')
        data = json.loads(fetch(target, delay))
        items = data['resultList'].get('result', [])
        cursor, hits = data.get('nextCursorMark'), int(data['hitCount'])
        for item in items:
            save(raw, page=page, record=item)
        received += len(items)
        stalled = received < hits and not (items and cursor and cursor != params['cursorMark'])
        capped = received < hits and page == opts['max_pages_per_query']
        save(log, page=page, hits=hits, received=len(items), capped=capped, incomplete=stalled,
             zero_citations=sum(str(r.get('citedByCount')) == '0' for r in items),
             missing_citations=sum(r.get('citedByCount') in (None,'') for r in items))
        print(SOURCE, 'page', page, 'saved', len(items), flush=True)
        if stalled or capped or received >= hits:
            break
        params['cursorMark'] = cursor


def run(folder, topic=''):
    folder.mkdir()
    spec = plan(topic)
    (folder/'topic.json').write_text(json.dumps(spec,ensure_ascii=False,indent=2), encoding='utf8')
    with (folder/'crawl_log.jsonl').open('w', encoding='utf8') as log, (folder/'raw.jsonl').open('w', encoding='utf8') as raw:
        try:
            collect(spec, raw, log)
        except Exception as exc:
            save(log, error=str(exc), incomplete=True)
            print(SOURCE, 'failed:', exc, flush=True)


if __name__ == '__main__':
    folder = Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/datetime.datetime.now().strftime('run_%Y%m%d_%H%M%S_%f')
    run(folder, ' '.join(sys.argv[2:]))
