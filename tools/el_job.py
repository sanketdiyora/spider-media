"""ElevenLabs job for GitHub Actions. NAME=check -> tiny test + quota; else tts_el/in/NAME.json {"lines":[..],"speed","stability"} -> tts_el/out/NAME.mp3 + NAME.json. Never prints the key or response bodies."""
import os, sys, json, re, urllib.request, urllib.error
K = os.environ.get('ELEVEN_KEY', '').strip(); N = os.environ['NAME']
if not K: print('KEY: secret ELEVEN_KEY is empty or missing'); sys.exit(1)
assert re.fullmatch(r'[A-Za-z0-9_-]{1,60}', N)
p = '/tmp/.el_key'; fd = os.open(p, os.O_WRONLY | os.O_CREAT, 0o600); os.write(fd, K.encode()); os.close(fd)
def quota():
    try:
        d = json.load(urllib.request.urlopen(urllib.request.Request('https://api.elevenlabs.io/v1/user/subscription', headers={'xi-api-key': K}), timeout=30))
        print('QUOTA used', d.get('character_count'), 'of', d.get('character_limit'), 'reset', d.get('next_character_count_reset_unix'))
    except urllib.error.HTTPError as e: print('QUOTA not readable, http', e.code)
sys.path.insert(0, 'tools'); import vo_lib
if N == 'voices':   # free: names, ids and labels only
    d = json.load(urllib.request.urlopen(urllib.request.Request('https://api.elevenlabs.io/v1/voices', headers={'xi-api-key': K}), timeout=30))
    for v in d['voices']: print('VOICE', v['voice_id'], v['name'], '|', v.get('category'), '|', ' '.join(str(x) for x in (v.get('labels') or {}).values())[:120])
    quota(); sys.exit(0)
j = {'lines': ['ठीक है।']} if N == 'check' else json.load(open(f'tts_el/in/{N}.json'))
def post(path, body, binary=True):
    r = urllib.request.Request('https://api.elevenlabs.io' + path, data=json.dumps(body).encode(), headers={'xi-api-key': K, 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(r, timeout=300) as h: return h.read(), h.headers.get('character-cost')
    except urllib.error.HTTPError as e:
        m = re.search(r'"(?:status|code)"\s*:\s*"([a-zA-Z_]+)"', e.read().decode('utf8', 'ignore')); print('EL failed', path.split('?')[0], e.code, m.group(1) if m else ''); return None, None
def kit(j):   # {"dialogue":[{voice,text}], "sfx":[{n,t,d,pi,loop}], "music":[{n,t,ms}]} -> /tmp/el_out (workflow artifact, not the repo)
    import base64; O = '/tmp/el_out'; os.makedirs(O, exist_ok=True)
    for n, D in enumerate(j.get('dialogues', [])):   # long videos: several takes of at most 2000 characters
        b, c = post('/v1/text-to-dialogue/with-timestamps?output_format=mp3_44100_192', {'inputs': [{'text': q['text'], 'voice_id': q.get('voice') or vo_lib.VOICE} for q in D], 'model_id': 'eleven_v4', 'settings': {'stability': j.get('stability', .35), 'similarity': .9}})
        if b: d = json.loads(b); open(f'{O}/d{n}.mp3', 'wb').write(base64.b64decode(d.pop('audio_base64'))); json.dump(d, open(f'{O}/d{n}.json', 'w'), ensure_ascii=False); print('DIALOGUE', n, 'ok cost', c)
    if j.get('dialogue'):
        b, c = post('/v1/text-to-dialogue/with-timestamps?output_format=mp3_44100_192', {'inputs': [{'text': q['text'], 'voice_id': q.get('voice') or vo_lib.VOICE} for q in j['dialogue']], 'model_id': 'eleven_v4', 'settings': {'stability': j.get('stability', .35), 'similarity': .9}})
        if b: d = json.loads(b); open(f'{O}/dialogue.mp3', 'wb').write(base64.b64decode(d.pop('audio_base64'))); json.dump(d, open(f'{O}/dialogue.json', 'w'), ensure_ascii=False); print('DIALOGUE ok cost', c)
    for q in j.get('sfx', []):
        B = {'text': q['t'], 'prompt_influence': q.get('pi', .45), 'model_id': 'eleven_text_to_sound_v2' if q.get('loop') else 'eleven_text_to_sound_v3'}
        if q.get('d'): B['duration_seconds'] = q['d']
        if q.get('loop'): B['loop'] = True
        b, c = post('/v1/sound-generation?output_format=mp3_44100_192', B)
        if b: open(f"{O}/{q['n']}.mp3", 'wb').write(b); print('SFX ok', q['n'], 'cost', c)
    for q in j.get('music', []):
        b, c = post('/v1/music', {'prompt': q['t'], 'music_length_ms': q['ms'], 'model_id': 'music_v2_5', 'force_instrumental': True})
        if b: open(f"{O}/{q['n']}.mp3", 'wb').write(b); print('MUSIC ok', q['n'], 'cost', c)
if 'kit' in j: quota(); kit(j['kit']); quota(); sys.exit(0)
try:
    if 'parts' in j:   # several voices: one short recording per part -> NAME_0.mp3 ... + NAME.json {"parts":[...]}
        R = [vo_lib.tts(q['lines'], f'tts_el/out/{N}_{i}.mp3', speed=q.get('speed', 1.12), stability=q.get('stability', .4), voice=q.get('voice')) for i, q in enumerate(j['parts'])]
        json.dump({'parts': R}, open(f'tts_el/out/{N}.json', 'w'), ensure_ascii=False); print('TTS ok, chars', sum(r['chars'] for r in R)); quota(); sys.exit(0)
    r = vo_lib.tts(j['lines'], '/tmp/check.mp3' if N == 'check' else f'tts_el/out/{N}.mp3', speed=j.get('speed', 1.12), stability=j.get('stability', .4))
    print('TTS ok, chars', r['chars'], 'seconds', r['t'][-1][1])
    if N != 'check': json.dump(r, open(f'tts_el/out/{N}.json', 'w'), ensure_ascii=False)
except RuntimeError as e:
    m = re.search(r'"(?:status|code)"\s*:\s*"([a-z_]+)"', str(e)); print('TTS failed:', m.group(1) if m else 'unknown'); quota(); sys.exit(1)
quota()
