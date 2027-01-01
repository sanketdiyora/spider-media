"""ElevenLabs TTS with timestamps. tts(phrases, out_mp3) -> {'t': [[start,end] per phrase], 'words': [[(word,start,end)...] per phrase], 'chars': n}
phrases: list of TTS strings (Devanagari Hindi + English number words). Usage is logged to /home/claude/data/el_usage.json for quota tracking."""
import json, base64, subprocess, os, datetime as dt
KEYF = os.environ.get('EL_KEY_FILE', '/tmp/.el_key')   # file holding the ElevenLabs key; never print it
VOICE = 'nPczCjzI2devNBz1zQrb'   # Brian
LOG = os.environ.get('EL_LOG', os.path.expanduser('~/el_usage.json'))
def _log(n):
    try: d = json.load(open(LOG))
    except Exception: d = {}
    k = dt.date.today().strftime('%Y-%m'); d[k] = d.get(k, 0) + n; os.makedirs(os.path.dirname(LOG), exist_ok=True); json.dump(d, open(LOG, 'w'))
    return d[k]
def tts(phrases, out_mp3, speed=1.0, stability=0.5, voice=None):
    key = open(KEYF).read().strip(); text = ' '.join(phrases)
    body = json.dumps({"text": text, "model_id": "eleven_v4", "voice_settings": {"stability": stability, "similarity_boost": 0.9, "speed": speed}})
    r = subprocess.run(['curl', '-sS', '--max-time', '180', '-H', 'xi-api-key: ' + key, '-H', 'Content-Type: application/json', '-X', 'POST',
                        f'https://api.elevenlabs.io/v1/text-to-speech/{voice or VOICE}/with-timestamps?output_format=mp3_44100_128', '-d', body], capture_output=True, text=True)
    d = json.loads(r.stdout)
    if 'audio_base64' not in d: raise RuntimeError('TTS failed: ' + r.stdout[:300])
    open(out_mp3, 'wb').write(base64.b64decode(d['audio_base64']))
    a = d['alignment']; ch = ''.join(a['characters']); st = a['character_start_times_seconds']; en = a['character_end_times_seconds']
    assert ch == text, (len(ch), len(text))
    pos = 0; T = []; W = []
    for p in phrases:
        i = text.index(p, pos); j = i + len(p) - 1; jj = j
        while jj > i and text[jj] in '।,?.!': jj -= 1
        T.append([round(st[i], 3), round(en[jj], 3)])
        words = []; k = i
        while k <= j:
            while k <= j and text[k] == ' ': k += 1
            if k > j: break
            e = k
            while e + 1 <= j and text[e + 1] != ' ': e += 1
            words.append((text[k:e + 1], round(st[k], 3), round(en[e], 3))); k = e + 1
        W.append(words); pos = j + 1
    used = _log(len(text))
    return {'t': T, 'words': W, 'chars': len(text), 'month_chars': used}
