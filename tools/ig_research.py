#!/usr/bin/env python3
"""Read-only IG competitor research: hashtag top/recent media + business_discovery of public pro accounts.
Reads research/request.json {"hashtags":[...], "accounts":[...]} -> research/ig_research_<utc>.json (no token in output)."""
import os, json, time, urllib.parse, urllib.request
IG = '17841439656187228'; G = 'https://graph.facebook.com/v21.0'
def call(path, p):
    p = dict(p); p['access_token'] = os.environ['IG_TOKEN']
    try: return json.load(urllib.request.urlopen(f'{G}/{path}?' + urllib.parse.urlencode(p), timeout=60))
    except urllib.error.HTTPError as e:
        try: return {'error': json.load(e).get('error', {}).get('message', str(e))}
        except Exception: return {'error': str(e)}
rq = json.load(open('research/request.json')); out = {'when': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'hashtags': {}, 'accounts': {}}
MF = 'id,caption,media_type,like_count,comments_count,permalink,timestamp,media_url'
for h in rq.get('hashtags', []):
    r = call('ig_hashtag_search', {'user_id': IG, 'q': h}); hid = (r.get('data') or [{}])[0].get('id')
    if not hid: out['hashtags'][h] = {'error': r.get('error', 'not found')}; continue
    d = {}
    for kind in ('top_media', 'recent_media'):
        m = call(f'{hid}/{kind}', {'user_id': IG, 'fields': MF, 'limit': 50}); d[kind] = m.get('data', m)
    out['hashtags'][h] = d; time.sleep(1)
for a in rq.get('accounts', []):
    f = f'business_discovery.username({a}){{username,name,followers_count,media_count,media.limit(40){{caption,media_type,media_product_type,like_count,comments_count,view_count,permalink,timestamp,media_url}}}}'
    r = call(IG, {'fields': f})
    if 'error' in r: r = call(IG, {'fields': f.replace('view_count,', '')})
    out['accounts'][a] = r.get('business_discovery', r); time.sleep(1)
os.makedirs('research', exist_ok=True)
json.dump(out, open(f"research/ig_research_{time.strftime('%Y-%m-%d_%H%M', time.gmtime())}.json", 'w'), ensure_ascii=False, indent=1)
print('hashtags', {k: (len(v.get('top_media', [])) if isinstance(v.get('top_media'), list) else v) for k, v in out['hashtags'].items()})
print('accounts', {k: (v.get('followers_count') if 'followers_count' in v else v.get('error')) for k, v in out['accounts'].items()})
