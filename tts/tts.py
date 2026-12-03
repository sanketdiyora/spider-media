"""Free Microsoft neural TTS (edge-tts) run on GitHub Actions (the session container can't reach the endpoint).
For every tts/req/*.json without tts/out/<name>/done: {"name","voice","rate","pitch","text"}.
Text is split into sentence chunks (more reliable); each chunk -> tts/out/<name>/NN.mp3 + NN.words.json (word timings in s, per chunk). Retries per chunk."""
import asyncio, glob, json, os, re, time
import edge_tts
def chunks(t, n=260):
    parts = re.split(r'(?<=[।?!.])\s+', t.strip()); out, cur = [], ''
    for p in parts:
        if cur and len(cur) + len(p) > n: out.append(cur); cur = p
        else: cur = (cur + ' ' + p).strip()
    return out + ([cur] if cur else [])
async def one(text, voice, rate, pitch, base):
    c = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch, boundary='WordBoundary')
    audio = bytearray(); words = []
    async for ch in c.stream():
        if ch['type'] == 'audio': audio += ch['data']
        elif ch['type'] == 'WordBoundary': words.append({'w': ch['text'], 't0': ch['offset'] / 1e7, 't1': (ch['offset'] + ch['duration']) / 1e7})
    assert audio
    open(base + '.mp3', 'wb').write(audio); json.dump(words, open(base + '.words.json', 'w'), ensure_ascii=False)
for f in sorted(glob.glob('tts/req/*.json')):
    r = json.load(open(f)); d = f"tts/out/{r['name']}"
    if os.path.exists(d + '/done'): continue
    os.makedirs(d, exist_ok=True)
    # optional per-line prosody: "segments": [{"text","rate","pitch"}] -> one chunk per segment
    segs = r.get('segments') or [{'text': t} for t in chunks(r['text'])]; cs = [g['text'] for g in segs]
    for i, g in enumerate(segs):
        t = g['text']; base = f'{d}/{i:02d}'
        if os.path.exists(base + '.mp3'): continue
        for k in range(6):
            try: asyncio.run(one(t, r.get('voice', 'hi-IN-MadhurNeural'), g.get('rate', r.get('rate', '+0%')), g.get('pitch', r.get('pitch', '+0Hz')), base)); break
            except Exception as e: print('retry', r['name'], i, k, type(e).__name__); time.sleep(5 + 5 * k)
        else: raise SystemExit('TTS failed ' + r['name'])
    json.dump(cs, open(d + '/chunks.json', 'w'), ensure_ascii=False); open(d + '/done', 'w').write('ok'); print('TTS', r['name'], len(cs))
