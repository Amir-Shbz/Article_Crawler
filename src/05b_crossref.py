"""Enrich unique papers by DOI. Reprocessing is cache-only unless requested."""
import time
from urllib import request, parse, error
from http.client import HTTPException
from common import folder, plan, read, save, clean, json, sys, re

opts = plan.get('crossref', {})
email = opts.get('email', '').strip()
enabled = opts.get('enabled', True)
online = '--online' in sys.argv[2:]
cache = folder/'crossref_cache.jsonl'
known = {x['doi']:x for x in read(cache)} if cache.exists() else {}


def number(value):
    return value if type(value) is int and value >= 0 else None


def lookup(doi):
    url = 'https://api.crossref.org/works/' + parse.quote(doi, safe='/')
    if email:
        url += '?' + parse.urlencode({'mailto':email})
    headers = {'User-Agent':'BioLit/1.0', 'Accept':'application/json'}
    retries = opts.get('max_retries', 2)
    delay = max(1, opts.get('delay_seconds', 1))
    for attempt in range(retries+1):
        time.sleep(delay)
        try:
            with request.urlopen(request.Request(url, headers=headers), timeout=opts.get('timeout_seconds',15)) as res:
                m = json.load(res)['message']
            if str(m.get('DOI','')).lower() != doi:
                raise ValueError('Unexpected DOI')
            return dict(doi=doi, status='ok', citations=number(m.get('is-referenced-by-count')),
                        references=number(m.get('reference-count')), publisher=clean(m.get('publisher')),
                        fetched_at=int(time.time()))
        except error.HTTPError as exc:
            if exc.code == 404:
                return dict(doi=doi, status='not_found')
            if exc.code == 429 or exc.code >= 500:
                wait = exc.headers.get('Retry-After', '')
                if wait and not wait.isdigit():
                    raise
                delay = max(delay*2, int(wait or 0))
            else:
                raise
            if attempt == retries or delay > 60:
                raise
        except (OSError, HTTPException):
            if attempt == retries:
                raise
            delay *= 2


def enrich():
    failures = 0
    stopped = False
    with cache.open('a', encoding='utf8') as fp, (folder/'crossref_log.jsonl').open('w', encoding='utf8') as log:
        for row in read('unique.jsonl'):
            doi = row['doi'].strip().lower()
            data = {}
            if not enabled:
                status = 'disabled'
            elif not doi:
                status = 'no_doi'
            elif not re.fullmatch(r'10\.\d{4,9}/\S+', doi):
                status = 'invalid_doi'
            elif doi in known:
                data = known[doi]
                status = 'cached' if data['status']=='ok' else data['status']
            elif not online or stopped:
                status = 'skipped' if stopped else 'not_cached'
            else:
                try:
                    data = lookup(doi)
                except (OSError, HTTPException, ValueError, TypeError, KeyError, AttributeError) as exc:
                    failures += 1
                    status = 'error'
                    data = {'error':str(exc)}
                    stopped = failures >= 3 or getattr(exc,'code',None) in (401,403,429,503)
                    if stopped:
                        print('Crossref unavailable; continuing with Europe PMC. See crossref_log.jsonl', flush=True)
                else:
                    failures = 0
                    status = data['status']
                    known[doi] = data
                    print(json.dumps(data), file=fp, flush=True)
            print(json.dumps(dict(line=row['line'],doi=doi,status=status,error=data.get('error'))), file=log, flush=True)
            ep, cr = row['citations'], data.get('citations')
            best = max((n for n in (ep,cr) if n is not None), default=None)
            source = ' / '.join(k for k,v in [('Europe PMC',ep),('Crossref',cr)] if v is not None and v==best)
            row.update(citations=best, citations_epmc=ep, citations_crossref=cr, citation_source=source,
                       crossref_status=status, references_crossref=data.get('references'), publisher=data.get('publisher',''))
            yield row


save('enriched.jsonl', enrich())
