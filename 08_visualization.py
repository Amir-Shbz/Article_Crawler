from common import *
from html import escape

s = json.loads((folder/'summary.json').read_text(encoding='utf8'))
names = {'pending':'نیازمند بررسی','candidate':'نامزد بررسی متن کامل','context':'زمینه و ارزیابی','exclude':'کنار گذاشته‌شده'}
out = '''<!doctype html><meta charset=utf-8><html lang=fa dir=rtl><title>BioLit | مرور منابع</title><style>body{max-width:920px;margin:5% auto;padding:20px;background:#f3f8fa;color:#14384a;font:16px/1.9 Vazir,Tahoma}article{background:white;padding:18px;margin:12px 0;border-radius:14px}a{color:#006861}div{background:#0f766e;color:white;text-align:center;border-radius:8px}input{padding:12px;width:85%}</style><h1>مرور پژوهش‌ها | بی‌نظمی پروتئین</h1>'''
out += f"ورودی: {s['raw']} · یکتا: {s['unique']} · سال نامشخص: {s['missing_year']}"
for k,v in s['decisions'].items():
    out+=f'<p>{escape(names.get(k,k))}</p><div style="width:{100*v/s["unique"]}%">{v}</div>'

out += '<p>امتیاز بالاتر نشان‌دهندهٔ شباهت واژگانی بیشتر است، نه کیفیت مقاله.</p><input placeholder="جست‌وجوی عنوان و دلیل تصمیم" oninput="for(let a of document.querySelectorAll(\'article\'))a.hidden=!a.textContent.toLowerCase().includes(this.value.toLowerCase())">'
for r in read('screened.jsonl'):
    out+=f'''<article><strong>{escape(names.get(r['decision'],r['decision']))}</strong> · BM25: {r['bm25']} · {escape(r['year'] or 'سال نامشخص')}<p dir=ltr><a href="{escape(r['url'])}">{escape(r['title'])}</a></p>{escape(r['reason'])}</article>'''

(folder/'dashboard.html').write_text(out+'</html>',encoding='utf8')