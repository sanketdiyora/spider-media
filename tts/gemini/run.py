"""Gemini TTS (free tier) — emotional Hindi narration from a directed prompt. Key only from env GEMINI_KEY (GitHub secret).
Reads tts/gemini/req.json {"name","voices":[...],"style","lines":[[cue,text],...]} -> tts/gemini/out/<name>_<voice>.wav"""
import json, os, base64, wave, urllib.request, time
K = os.environ['GEMINI_KEY']; B = 'https://generativelanguage.googleapis.com/v1beta'
def get(u): return json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'x-goog-api-key': K}), timeout=60))
names = [m['name'] for m in get(B + '/models?pageSize=200')['models'] if 'tts' in m['name']]
print('tts models:', names)
model = sorted(names, key=lambda n: ('pro' in n, n))[-1] if names else 'models/gemini-2.5-flash-preview-tts'
pref = [n for n in names if 'flash' in n]; model = sorted(pref)[-1] if pref else model
RQ = json.load(open(os.environ.get('REQ', 'tts/gemini/req.json'))); RQ = RQ if isinstance(RQ, list) else [RQ]
os.makedirs('tts/gemini/out', exist_ok=True)
for r, v in [(r, v) for r in RQ for v in r['voices']]:
    if r.get('mode') == 'notes':      # emotions only in DIRECTOR'S NOTES, transcript stays clean (inline tags got read aloud)
        notes = '\n'.join(f'- Line {i + 1}: {c or "natural"}' for i, (c, t) in enumerate(r['lines']))
        trans = '\n'.join(t for c, t in r['lines'])
        prompt = (r['style'] + "\n\n### DIRECTOR'S NOTES (performance guidance only - NEVER speak these words)\n" + notes +
                  "\n\n### TRANSCRIPT (speak ONLY these lines, exactly, in order)\n" + trans)
    else:
        script = '\n'.join(f'[{c}] {t}' if c else t for c, t in r['lines'])
        prompt = r['style'] + '\n\n' + script
    out = f"tts/gemini/out/{r['name']}_{v}.wav"
    if os.path.exists(out) and not r.get('force'): continue
    body = {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"responseModalities": ["AUDIO"],
            "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": v}}}}}
    for k in range(3):
        try:
            req = urllib.request.Request(f'{B}/{model}:generateContent', data=json.dumps(body).encode(), headers={'x-goog-api-key': K, 'Content-Type': 'application/json'})
            d = json.load(urllib.request.urlopen(req, timeout=600)); break
        except urllib.error.HTTPError as e: print('http', e.code, e.read()[:300]); time.sleep(25)
    else: continue
    pcm = base64.b64decode(d['candidates'][0]['content']['parts'][0]['inlineData']['data'])
    with wave.open(out, 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(pcm)
    print('ok', model, v, len(pcm) / 48000, 's', flush=True); time.sleep(22)
open('tts/gemini/out/done', 'w').write(model)
