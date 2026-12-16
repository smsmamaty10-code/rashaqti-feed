#!/usr/bin/env python3
# يقرأ RSS العام ليوتيوب (من غير أي مفتاح) للقنوات في channels.json ويكتب feed.json
import json, re, urllib.request, datetime, os, xml.etree.ElementTree as ET
H={'User-Agent':'Mozilla/5.0 (rashaqti-feed)'}
NS={'a':'http://www.w3.org/2005/Atom','yt':'http://www.youtube.com/xml/schemas/2015','m':'http://search.yahoo.com/mrss/'}
CATS=[('warmup',['warm up','warm-up','warmup','إحماء']),('walk',['walk','steps','مشي']),('yoga',['yoga','يوغا','يوجا','stretch','mobility','flexib','إطالة','مرونة','flow','pilates']),('zumba',['zumba','زومبا','dance','رقص','cardio','كارديو','aerobic','hiit','tabata','combat','boxing']),('strength',['strength','مقاومة','dumbbell','toning','squat','core','abs','legs','arms','glute','full body','push'])]
cfg=json.load(open('channels.json',encoding='utf-8'))
def get(u,method='GET'):
    r=urllib.request.Request(u,headers=H,method=method)
    class NR(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*a,**k): return None
    op=urllib.request.build_opener(NR)
    try:
        with op.open(r,timeout=20) as f: return f.status, f.read()
    except urllib.error.HTTPError as e: return e.code, b''
def is_short(v):
    try: s,_=get('https://www.youtube.com/shorts/'+v,'HEAD'); return s==200
    except Exception: return False
def cat(t,d):
    tl=t.lower()
    for c,ks in CATS:
        if any(k in tl for k in ks): return c
    return d
old={}
if os.path.exists('feed.json'):
    try:
        for it in json.load(open('feed.json',encoding='utf-8')).get('items',[]): old[it['id']]=it
    except Exception: pass
known_short=set()
if os.path.exists('shorts_seen.json'):
    try: known_short=set(json.load(open('shorts_seen.json')))
    except Exception: pass
items=dict(old); log=[]
for ch in cfg['channels']:
    try:
        s,b=get('https://www.youtube.com/feeds/videos.xml?channel_id='+ch['id'])
        if s!=200: log.append(ch['name']+': http '+str(s)); continue
        root=ET.fromstring(b); n=0
        for e in root.findall('a:entry',NS):
            v=e.findtext('yt:videoId',namespaces=NS); t=(e.findtext('a:title',namespaces=NS) or '').strip()
            d=e.findtext('a:published',namespaces=NS) or ''
            if not v or not re.fullmatch(r'[\w-]{11}',v) or v in items or v in known_short: continue
            tl=t.lower()
            if '#shorts' in tl or any(k in tl for k in cfg['block']): continue
            if not any(k in tl for k in cfg['need']): continue
            if n>=cfg['perChannel']: break
            if is_short(v): known_short.add(v); continue
            items[v]={'id':v,'t':t[:120],'ch':ch['name'],'g':ch['g'],'cat':cat(t,ch['cat']),'d':d[:10]}; n+=1
        log.append(ch['name']+': +'+str(n))
    except Exception as ex: log.append(ch['name']+': err '+str(ex)[:80])
allowed={c['name'] for c in cfg['channels']}
blk=cfg['block']
A=sorted([x for x in items.values() if x['ch'] in allowed and not any(k in x['t'].lower() for k in blk)],key=lambda x:x['d'],reverse=True)
L=[x for x in A if x['g']=='f'][:cfg['keep']]+[x for x in A if x['g']=='m'][:cfg['keep']]
out={'v':1,'updated':datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'),'count':len(L),'items':L}
json.dump(out,open('feed.json','w',encoding='utf-8'),ensure_ascii=False,indent=0)
json.dump(sorted(known_short)[-500:],open('shorts_seen.json','w'))
print('\n'.join(log)); print('items',len(L))
