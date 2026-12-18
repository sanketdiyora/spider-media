#!/usr/bin/env python3
"""Gemini image gen: REQ json [{name, prompt}] -> tts/gemini/img/<name>.png. Picks an image-output model."""
import json, os, base64, urllib.request, time
K = os.environ['GEMINI_KEY']; B = 'https://generativelanguage.googleapis.com/v1beta'
def get(u): return json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'x-goog-api-key': K}), timeout=60))
POLL = os.environ.get('MODEL','').startswith('poll')
if POLL:
    import urllib.parse
    RQ = json.load(open(os.environ['REQ'])); os.makedirs('tts/gemini/img', exist_ok=True)
    for i, r in enumerate(RQ):
        out = f"tts/gemini/img/{r['name']}.png"
        if os.path.exists(out) and not r.get('force'): continue
        for host in ['https://image.pollinations.ai/prompt/', 'https://gen.pollinations.ai/image/']:
            u = host + urllib.parse.quote(r['prompt'][:1800]) + f"?width=768&height=1365&model=flux&nologo=true&seed={r.get('seed', 42)}"
            try:
                b = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=240).read()
                if len(b) > 20000: open(out, 'wb').write(b); print('ok', r['name'], host, len(b), flush=True); break
                print('small', host, b[:200])
            except Exception as e: print('err', host, str(e)[:300], flush=True)
        time.sleep(6)
    raise SystemExit
names = [m['name'] for m in get(B + '/models?pageSize=200')['models'] if 'image' in m['name'] and 'generateContent' in m.get('supportedGenerationMethods', [])]
print('image models:', names)
pref = [n for n in names if 'flash' in n and 'image' in n] or names; model = os.environ.get('MODEL') or sorted(pref)[-1]
print('using', model)
RQ = json.load(open(os.environ['REQ'])); os.makedirs('tts/gemini/img', exist_ok=True)
for r in RQ:
    out = f"tts/gemini/img/{r['name']}.png"
    if os.path.exists(out) and not r.get('force'): continue
    body = {"contents": [{"parts": [{"text": r['prompt']}]}], "generationConfig": {"responseModalities": ["TEXT", "IMAGE"], "imageConfig": {"aspectRatio": r.get('ar', '9:16')}}}
    for k in range(3):
        try:
            req = urllib.request.Request(f'{B}/{model}:generateContent', data=json.dumps(body).encode(), headers={'x-goog-api-key': K, 'Content-Type': 'application/json'})
            d = json.load(urllib.request.urlopen(req, timeout=300)); break
        except urllib.error.HTTPError as e:
            msg = e.read()[:1500]; print('http', e.code, msg)
            if e.code == 400 and b'imageConfig' in msg: body['generationConfig'].pop('imageConfig', None)
            time.sleep(15)
        except Exception as e: print('err', e); time.sleep(15)
    else: continue
    parts = d['candidates'][0]['content']['parts']; img = [p for p in parts if 'inlineData' in p]
    if not img: print('no image', r['name'], str(parts)[:200]); continue
    open(out, 'wb').write(base64.b64decode(img[0]['inlineData']['data'])); print('ok', r['name'], flush=True); time.sleep(4)
