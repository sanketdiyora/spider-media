#!/usr/bin/env python3
"""Read-only: which permission names the IG token has, and whether a page token is reachable. Prints names only, never tokens."""
import os, json, urllib.parse, urllib.request
G='https://graph.facebook.com/v21.0'
def call(path, **p):
    p['access_token']=os.environ['IG_TOKEN']
    try: return json.load(urllib.request.urlopen(f'{G}/{path}?'+urllib.parse.urlencode(p),timeout=60))
    except urllib.error.HTTPError as e:
        try: return {'error': json.load(e).get('error',{}).get('message','')[:160]}
        except Exception: return {'error': str(e)[:160]}
r=call('me/permissions'); out={'perms':sorted(x['permission'] for x in r.get('data',[]) if x.get('status')=='granted'),'err':r.get('error')}
me=call('me',fields='id'); out['me_is_page']=None
d=urllib.parse.urlencode({'x':1})
a=call('me/accounts',fields='name,tasks'); out['pages']=[{'tasks':x.get('tasks')} for x in a.get('data',[])]; out['pages_err']=a.get('error')
dbg=call('debug_token',input_token=os.environ['IG_TOKEN']); dd=dbg.get('data',{}); out['type']=dd.get('type'); out['expires_at']=dd.get('expires_at'); out['data_exp']=dd.get('data_access_expires_at'); out['scopes']=dd.get('scopes'); out['dbg_err']=dbg.get('error')
m=call('17841439656187228/media',fields='timestamp,comments_count',limit=8); out['cc']=[(x['timestamp'][:16],x.get('comments_count')) for x in m.get('data',[])]
print('PERMS '+json.dumps(out))
