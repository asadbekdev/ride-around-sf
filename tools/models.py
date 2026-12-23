"""Finds and fetches openly licensed 3D models (Objaverse mirror of Sketchfab).
  .venv/bin/python tools/models.py find "cable car" [--max 60000] [--n 25]     uid, licence, faces, likes, name, author
  .venv/bin/python tools/models.py get <uid> [<uid> ...]                       -> raw/models/<uid>.glb, and prints the credit line
Only CC BY 4.0 and CC0 are listed. Everything used MUST be added to public/credits.json."""
import gzip, json, os, sys, sqlite3, concurrent.futures as cf, requests
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'raw', 'models'); DB = os.path.join(R, 'index.db'); U = 'https://huggingface.co/datasets/allenai/objaverse/resolve/main/'
S = requests.Session(); S.headers['User-Agent'] = 'city-build/0.1'
def index():
    os.makedirs(R, exist_ok=True)
    if os.path.exists(DB): return sqlite3.connect(DB)
    paths = json.loads(gzip.decompress(S.get(U + 'object-paths.json.gz', timeout=120).content)); names = [f'metadata/{a:03d}-{b:03d}.json.gz' for a in range(0, 1) for b in range(160)]
    def one(n):
        for _ in range(4):
            try:
                r = S.get(U + n, timeout=120)
                if r.status_code == 404: return []
                d = json.loads(gzip.decompress(r.content)); return [(k, v.get('license') or '', v.get('faceCount') or 0, v.get('likeCount') or 0, v.get('name') or '', (v.get('user') or {}).get('displayName') or '', (v.get('user') or {}).get('username') or '', ' '.join(t['name'] for t in v.get('tags') or []), v.get('viewerUrl') or '', paths.get(k, ''), v.get('animationCount') or 0) for k, v in d.items() if v.get('license') in ('by', 'cc0') and k in paths]
            except Exception as e: err = e
        print('failed', n, err); return []
    with cf.ThreadPoolExecutor(16) as ex: rows = [r for l in ex.map(one, names) for r in l]
    db = sqlite3.connect(DB + '.part'); db.execute('create table m(uid text primary key, lic text, faces int, likes int, name text, author text, user text, tags text, url text, path text, anim int)'); db.executemany('insert or ignore into m values(?,?,?,?,?,?,?,?,?,?,?)', rows); db.commit(); db.close(); os.replace(DB + '.part', DB); print('indexed', len(rows)); return sqlite3.connect(DB)
if __name__ == '__main__':
    a = sys.argv[1:]; db = index(); opt = lambda k, d: int(a[a.index(k) + 1]) if k in a else d
    if a and a[0] == 'find':
        w = a[1].lower().split(); q = ' and '.join("(lower(name) like ? or lower(tags) like ? or lower(user) like ?)" for _ in w)
        for r in db.execute(f'select uid,lic,faces,likes,anim,name,author,substr(tags,1,60) from m where {q} and faces between 30 and ? order by likes desc limit ?', [x for k in w for x in [f'%{k}%'] * 3] + [opt('--max', 400000), opt('--n', 25)]): print(r[0], r[1], f'{r[2]:>7}f', f'{r[3]:>4}♥', f'{r[4]}anim' if r[4] else '     ', r[5], '|', r[6], '|', r[7])
    elif a and a[0] == 'get':
        for u in a[1:]:
            lic, name, author, url, path = db.execute('select lic,name,author,url,path from m where uid=?', (u,)).fetchone(); p = os.path.join(R, u + '.glb')
            if not os.path.exists(p): open(p, 'wb').write(S.get(U + path, timeout=300).content)
            print(os.path.normpath(p), f'{os.path.getsize(p)/1e6:.1f} MB', json.dumps({'name': name, 'by': author, 'url': url, 'licence': {'by': 'CC BY 4.0', 'cc0': 'CC0 1.0'}[lic]}, ensure_ascii=False))
