#!/usr/bin/env python3
"""YouTube helper for GitHub Actions. Secret YT_CLIENT_JSON (Desktop OAuth client).
Refresh token is stored ENCRYPTED in yt/token.enc (repo is public) with key = sha256(client_secret).
  python3 yt/yt.py url            -> print consent URL (client_id is not secret)
  python3 yt/yt.py exchange CODE  -> exchange code, write yt/token.enc, print channel title
  python3 yt/yt.py upload FILE TITLE DESC_FILE -> upload a Short, print video id
  python3 yt/yt.py uploadlong FILE TITLE DESC_FILE [THUMB.jpg] -> upload a long-form video (+ thumbnail, non-fatal)
"""
import json, os, sys, hashlib, base64, subprocess, urllib.request, urllib.parse
D = os.path.dirname(os.path.abspath(__file__))
TOK = os.path.join(D, 'token.enc')
c = json.loads(os.environ['YT_CLIENT_JSON']); c = c.get('installed') or c.get('web') or c
CID, CS = c['client_id'], c['client_secret']
KEY = hashlib.sha256(('spider-yt|' + CS).encode()).hexdigest()
REDIR = 'http://localhost'
SCOPE = 'https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly https://www.googleapis.com/auth/youtube.force-ssl https://www.googleapis.com/auth/yt-analytics.readonly'

def post(url, data, headers=None):
    req = urllib.request.Request(url, data=urllib.parse.urlencode(data).encode(), headers=headers or {})
    try: return json.loads(urllib.request.urlopen(req, timeout=60).read())
    except urllib.error.HTTPError as e: sys.exit('HTTP %s %s' % (e.code, e.read()[:300]))

def enc(s):
    return subprocess.run(['openssl','enc','-aes-256-cbc','-pbkdf2','-a','-A','-pass','pass:'+KEY], input=s.encode(), capture_output=True, check=True).stdout.decode()
def dec(s):
    return subprocess.run(['openssl','enc','-d','-aes-256-cbc','-pbkdf2','-a','-A','-pass','pass:'+KEY], input=s.encode(), capture_output=True, check=True).stdout.decode()

def access():
    rt = dec(open(TOK).read().strip())
    r = post('https://oauth2.googleapis.com/token', {'client_id':CID,'client_secret':CS,'refresh_token':rt,'grant_type':'refresh_token'})
    return r['access_token']

def channel(at):
    req = urllib.request.Request('https://www.googleapis.com/youtube/v3/channels?part=snippet&mine=true', headers={'Authorization':'Bearer '+at})
    j = json.loads(urllib.request.urlopen(req, timeout=60).read())
    return [i['snippet']['title'] + ' ' + i['snippet'].get('customUrl','') for i in j.get('items',[])]

cmd = sys.argv[1]
if cmd == 'url':
    print('AUTH_URL https://accounts.google.com/o/oauth2/v2/auth?' + urllib.parse.urlencode({'client_id':CID,'redirect_uri':REDIR,'response_type':'code','scope':SCOPE,'access_type':'offline','prompt':'consent'}))
elif cmd == 'exchange':
    code = sys.argv[2]
    if code.startswith('http'): code = urllib.parse.parse_qs(urllib.parse.urlparse(code).query)['code'][0]
    r = post('https://oauth2.googleapis.com/token', {'code':code,'client_id':CID,'client_secret':CS,'redirect_uri':REDIR,'grant_type':'authorization_code'})
    if 'refresh_token' not in r: sys.exit('no refresh_token in response: ' + ','.join(r.keys()))
    open(TOK,'w').write(enc(r['refresh_token']) + '\n')
    print('TOKEN SAVED; channel:', channel(r['access_token']))
elif cmd == 'check':
    print('CHANNEL', channel(access()))
elif cmd == 'upload':
    f, title, desc = sys.argv[2], sys.argv[3][:100], open(sys.argv[4]).read()[:4900]
    at = access()
    meta = {'snippet':{'title':title,'description':desc,'categoryId':'27','tags':['forex','trading','shorts']},
            'status':({'privacyStatus':'private','publishAt':sys.argv[5],'selfDeclaredMadeForKids':False} if len(sys.argv) > 5 and sys.argv[5] else {'privacyStatus':'public','selfDeclaredMadeForKids':False})}
    req = urllib.request.Request('https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status',
        data=json.dumps(meta).encode(), headers={'Authorization':'Bearer '+at,'Content-Type':'application/json; charset=UTF-8',
        'X-Upload-Content-Type':'video/mp4','X-Upload-Content-Length':str(os.path.getsize(f))})
    try: loc = urllib.request.urlopen(req, timeout=60).headers['Location']
    except urllib.error.HTTPError as e: sys.exit('init HTTP %s %s' % (e.code, e.read()[:400]))
    up = urllib.request.Request(loc, data=open(f,'rb').read(), method='PUT', headers={'Content-Type':'video/mp4'})
    try: j = json.loads(urllib.request.urlopen(up, timeout=600).read())
    except urllib.error.HTTPError as e: sys.exit('upload HTTP %s %s' % (e.code, e.read()[:400]))
    print('YT_UPLOADED', j['id'], j.get('status',{}).get('privacyStatus'))
elif cmd == 'uploadlong':
    f, title, desc = sys.argv[2], sys.argv[3][:100], open(sys.argv[4]).read()[:4900]
    at = access()
    meta = {'snippet':{'title':title,'description':desc,'categoryId':'27','defaultLanguage':'hi','defaultAudioLanguage':'hi',
            'tags':(json.loads(sys.argv[7]) if len(sys.argv) > 7 and sys.argv[7] else ['order flow','orderflow','order flow hindi','trading hindi','forex hindi','volume profile','footprint chart','price action','spider trades'])},
            'status':({'privacyStatus':'private','publishAt':sys.argv[6],'selfDeclaredMadeForKids':False} if len(sys.argv) > 6 and sys.argv[6] else {'privacyStatus':'public','selfDeclaredMadeForKids':False})}
    req = urllib.request.Request('https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status',
        data=json.dumps(meta).encode(), headers={'Authorization':'Bearer '+at,'Content-Type':'application/json; charset=UTF-8',
        'X-Upload-Content-Type':'video/mp4','X-Upload-Content-Length':str(os.path.getsize(f))})
    try: loc = urllib.request.urlopen(req, timeout=60).headers['Location']
    except urllib.error.HTTPError as e: sys.exit('init HTTP %s %s' % (e.code, e.read()[:400]))
    up = urllib.request.Request(loc, data=open(f,'rb').read(), method='PUT', headers={'Content-Type':'video/mp4'})
    try: j = json.loads(urllib.request.urlopen(up, timeout=900).read())
    except urllib.error.HTTPError as e: sys.exit('upload HTTP %s %s' % (e.code, e.read()[:400]))
    print('YT_UPLOADED', j['id'], j.get('status',{}).get('privacyStatus'))
    if len(sys.argv) > 5 and os.path.exists(sys.argv[5]):
        th = urllib.request.Request('https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId=' + j['id'] + '&uploadType=media',
            data=open(sys.argv[5],'rb').read(), method='POST', headers={'Authorization':'Bearer '+at,'Content-Type':'image/jpeg'})
        try: urllib.request.urlopen(th, timeout=120).read(); print('THUMB_OK')
        except urllib.error.HTTPError as e: print('THUMB_FAILED HTTP %s %s' % (e.code, e.read()[:300].decode('utf8','replace')))

def api(method, url, body=None, ctype='application/json; charset=UTF-8', raw=None):
    at = access()
    req = urllib.request.Request(url, data=raw if raw is not None else (json.dumps(body).encode() if body is not None else None), method=method, headers={'Authorization':'Bearer '+at,'Content-Type':ctype})
    try: return json.loads(urllib.request.urlopen(req, timeout=180).read() or b'{}')
    except urllib.error.HTTPError as e: sys.exit('HTTP %s %s' % (e.code, e.read()[:400].decode('utf8','replace')))
if cmd == 'playlist':     # playlist TITLE DESC -> PLAYLIST <id>
    j = api('POST','https://www.googleapis.com/youtube/v3/playlists?part=snippet,status',{'snippet':{'title':sys.argv[2],'description':sys.argv[3],'defaultLanguage':'hi'},'status':{'privacyStatus':'public'}})
    print('PLAYLIST', j['id'])
elif cmd == 'plitem':     # plitem PLAYLIST VIDEO
    j = api('POST','https://www.googleapis.com/youtube/v3/playlistItems?part=snippet',{'snippet':{'playlistId':sys.argv[2],'resourceId':{'kind':'youtube#video','videoId':sys.argv[3]}}})
    print('PLITEM_OK', j.get('id','')[:12])
elif cmd == 'plremove':   # plremove PLAYLIST VIDEO -> remove that video from the playlist
    j = api('GET','https://www.googleapis.com/youtube/v3/playlistItems?part=snippet&maxResults=50&playlistId=' + sys.argv[2])
    ids = [i['id'] for i in j.get('items',[]) if i['snippet']['resourceId'].get('videoId') == sys.argv[3]]
    for i in ids: api('DELETE','https://www.googleapis.com/youtube/v3/playlistItems?id=' + i)
    print('PLREMOVE_OK', sys.argv[3], len(ids))
elif cmd == 'plpos':      # plpos PLAYLIST VIDEO POS -> move that video to position POS (0-based)
    j = api('GET','https://www.googleapis.com/youtube/v3/playlistItems?part=snippet&maxResults=50&playlistId=' + sys.argv[2])
    it = [i for i in j.get('items',[]) if i['snippet']['resourceId'].get('videoId') == sys.argv[3]]
    if not it: sys.exit('PLPOS: video not in playlist')
    i = it[0]; api('PUT','https://www.googleapis.com/youtube/v3/playlistItems?part=snippet',{'id':i['id'],'snippet':{'playlistId':sys.argv[2],'resourceId':i['snippet']['resourceId'],'position':int(sys.argv[4])}})
    print('PLPOS_OK', sys.argv[3], sys.argv[4])
elif cmd == 'pllist':     # pllist PLAYLIST -> video ids in order
    j = api('GET','https://www.googleapis.com/youtube/v3/playlistItems?part=snippet&maxResults=50&playlistId=' + sys.argv[2])
    print('PLLIST', ' '.join(i['snippet']['resourceId'].get('videoId','') for i in j.get('items',[])))
elif cmd == 'caption':    # caption VIDEO LANG NAME FILE.srt
    b = 'spiderbound7f3a'; meta = json.dumps({'snippet':{'videoId':sys.argv[2],'language':sys.argv[3],'name':sys.argv[4],'isDraft':False}})
    raw = ('--%s\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n%s\r\n--%s\r\nContent-Type: application/octet-stream\r\n\r\n' % (b, meta, b)).encode() + open(sys.argv[5],'rb').read() + ('\r\n--%s--\r\n' % b).encode()
    j = api('POST','https://www.googleapis.com/upload/youtube/v3/captions?uploadType=multipart&part=snippet', ctype='multipart/related; boundary=' + b, raw=raw)
    print('CAPTION_OK', j.get('id','')[:12])
elif cmd == 'thumb':      # thumb VIDEO FILE.jpg
    api('POST','https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId=' + sys.argv[2] + '&uploadType=media', ctype='image/jpeg', raw=open(sys.argv[3],'rb').read())
    print('THUMB_OK')
elif cmd == 'vprivate':   # vprivate VIDEO  (hide a duplicate, reversible)
    at = access(); body = json.dumps({'id': sys.argv[2], 'status': {'privacyStatus': 'private', 'selfDeclaredMadeForKids': False}}).encode()   # no publishAt -> schedule cleared
    req = urllib.request.Request('https://www.googleapis.com/youtube/v3/videos?part=status', data=body, method='PUT', headers={'Authorization':'Bearer '+at, 'Content-Type':'application/json'})
    j = json.loads(urllib.request.urlopen(req, timeout=60).read()); print('VPRIVATE_OK', j['id'], j['status'].get('privacyStatus'), 'publishAt=' + str(j['status'].get('publishAt')))
elif cmd == 'vunsched':   # vunsched VIDEO  (private AND drop the scheduled publishAt; if YouTube keeps it, park it at 2030 so it never goes live)
    st = {'privacyStatus': 'private', 'selfDeclaredMadeForKids': False, 'publishAt': None}
    j = api('PUT','https://www.googleapis.com/youtube/v3/videos?part=status',{'id': sys.argv[2], 'status': st})
    if j['status'].get('publishAt'):
        st['publishAt'] = '2030-01-01T00:00:00Z'
        j = api('PUT','https://www.googleapis.com/youtube/v3/videos?part=status',{'id': sys.argv[2], 'status': st})
    print('VUNSCHED_OK', j['id'], j['status'].get('privacyStatus'), 'publishAt=' + str(j['status'].get('publishAt')))
elif cmd == 'vsched':     # vsched VIDEO ISO_TIME  (private + scheduled publish at that time)
    j = api('PUT','https://www.googleapis.com/youtube/v3/videos?part=status',{'id': sys.argv[2], 'status': {'privacyStatus': 'private', 'selfDeclaredMadeForKids': False, 'publishAt': sys.argv[3]}})
    print('VSCHED_OK', j['id'], j['status'].get('privacyStatus'), 'publishAt=' + str(j['status'].get('publishAt')))
elif cmd == 'vpublic':    # vpublic VIDEO  (publish a private/scheduled video now)
    j = api('PUT','https://www.googleapis.com/youtube/v3/videos?part=status',{'id': sys.argv[2], 'status': {'privacyStatus': 'public', 'selfDeclaredMadeForKids': False}})
    print('VPUBLIC_OK', j['id'], j['status'].get('privacyStatus'))
elif cmd == 'stats':      # stats -> STATS <json>: channel totals + every PUBLIC video's views/likes/comments/duration (read-only)
    c = api('GET','https://www.googleapis.com/youtube/v3/channels?part=contentDetails,statistics&mine=true')['items'][0]
    up = c['contentDetails']['relatedPlaylists']['uploads']; ids = []; tok = ''
    while True:
        j = api('GET','https://www.googleapis.com/youtube/v3/playlistItems?part=contentDetails&maxResults=50&playlistId=' + up + ('&pageToken=' + tok if tok else ''))
        ids += [i['contentDetails']['videoId'] for i in j.get('items',[])]; tok = j.get('nextPageToken','')
        if not tok: break
    vids = []
    for k in range(0, len(ids), 50):
        j = api('GET','https://www.googleapis.com/youtube/v3/videos?part=snippet,statistics,contentDetails,status&id=' + ','.join(ids[k:k+50]))
        for i in j.get('items',[]):
            if i['status'].get('privacyStatus') != 'public': continue
            st = i.get('statistics',{})
            vids.append({'id':i['id'],'title':i['snippet']['title'],'at':i['snippet']['publishedAt'],'dur':i['contentDetails'].get('duration',''),'views':int(st.get('viewCount',0)),'likes':int(st.get('likeCount',0)),'comments':int(st.get('commentCount',0))})
    cs = c.get('statistics',{})
    print('STATS', json.dumps({'subs':cs.get('subscriberCount'),'views':cs.get('viewCount'),'videos':vids}, ensure_ascii=False, separators=(',',':')))
elif cmd == 'research':   # research QUERIES_JSON -> RESEARCH <json>: top public videos by views per query (read-only search)
    qs = json.loads(sys.argv[2]); seen = {}; P = urllib.parse.quote
    for q in qs:
        for dur in ('medium', 'long'):
            j = api('GET','https://www.googleapis.com/youtube/v3/search?part=snippet&type=video&maxResults=25&order=viewCount&relevanceLanguage=hi&regionCode=IN&videoDuration=' + dur + '&publishedAfter=2025-06-01T00:00:00Z&q=' + P(q))
            for i in j.get('items',[]): seen.setdefault(i['id']['videoId'], q)
    ids = list(seen); vids = []; chs = set()
    for k in range(0, len(ids), 50):
        j = api('GET','https://www.googleapis.com/youtube/v3/videos?part=snippet,statistics,contentDetails&id=' + ','.join(ids[k:k+50]))
        for i in j.get('items',[]):
            sn = i['snippet']; st = i.get('statistics',{}); chs.add(sn['channelId'])
            vids.append({'id':i['id'],'q':seen[i['id']],'title':sn['title'],'ch':sn['channelTitle'],'cid':sn['channelId'],'at':sn['publishedAt'][:10],'dur':i['contentDetails'].get('duration',''),'views':int(st.get('viewCount',0)),'likes':int(st.get('likeCount',0)),'comments':int(st.get('commentCount',0)),'thumb':(sn.get('thumbnails',{}).get('high') or {}).get('url','')})
    subs = {}; chs = list(chs)
    for k in range(0, len(chs), 50):
        j = api('GET','https://www.googleapis.com/youtube/v3/channels?part=statistics&id=' + ','.join(chs[k:k+50]))
        for i in j.get('items',[]): subs[i['id']] = int(i.get('statistics',{}).get('subscriberCount',0) or 0)
    for v in vids: v['subs'] = subs.get(v['cid'], 0)
    print('RESEARCH', json.dumps(vids, ensure_ascii=False, separators=(',',':')))
elif cmd == 'vdelete':    # vdelete VIDEO  (PERMANENT; refuses unless the video is private)
    j = api('GET','https://www.googleapis.com/youtube/v3/videos?part=status&id=' + sys.argv[2])
    if not j.get('items'): print('VDELETE_NOTFOUND', sys.argv[2])
    elif j['items'][0]['status'].get('privacyStatus') != 'private': print('VDELETE_REFUSED_NOT_PRIVATE', sys.argv[2])
    else:
        api('DELETE','https://www.googleapis.com/youtube/v3/videos?id=' + sys.argv[2]); print('VDELETE_OK', sys.argv[2])
elif cmd == 'watch':      # watch START END -> WATCH <json>: channel watch minutes / views / subs gained (YouTube Analytics, read-only)
    j = api('GET','https://youtubeanalytics.googleapis.com/v2/reports?ids=channel==MINE&startDate=' + sys.argv[2] + '&endDate=' + sys.argv[3] + '&metrics=estimatedMinutesWatched,views,subscribersGained,subscribersLost')
    j2 = api('GET','https://youtubeanalytics.googleapis.com/v2/reports?ids=channel==MINE&startDate=' + sys.argv[2] + '&endDate=' + sys.argv[3] + '&metrics=estimatedMinutesWatched,views&dimensions=creatorContentType')
    print('WATCH', json.dumps({'total': j.get('rows'), 'cols': [c['name'] for c in j.get('columnHeaders', [])], 'by_type': j2.get('rows')}, separators=(',',':')))
elif cmd == 'vavg':       # vavg START END -> VAVG <json>: per-video views, minutes, avg view duration/percentage, subs gained (read-only)
    j = api('GET','https://youtubeanalytics.googleapis.com/v2/reports?ids=channel==MINE&startDate=' + sys.argv[2] + '&endDate=' + sys.argv[3] + '&dimensions=video&metrics=views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained&sort=-estimatedMinutesWatched&maxResults=200')
    print('VAVG', json.dumps(j.get('rows'), separators=(',',':')))
elif cmd == 'vstatus':    # vstatus VIDEO
    at = access(); req = urllib.request.Request('https://www.googleapis.com/youtube/v3/videos?part=status,snippet,statistics&id=' + sys.argv[2], headers={'Authorization':'Bearer '+at})
    j = json.loads(urllib.request.urlopen(req, timeout=60).read()); i = j['items'][0]
    print('VSTATUS', i['status'].get('privacyStatus'), i['status'].get('uploadStatus'), i.get('statistics',{}).get('viewCount'))
