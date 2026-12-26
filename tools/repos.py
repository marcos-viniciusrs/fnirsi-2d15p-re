"""Levanta referências públicas por repositório, sem baixar binários de procedência indefinida."""
from pathlib import Path
import requests,json,time,sys
for q in sys.argv[1:]:
    p=Path('logs/web')/('search-'+q.replace(' ','_')+'.json')
    if not p.exists():
        r=requests.get("https://api.github.com/search/repositories",params=dict(q=q,per_page=60),timeout=35)
        if not r.ok:
            print(q,r.status_code);continue
        p.write_text(r.text)
        time.sleep(2)
    print(q,[(it['full_name'],it['size']) for it in json.loads(p.read_text())['items']][:25])
