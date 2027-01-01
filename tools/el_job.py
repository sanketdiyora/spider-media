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
