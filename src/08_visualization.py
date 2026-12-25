from common import *
from html import escape


def h(value):
    return escape('' if value is None else str(value))


stats = json.loads((folder/'summary.json').read_text(encoding='utf8'))
topic_file = folder/'topic.json'
topic = json.loads(topic_file.read_text(encoding='utf8'))['topic'] if topic_file.exists() else 'Literature review'
labels = {'pending':'Pending', 'candidate':'Full-text candidate', 'context':'Background', 'exclude':'Excluded'}
page = ['''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>BioCrawler</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f1f5f8;color:#172d44;font:15px/1.55 system-ui,sans-serif}main{width:min(1120px,94%);margin:auto;padding-bottom:60px}
header{background:radial-gradient(circle at 95% 0,#176563,transparent 52%),#11293f;color:white;padding:28px 3% 72px}header>div{max-width:1120px;margin:auto}.brand{font-size:23px;font-weight:800}.brand span{color:#68e1c5}small{font-size:11px;text-transform:uppercase;letter-spacing:1.5px;font-weight:700;color:#60758a}.brand small{margin-left:14px;color:#b8d6df}h1{font-size:clamp(23px,3vw,34px);line-height:1.28;max-width:900px;margin:24px 0 0;overflow-wrap:anywhere}
.grid{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-top:-42px}.grid div,article,form{background:white;border:1px solid #dce5eb;border-radius:16px;padding:20px;box-shadow:0 4px 12px #173c5406}.grid b{display:block;font-size:29px}.grid div:nth-child(2) b,summary,a:hover{color:#007867}
.flex{display:flex;align-items:center;gap:10px;flex-wrap:wrap}.strip{margin:18px 0}span.tag{background:#e4edf6;border-radius:20px;padding:4px 11px;font-size:13px;font-weight:600}.tag.candidate{background:#cff5e7;color:#07614d}.tag.exclude{background:#ffe8e4;color:#942e2e}.tag.pending{background:#fff1cf;color:#825415}
form{display:grid;grid-template-columns:2fr 1.4fr 1fr 1.3fr auto;align-items:end;gap:12px}label{min-width:0;font-weight:600;font-size:13px}input,select,button{background:white;border:1px solid #cfdbe5;border-radius:9px;padding:0 10px;height:42px;font:14px system-ui;color:inherit;width:100%;margin-top:5px}button,select,summary{cursor:pointer}button{background:#126959;color:white;border:none;padding:0 17px}button:hover{background:#084d43}
.meta,footer{font-size:13px;color:#536a80}.count{justify-content:space-between;margin:22px 0 12px}article{margin-bottom:14px;overflow-wrap:anywhere}article:hover{border-color:#92bcb9}.journal{color:#007364;font-weight:650;font-size:14px;flex:1 1 230px}h2{font-size:20px;line-height:1.35;margin:12px 0 6px}a{color:inherit;text-decoration:none}a:hover{text-decoration:underline}.score{font-variant-numeric:tabular-nums;font-size:14px}details{margin-top:15px;border-top:1px solid #e4ebef;padding-top:12px}summary{font-weight:600;font-size:14px}details p{white-space:pre-line;line-height:1.75}#empty{text-align:center;padding:40px}footer{margin-top:26px}
@media(max-width:850px){form,.grid{grid-template-columns:repeat(2,minmax(0,1fr))}label:first-child{grid-column:1/-1}article,form,.grid div{padding:14px}}@media(max-width:480px){form{grid-template-columns:100%}.brand small{letter-spacing:1px}h2{font-size:18px}}
</style></head><body><header><div><div class="brand">Bio<span>Crawler</span><small>Amir Shahbazi</small></div>''']
page.append(f'<h1 dir="auto">{h(topic)}</h1></div></header><main><div class="grid">')
for title, value in [('Retrieved records',stats['raw']),('Unique papers',stats['unique']),('Journals',len(stats['journals'])),('Pending review',stats['decisions'].get('pending',0))]:
    page.append(f'<div><small>{title}</small><b>{value:,}</b></div>')
page.append('</div><div class="flex strip"><small>Screening</small>')
for key, count in stats['decisions'].items():
    page.append(f'<span class="tag {h(key)}">{h(labels.get(key,key))} · {count}</span>')
page.append('''</div><form id="filters"><label>Search<input type="search" id="query" placeholder="Title, author, DOI or keyword"></label>
<label>Journal<select id="journal"><option value="">All journals</option>''')
for name,n,*_ in stats['journals']:
    page.append(f'<option value="{h(name.strip().casefold())}">{h(name)} ({n})</option>')
page.append('<option value="?">Unknown journal</option></select></label><label>Decision<select id="decision"><option value="">All decisions</option>')
for key in stats['decisions']:
    page.append(f'<option value="{h(key)}">{h(labels.get(key,key))}</option>')
page.append('''</select></label><label>Sort by<select id="sort">
<option value="score">BM25 · Highest first</option><option value="score-asc">BM25 · Lowest first</option>
<option value="year">Year · Newest first</option><option value="year-asc">Year · Oldest first</option>
<option value="citations">Most cited · Max</option><option value="citations-asc">Least cited · Max</option>
<option value="epmc">Most cited · Europe PMC</option><option value="crossref">Most cited · Crossref</option>
<option value="title-asc">Title · A–Z</option><option value="title">Title · Z–A</option><option value="journal-asc">Journal · A–Z</option>
</select></label><button type="reset">Reset</button></form>
<div class="flex count"><strong id="count" aria-live="polite"></strong><span class="meta">BM25 measures text relevance, not scientific quality. Missing values appear last.</span></div>
<p id="empty" hidden>No papers match your filters. Try a broader search.</p><section id="papers">''')
for r in read('screened.jsonl'):
    journal = (r.get('journal') or '').strip()
    title = h(r.get('title') or 'Untitled paper')
    url = r.get('url') or ''
    if url.startswith(('https://','http://')):
        title = f'<a href="{h(url)}" target="_blank" rel="noopener noreferrer">{title} ↗</a>'
    decision = r['decision']
    reason = r.get('reason') or ''
    if reason == 'خارج از بازه زمانی':
        reason = 'Outside the selected year range'
    citations = h(r.get('citations'))
    score = h(r.get('bm25'))
    year = h(r.get('year'))
    page.append(f'''<article data-epmc="{h(r.get('citations_epmc'))}" data-crossref="{h(r.get('citations_crossref'))}" data-journal="{h(journal.casefold())}" data-decision="{h(decision)}" data-year="{year}" data-citations="{citations}" data-score="{score}" data-title="{h(r.get('title'))}">
<div class="flex"><div class="journal">{year or 'Year unknown'} · {h(journal or 'Unknown journal')}</div><span class="score">BM25 <b>{score or '—'}</b> &nbsp; Max citations <b>{citations or '—'}</b></span><span class="tag {h(decision)}">{h(labels.get(decision,decision))}</span></div>
<h2>{title}</h2><div>{h(r.get('authors') or 'Authors unavailable')}</div>
<div class="meta">Europe PMC: {h(r.get('citations_epmc')) or '—'} · Crossref: {h(r.get('citations_crossref')) or '—'} · References: {h(r.get('references_crossref')) or '—'} · Publisher: {h(r.get('publisher')) or '—'}</div>
<div class="meta">DOI: {h(r.get('doi') or '—')} · PMID: {h(r.get('pmid') or '—')}</div><div dir="auto">{h(reason)}</div>
<details><summary>Abstract / excerpt</summary><p dir="auto">{h(r.get('text') or 'No abstract available.')}</p></details></article>''')
page.append(f'''</section><footer>Missing year: {stats['missing_year']} · Missing journal: {stats['missing_journal']} · Max citations = highest available count from Europe PMC and Crossref, not a combined total. 0 = reported zero · — = unavailable.</footer></main>''')
page.append('''<script>
const get = id => document.getElementById(id);
const papers = Array.from(get('papers').children);
const searchText = new Map(papers.map(p => [p,p.textContent.toLowerCase()]));
const collator = new Intl.Collator('en',{sensitivity:'base',numeric:true});
function update(){
  const q=get('query').value.trim().toLowerCase(), j=get('journal').value, d=get('decision').value;
  const [key,asc]=get('sort').value.split('-');
  const sorted=papers.slice().sort((a,b)=>{
    const x=a.dataset[key], y=b.dataset[key];
    if(!x || !y) return Number(!x)-Number(!y);
    const diff=['title','journal'].includes(key) ? collator.compare(x,y) : Number(x)-Number(y);
    return asc ? diff : -diff;
  });
  let count=0;
  for(const p of sorted){
    p.hidden=!!((j && (p.dataset.journal || '?')!==j) || (d && p.dataset.decision!==d) || !searchText.get(p).includes(q));
    if(!p.hidden) count++;
  }
  get('papers').replaceChildren(...sorted);
  get('count').textContent=`Showing ${count} of ${papers.length} papers`;
  get('empty').hidden=count!==0;
}
get('filters').oninput=update;
get('filters').onreset=()=>setTimeout(update,0);
get('filters').onsubmit=e=>e.preventDefault();
update();
</script></body></html>''')
(folder/'dashboard.html').write_text(''.join(page), encoding='utf8')
