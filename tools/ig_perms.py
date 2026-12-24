#!/usr/bin/env python3
"""Read-only: token kind, granted permission names, and whether comments can be read. Prints names/counts only, never tokens or people."""
import os, re, json, urllib.parse, urllib.request
def chk(name):
    T=os.environ.get(name,'').strip(); out={'secret':name,'set':bool(T)}
    if not T: return out
    igl=T.startswith('IG'); out['kind']='instagram-login' if igl else 'facebook-login'; G='https://graph.instagram.com/v21.0' if igl else 'https://graph.facebook.com/v21.0'
    def call(path, tok=None, **p):
        p['access_token']=tok or T
        try: return json.load(urllib.request.urlopen(f'{G}/{path}?'+urllib.parse.urlencode(p),timeout=60))
        except urllib.error.HTTPError as e:
            try: x=json.load(e).get('error',{}); return {'error':[x.get('code'),re.sub(r'\S{40,}','***',x.get('message',''))[:170]]}
            except Exception: return {'error':[e.code,'http']}
    if igl: r=call('me',fields='user_id,username'); out['me_ok']='username' in r; out['me_err']=r.get('error'); me='me'
    else:
        me='17841439656187228'; r=call('me/permissions'); out['perms']=sorted(x['permission'] for x in r.get('data',[]) if x.get('status')=='granted'); out['perm_err']=r.get('error')
        a=call('me/accounts',fields='id,tasks,instagram_business_account'); out['pages']=[[x.get('tasks'),(x.get('instagram_business_account') or {}).get('id')==me] for x in a.get('data',[])]; out['pages_err']=a.get('error')
        d=call('debug_token',input_token=T).get('data',{}); out['type']=d.get('type'); out['expires_at']=d.get('expires_at')
    m=call(f'{me}/media',fields='id,timestamp,comments_count',limit=6); out['media_err']=m.get('error'); out['read']=[]
    for x in m.get('data',[]):
        if (x.get('comments_count') or 0)<4: continue
        c=call(f"{x['id']}/comments",fields='id,text,username',limit=50); out['read'].append([x['timestamp'][:10],x['comments_count'],len(c.get('data',[])),sum('username' in y for y in c.get('data',[])),c.get('error')])
    return out
for n in ('IG_TOKEN','IG_DM_TOKEN'): print('PERMS '+json.dumps(chk(n)))
