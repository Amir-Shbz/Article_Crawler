import json, time, datetime, urllib.parse, urllib.request, urllib.robotparser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
API = 'https://www.ebi.ac.uk/europepmc/webservices/rest/search'
AGENT = 'StudentLiteratureReview/1.0'
config = json.loads((ROOT/'confg.json').read_text(encoding='utf8'))
opts = config['crawl']

# Fetch to the endpoint
def fetch(url):
    for attempt in range(opts['max_retries']+1):
        # Exponential Backoff
        time.sleep(opts['delay_seconds'] * 2**attempt)
        try:
            request = urllib.request.Request(url, headers={'User-Agent': AGENT})
            with urllib.request.urlopen(request, timeout=opts['timeout_seconds']) as response:
                return response.read().decode('utf8')
        except (OSError, TimeoutError) as exc:
            code = getattr(exc, 'code', None)
            if attempt == opts['max_retries'] or (code and code < 500 and code != 429):
                raise
            # Too Many Requests HTTP Code
            if code == 429:
                wait = exc.headers.get('Retry-After', '')
                time.sleep(int(wait) if wait.isdigit() else 60)

# Real-time writing in jsonl
def save(fp, record):
    fp.write(json.dumps(record, ensure_ascii=False)+'\n')
    fp.flush()

# Crawler Handler
def run():
    folder = ROOT / datetime.datetime.now().strftime('run_%Y%m%d_%H%M%S_%f')
    folder.mkdir()
    print(f"Crawler:run: {folder}")
    with ((folder/config['files']['log']).open('w', encoding='utf8') as log,
          (folder/config['files']['raw']).open('w', encoding='utf8') as raw):
        try:
            # Check robots.txt
            rules = urllib.robotparser.RobotFileParser()
            rules.parse(
                fetch(
                    urllib.parse.urljoin(
                        API,
                        '/robots.txt'
                    )
                ).splitlines()
            )
            opts['delay_seconds'] = max(opts['delay_seconds'], rules.crawl_delay(AGENT) or 0)
            for n, query in enumerate(config['search_queries'], 1):
                cursor = '*'
                for page in range(1, opts['max_pages_per_query']+1):
                    params = {'query': f"({query}) AND PUB_YEAR:[{config['year_from']} TO {config['year_to']}]",
                              'cursorMark': cursor,
                              'pageSize': opts['page_size'],
                              'resultType':'core',
                              'format':'json'}
                    url = API+'?'+urllib.parse.urlencode(params)
                    if not rules.can_fetch(AGENT, url):
                        raise PermissionError('robots.txt disallows this URL')
                    data = json.loads(fetch(url))
                    items = data['resultList'].get('result', [])
                    for item in items:
                        save(raw, {'query_id':n, 'page':page, 'record':item})
                    save(log, {'url':url, 'hits':data['hitCount'], 'received':len(items), 'page':page, 'query_id':n})
                    print('Query',n,'page',page,'records',len(items))
                    new = data.get('nextCursorMark')
                    if not items or not new or new == cursor:
                        break
                    cursor = new
        except Exception as exc:
            save(log, {'error':str(exc), 'incomplete':True})
            raise

if __name__ == '__main__':
    run()
