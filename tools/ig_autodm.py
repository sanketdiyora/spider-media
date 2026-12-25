#!/usr/bin/env python3
"""Comment keyword -> one private reply (DM) + a short public reply, for @spider.trades own posts.
The keyword is read from the reel's own caption: Comment "TIME". Token: secret IG_DM_TOKEN.
MODE=dry (default) only counts; MODE=live sends. ONLY=<comment text user> limits a live run to one username (test).
The repo and its logs are public: print counts only, never usernames, comment text or tokens. State = salted hashes."""
import os, re, json, difflib, time, random, hashlib, urllib.parse, urllib.request, urllib.error
from datetime import datetime, timezone
T=os.environ.get('IG_DM_TOKEN','').strip(); IGL=T.startswith('IG')   # IG... = Instagram-login token (no Page needed); EAA... = Facebook-login token
IG='me' if IGL else '17841439656187228'; G='https://graph.instagram.com/v21.0' if IGL else 'https://graph.facebook.com/v21.0'; MODE=os.environ.get('MODE','dry'); ONLY=os.environ.get('ONLY','').strip().lstrip('@').lower()
CAP=int(os.environ.get('CAP','60')); ST='autodm/state.json'; CFG=json.load(open('autodm/messages.json'))
N=[0]; USE=[0]; MAXUSE=75     # stop sending when the app has used this % of Meta's hourly allowance (posting and insights share it)
def call(path, p=None, post=False, tok=None):
    q=dict(p or {}); q['access_token']=tok or T; d=urllib.parse.urlencode(q)
    try:
        resp=urllib.request.urlopen(f'{G}/{path}', d.encode(), timeout=60) if post else urllib.request.urlopen(f'{G}/{path}?{d}', timeout=60); N[0]+=1
        try: USE[0]=max([USE[0]]+[v for v in json.loads(resp.headers.get('x-app-usage') or '{}').values() if isinstance(v,(int,float))])
        except Exception: pass
        return json.load(resp)
    except urllib.error.HTTPError as e:
        try: x=json.load(e).get('error',{}); return {'error':{'code':x.get('code'),'sub':x.get('error_subcode'),'msg':re.sub(r'\S{40,}','***',x.get('message',''))[:140]}}
        except Exception: return {'error':{'code':e.code,'sub':None,'msg':'http'}}
    except Exception as e: return {'error':{'code':-1,'sub':None,'msg':type(e).__name__}}
def is_flow(c): return bool(re.search(r'order\s*flow',c or '',re.I)) and not re.search(r'Day\s*\d+\s*/\s*30',c or '')
def keyword(caption):
    c=caption or ''
    m=re.search(r'comment\s*(?:karo|kare|kar)?\s*[:,]?\s*["“”\'‘’]\s*([A-Za-z0-9]+(?: [A-Za-z0-9]+)?)\s*["“”\'’]', c, re.I) or re.search(r'(?i:comment)\s*(?i:karo|kare|kar)?\s*[:,]?\s*([A-Z0-9]{3,20}(?: FLOW)?)\b', c)   # quotes are optional when the word is in capitals
    if m: return m.group(1).upper().replace(' ','')
    return 'ORDERFLOW' if is_flow(c) and re.search('comment',c,re.I) else None
def match(text, kw, flow=False):
    words=re.findall(r'[a-z0-9]+',(text or '').lower()); k=kw.lower()
    if flow:   # Order Flow reels: FLOW, ORDERFLOW, ORDER FLOW and small typos all mean the guide
        w2=words+[a+b for a,b in zip(words,words[1:])]
        if 'flow' in words or any(difflib.SequenceMatcher(None,w,'orderflow').ratio()>=.82 for w in w2): return True
    return any(w==k or w==k+'s' or (len(k)>=4 and (w.startswith(k) or k.startswith(w) and len(w)>=len(k)-1)) for w in words)
def template(caption, kw):   # the reel's caption decides the file, so every reel can use its own keyword
    c=caption or ''
    if kw=='BOT': return CFG['bot']
    if re.search(r'Day\s*\d+\s*/\s*30',c): return CFG['pdf']
    return CFG['guide'] if re.search(r'order\s*flow',c,re.I) else CFG['pdf']
def h(*a): return hashlib.sha256(('spdm|'+'|'.join(a)).encode()).hexdigest()[:20]
def pages(path, p):
    r=call(path,p); n=0
    while True:
        if 'error' in r: yield {'_error':r['error']}; return
        yield from r.get('data',[])
        nx=r.get('paging',{}).get('cursors',{}).get('after'); n+=1
        if not nx or 'next' not in r.get('paging',{}) or n>60: return
        r=call(path,{**p,'after':nx})
def run():
    done=set(json.load(open(ST))) if os.path.exists(ST) else set(); start=len(done); stat=dict(reels=0,comments=0,matched=0,todo=0,sent=0,replied=0,failed=0); errs={}
    pg={'id':'me','access_token':T} if IGL else None
    for acc in ([] if IGL else pages('me/accounts',{'fields':'id,access_token,instagram_business_account','limit':50})):
        if '_error' in acc: print('PAGE_ERR',acc['_error']); break
        if (acc.get('instagram_business_account') or {}).get('id')==IG: pg=acc
    if not pg: print('NO_PAGE: token cannot see the Page linked to the account'); return 2
    now=time.time(); fatal=False
    for m in pages(f'{IG}/media',{'fields':'id,caption,timestamp,comments_count','limit':25}):
        if '_error' in m: print('MEDIA_ERR',m['_error']); return 2
        if now-datetime.strptime(m['timestamp'],'%Y-%m-%dT%H:%M:%S%z').timestamp()>7*86400: break
        kw=keyword(m.get('caption'))
        if not kw or not m.get('comments_count'): continue
        stat['reels']+=1; day=re.search(r'Day\s*(\d+)\s*/\s*30',m.get('caption') or ''); tpl=template(m.get('caption'),kw); flow=kw!='BOT' and is_flow(m.get('caption'))
        for c in pages(f"{m['id']}/comments",{'fields':'id,text,timestamp,username,from','limit':100}):
            if '_error' in c: errs[str(c['_error'])]=errs.get(str(c['_error']),0)+1; break
            stat['comments']+=1; u=(c.get('username') or (c.get('from') or {}).get('username') or '').lower()
            if u=='spider.trades' or not (match(c.get('text'),kw,flow) or (ONLY and u==ONLY)): continue   # a one-person test accepts any comment
            stat['matched']+=1
            if now-datetime.strptime(c['timestamp'],'%Y-%m-%dT%H:%M:%S%z').timestamp()>6.9*86400: continue
            key,ku=h(c['id']),h(u or c['id'],m['id'])           # one DM per person per reel
            if key in done or ku in done: continue
            if ONLY and u!=ONLY: continue
            if kw in CFG.get('hold',[]): stat['held']=stat.get('held',0)+1; continue
            stat['todo']+=1
            if MODE!='live' or fatal or stat['sent']>=CAP or USE[0]>=MAXUSE: continue
            txt=tpl.replace('{topic}', f'Day {day.group(1)}' if day else kw)
            r=call(f"{IG}/messages",{'recipient':json.dumps({'comment_id':c['id']}),'message':json.dumps({'text':txt})},True,pg['access_token'])
            if 'error' in r:
                e=r['error']; errs[str(e)]=errs.get(str(e),0)+1; stat['failed']+=1
                if e['code'] in (3,4,10,17,32,190,200,230,613,-1) or stat['failed']>=5: fatal=True     # permission / rate limit: stop, retry next run
                continue
            done|={key,ku}; stat['sent']+=1; save(done)
            q=call(f"{c['id']}/replies",{'message':random.choice(CFG['public'])},True); stat['replied']+= 'error' not in q
            time.sleep(random.uniform(3,7))
    print('AUTODM',MODE,json.dumps(stat),'calls',N[0],'usage%',USE[0]); [print('ERR',n,k) for k,n in errs.items()]
    if len(done)!=start: save(done)
    return 0
def save(d): json.dump(sorted(d),open(ST,'w'))
if __name__=='__main__': raise SystemExit(run())
