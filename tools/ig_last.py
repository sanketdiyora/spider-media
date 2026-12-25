#!/usr/bin/env python3
"""Read-only, 1 call: time and comment count of the newest posts (is a trial reel listed?)."""
import os, json, urllib.request
r=json.load(urllib.request.urlopen('https://graph.facebook.com/v21.0/17841439656187228/media?fields=timestamp,comments_count,caption&limit=4&access_token='+os.environ['IG_TOKEN'].strip(),timeout=60))
print('LAST '+json.dumps([[x['timestamp'][:16],x.get('comments_count'),(x.get('caption') or '')[:14]] for x in r['data']]))

import sys; sys.path.insert(0,'tools'); import ig_autodm as a   # which word and which file the bot will use (counts only)
for x in r['data']:
    k=a.keyword(x.get('caption')); print('BOT',x['timestamp'][:16],k,[n for n in ('pdf','bot','guide') if k and a.CFG[n]==a.template(x.get('caption'),k)])
