from pathlib import Path
from datetime import datetime
import json, subprocess, sys

root = Path(__file__).resolve().parent

def stage(name, folder, *args):
    print('Running:', name, flush=True)
    return subprocess.run([sys.executable, str(root/name), str(folder), *args]).returncode


def main():
    online = len(sys.argv) == 1 or sys.argv[1]=='--topic'
    if online:
        topic = ' '.join(sys.argv[2:]).strip()
        folder = root / datetime.now().strftime('run_%Y%m%d_%H%M%S_%f')
        failed = stage('02_crawler.py', folder, topic)
        log = folder/'crawl_log.jsonl'
        partial = failed or not log.exists() or any(json.loads(line).get('incomplete')
                    for line in log.read_text(encoding='utf8').splitlines())
        raw = folder/'raw.jsonl'
        if not raw.exists() or not raw.stat().st_size:
            print('Search failed.' if partial else 'No matches.', 'See:', log)
            return 1 if partial else 0
        if partial:
            print('WARNING: partial search results. See:', log)
        if stage('02b_pubmed.py', folder):
            print('WARNING: PubMed unavailable; using collected metadata.')
        html = folder/'html_log.jsonl'
        if html.exists() and any('error' in json.loads(line) for line in html.read_text(encoding='utf8').splitlines()):
            print('WARNING: PubMed errors. See:', html)
    else:
        folder = root/'pilot' if sys.argv[1]=='pilot' else Path(sys.argv[1]).resolve()
        if not (folder/'raw.jsonl').is_file():
            print('Missing:', folder/'raw.jsonl')
            return 1
    for i in range(3,9):
        script = next(root.glob(f'{i:02}_*.py'))
        if stage(script.name, folder):
            return 1
    print('Journals:', folder/'journals.csv')
    print('Dashboard:', folder/'dashboard.html')
    print('Results:', folder/'analysis.csv')
    return 0

if __name__ == '__main__':
    sys.exit(main())
