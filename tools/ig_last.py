#!/usr/bin/env python3
"""Read-only, 1 call: time and comment count of the newest posts (is a trial reel listed?)."""
import os, json, urllib.request
r=json.load(urllib.request.urlopen('https://graph.facebook.com/v21.0/17841439656187228/media?fields=timestamp,comments_count,caption&limit=4&access_token='+os.environ['IG_TOKEN'].strip(),timeout=60))
print('LAST '+json.dumps([[x['timestamp'][:16],x.get('comments_count'),(x.get('caption') or '')[:14]] for x in r['data']]))
