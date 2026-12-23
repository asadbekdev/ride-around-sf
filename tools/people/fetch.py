"""Step 0, run in <work>/rb: fetches the Rocketbox people, dogs and clips that are needed (MIT). fetch.py <names,with,commas> <pattern of file names>; TGA pictures become PNG of at most 1024."""
import json,re,subprocess,sys,os
from concurrent.futures import ThreadPoolExecutor as X
if not os.path.exists('tree.json'): subprocess.run(['curl','-s','--fail','-A','Mozilla/5.0','-o','tree.json','https://api.github.com/repos/microsoft/Microsoft-Rocketbox/git/trees/master?recursive=1'],check=True)
t=json.load(open('tree.json'));P=[e['path'] for e in t['tree']]
WHO=sys.argv[1].split(',');K=sys.argv[2]
L=[p for p in P if p.startswith('Assets/') and any('/'+w+'/' in p for w in WHO) and re.search(K,p) and 'facial' not in p]
def g(p):
    o='src/'+p.split('/',2)[2]; 
    if os.path.exists(o) and os.path.getsize(o)>1000: return
    os.makedirs(os.path.dirname(o),exist_ok=True)
    subprocess.run(['curl','-s','--retry','4','--fail','-o',o,'https://raw.githubusercontent.com/microsoft/Microsoft-Rocketbox/master/'+p.replace(' ','%20')],check=False)
    if o.endswith('.tga') and os.path.exists(o):
        from PIL import Image
        im=Image.open(o); s=1024 if 'color' in o else 1024
        im.thumbnail((s,s),Image.LANCZOS); im.save(o[:-4]+'.png'); os.remove(o); open(o,'w').write('x'*1001)
with X(10) as ex: list(ex.map(g,L))
print(len(L),'files')
