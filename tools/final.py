import json, sys, re
sys.path.insert(0, __import__('os').path.dirname(__file__))
from build import norm
raw=json.load(open(sys.argv[1]))
mc={}; ao={}; dropped=0
for x in raw:
    x['q']=re.sub(r'^d(?=[A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ])','',x['q']).strip()
    x['opts']=[o for o in x['opts'] if norm(o['t'])]
    if len(norm(x['q']))<4: dropped+=1; continue
    if x['opts'] and len(x['opts'])>=2 and any(o['c'] for o in x['opts']):
        k=norm(x['q'])+'|'+'|'.join(sorted(norm(o['t']) for o in x['opts']))
        if k in mc:
            if x['src'] not in mc[k]['src']: mc[k]['src'].append(x['src'])
            if x.get('note') and not mc[k].get('note'): mc[k]['note']=x['note']
        else:
            mc[k]={'q':x['q'],'opts':[{'t':o['t'],'c':bool(o['c'])} for o in x['opts']],'src':[x['src']]}
            if x.get('note'): mc[k]['note']=x['note']
    elif x.get('answer'):
        k=norm(x['q'])+'|'+norm(x['answer'])
        if k in ao:
            if x['src'] not in ao[k]['src']: ao[k]['src'].append(x['src'])
        else: ao[k]={'q':x['q'],'answer':x['answer'],'src':[x['src']]}
    else: dropped+=1
mcq=set(norm(v['q']) for v in mc.values())
out=list(mc.values())+[v for v in ao.values() if norm(v['q']) not in mcq]
# Len dôležité otázky: z rokov 2025/26 alebo opakujúce sa vo viacerých zdrojoch (ALL=1 = všetky)
if not __import__('os').environ.get('ALL'):
    out=[v for v in out if len(v['src'])>=2 or any('2025' in s for s in v['src'])]
    out=[v for v in out if 'opts' in v]   # len otázky s možnosťami (ako na teste)
import hashlib
for v in out:   # stabilné ID podľa obsahu, aby sa pri pregenerovaní nestratil postup
    v['id']=hashlib.sha1((norm(v['q'])+'|'+'|'.join(sorted(norm(o['t']) for o in v['opts']))).encode()).hexdigest()[:8]
assert len(set(v['id'] for v in out))==len(out)
print(len(out),'questions (',sum(1 for v in out if 'opts' in v),'MC ); dropped',dropped, file=sys.stderr)
json.dump(out,open(sys.argv[2],'w'),ensure_ascii=False,indent=1)
