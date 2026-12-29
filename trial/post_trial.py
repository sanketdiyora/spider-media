"""Publish ONE reel strictly as an Instagram trial reel. No fallback to a normal reel. usage: IG_TOKEN=... python3 trial/post_trial.py <name>"""
import os,sys,json,time,urllib.request,urllib.parse,urllib.error
IG='17841439656187228'; G='https://graph.facebook.com/v21.0'; RAW='https://raw.githubusercontent.com/sanketdiyora/spider-media/main/'
D=os.path.dirname(os.path.abspath(__file__)); name=sys.argv[1]; assert name.replace('_','').isalnum()
done=f'{D}/done_{name}.json'
if os.path.exists(done): print('SKIP: already done'); sys.exit(0)
def call(p,q=None,m='GET'):
    d=urllib.parse.urlencode({**(q or {}),'access_token':os.environ['IG_TOKEN']}).encode()
    try: return json.loads(urllib.request.urlopen(urllib.request.Request(f'{G}/{p}'+('?'+d.decode() if m=='GET' else ''),data=None if m=='GET' else d,method=m),timeout=120).read())
    except urllib.error.HTTPError as e:
        b=json.loads(e.read() or b'{}').get('error',{}); return {'error':{k:b.get(k) for k in('message','code','error_subcode','error_user_title','error_user_msg')}}
j=json.load(open(f'{D}/{name}.json')); cap=j['caption']
if any((x.get('caption') or '').strip()==cap for x in call(f'{IG}/media',{'fields':'caption','limit':'12'}).get('data',[])): print('SKIP: same caption already posted'); sys.exit(0)
c=call(f'{IG}/media',{'media_type':'REELS','video_url':RAW+j['video'],'cover_url':RAW+j['cover'],'caption':cap,'trial_params':json.dumps({'graduation_strategy':j.get('strategy','MANUAL')})},'POST')
if 'id' not in c: print('TRIAL REFUSED (nothing posted):',json.dumps(c)); sys.exit(1)
print('container ok')
for _ in range(60):
    s=call(c['id'],{'fields':'status_code,status'})
    if s.get('status_code')=='FINISHED': break
    if s.get('status_code') in('ERROR','EXPIRED') or 'error' in s: print('CONTAINER FAILED (nothing posted):',json.dumps(s)); sys.exit(1)
    time.sleep(8)
else: print('TIMEOUT (nothing posted)'); sys.exit(1)
p=call(f'{IG}/media_publish',{'creation_id':c['id']},'POST')
if 'id' not in p: print('PUBLISH REFUSED:',json.dumps(p)); sys.exit(1)
i=call(p['id'],{'fields':'permalink,media_product_type,timestamp'}); print('PUBLISHED AS TRIAL',json.dumps(i))
json.dump({'id':p['id'],**{k:i.get(k) for k in('permalink','timestamp')},'trial':True},open(done,'w'))
