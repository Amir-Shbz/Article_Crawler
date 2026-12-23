import sys,json,re,html,csv
from pathlib import Path

root=Path(__file__).resolve().parent
folder=Path(sys.argv[1]) if len(sys.argv)>1 else root/'pilot'
plan=json.loads((root/'confg.json').read_text(encoding='utf8'))

def read(name):
    with (folder/name).open(encoding='utf8') as f:
        for line in f:
            if line.strip(): yield json.loads(line)

def save(name,rows):
    with (folder/name).open('w',encoding='utf8') as f:
        for row in rows: print(json.dumps(row,ensure_ascii=False),file=f)

def tokens(s):
    return re.findall('[a-z0-9]+',s.lower())

def clean(s):
    return ' '.join(html.unescape(re.sub('<[^>]+>',' ',str(s or ''))).split())

def table(name,cols,rows):
    with (folder/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(cols)
        for row in rows:
            w.writerow(["'"+str(x) if str(x).lstrip().startswith(('=','+','-','@')) else x for x in row])
