#!/usr/bin/env python3
"""Sends nothing: calls the message endpoint with a comment id that does not exist, to see if the refusal is about permission or about the id."""
import os,re,json,urllib.parse,urllib.request
T=os.environ['IG_TOKEN'].strip(); G='https://graph.facebook.com/v21.0'; IG='17841439656187228'
def call(path,p,tok,post=False):
    d=urllib.parse.urlencode({**p,'access_token':tok})
    try: return json.load(urllib.request.urlopen(f'{G}/{path}',d.encode(),timeout=60) if post else urllib.request.urlopen(f'{G}/{path}?{d}',timeout=60))
    except urllib.error.HTTPError as e:
        x=json.load(e).get('error',{}); return {'code':x.get('code'),'sub':x.get('error_subcode'),'msg':re.sub(r'\S{40,}','***',x.get('message',''))[:220]}
pg=[a for a in call('me/accounts',{'fields':'id,access_token,instagram_business_account'},T)['data'] if (a.get('instagram_business_account') or {}).get('id')==IG][0]
body={'recipient':json.dumps({'comment_id':'17800000000000001'}),'message':json.dumps({'text':'probe'})}
for n,path,tok in (('page/page-token',pg['id'],pg['access_token']),('ig/page-token',IG,pg['access_token']),('ig/user-token',IG,T)): print('PROBE',n,json.dumps(call(path+'/messages',body,tok,True)))
print('PROBE conv',json.dumps({k:(len(v) if k=='data' else v) for k,v in call(pg['id']+'/conversations',{'platform':'instagram','fields':'id','limit':3},pg['access_token']).items() if k!='paging'}))
