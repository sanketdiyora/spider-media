"""Free Microsoft neural TTS (edge-tts) run on GitHub Actions (the session container can't reach the endpoint).
For every tts/req/*.json without a matching tts/out/<name>.mp3: {"name","voice","rate","pitch","text"} -> tts/out/<name>.mp3 + <name>.words.json (word timings, seconds)."""
import asyncio, glob, json, os
import edge_tts
async def one(r):
    c = edge_tts.Communicate(r['text'], r.get('voice', 'hi-IN-MadhurNeural'), rate=r.get('rate', '+0%'), pitch=r.get('pitch', '+0Hz'), boundary='WordBoundary')
    audio = bytearray(); words = []
    async for ch in c.stream():
        if ch['type'] == 'audio': audio += ch['data']
        elif ch['type'] == 'WordBoundary': words.append({'w': ch['text'], 't0': ch['offset'] / 1e7, 't1': (ch['offset'] + ch['duration']) / 1e7})
    open(f"tts/out/{r['name']}.mp3", 'wb').write(audio); json.dump(words, open(f"tts/out/{r['name']}.words.json", 'w'), ensure_ascii=False)
    print('TTS', r['name'], len(audio), len(words))
os.makedirs("tts/out", exist_ok=True)
for f in sorted(glob.glob('tts/req/*.json')):
    r = json.load(open(f))
    if not os.path.exists(f"tts/out/{r['name']}.mp3"): asyncio.run(one(r))
