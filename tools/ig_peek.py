#!/usr/bin/env python3
"""For research/peek.json [{a,url,mu},...]: download each public reel media_url, save 4 frames (0.5/1.5/3/6s) as one strip and
a whisper transcript of the first 20s -> research/peek/<n>_<account>.jpg / .txt (read-only research; no tokens)."""
import json, os, subprocess, urllib.request, wave
import numpy as np
from faster_whisper import WhisperModel
items = json.load(open('research/peek.json')); os.makedirs('research/peek', exist_ok=True)
m = WhisperModel('medium', device='cpu', compute_type='int8'); log = []
for i, it in enumerate(items):
    if not it.get('mu'): continue
    base = f"research/peek/{i:02d}_{it['a']}"; v = f'/tmp/v{i}.mp4'
    try: urllib.request.urlretrieve(it['mu'], v)
    except Exception as e: log.append(f'{i} dl fail {e}'); continue
    fr = []
    for j, t in enumerate((0.5, 1.5, 3, 6)):
        f = f'/tmp/f{i}_{j}.jpg'; subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', str(t), '-i', v, '-frames:v', '1', '-vf', 'scale=270:-2', f]); fr.append(f)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error'] + sum([['-i', f] for f in fr if os.path.exists(f)], []) + ['-filter_complex', f'hstack=inputs={sum(os.path.exists(f) for f in fr)}', base + '.jpg'])
    dur = subprocess.run(['ffprobe', '-v', '0', '-show_entries', 'format=duration', '-of', 'csv=p=0', v], capture_output=True, text=True).stdout.strip()
    try:
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', v, '-t', '45', '-ac', '1', '-ar', '16000', '/tmp/a.wav'], check=True)
        w = wave.open('/tmp/a.wav'); au = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
        segs, info = m.transcribe(au, language='hi'); txt = ' '.join(s.text.strip() for s in segs); lang = info.language
    except Exception as e: txt, lang = f'(no audio: {e})', '-'
    open(base + '.txt', 'w').write(f"{it['a']} eng={it.get('e')} dur={dur}s lang={lang}\n{it['url']}\n{txt}\n")
    log.append(f'{i} ok {dur}')
print('\n'.join(log))
