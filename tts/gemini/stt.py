"""Self-audit: transcribe Gemini wavs (faster-whisper small, Hindi) -> <name>.stt.txt, so leaked stage directions can be grepped."""
import glob, json, os, sys, wave, numpy as np
from faster_whisper import WhisperModel
m = WhisperModel(os.environ.get('WM', 'large-v3-turbo'), device='cpu', compute_type='int8')
names = sys.argv[1:] or [os.path.basename(w)[:-4] for w in glob.glob('tts/gemini/out/*.wav')]
for n in names:
    w = f'tts/gemini/out/{n}.wav'
    with wave.open(w) as f: sr = f.getframerate(); x = np.frombuffer(f.readframes(f.getnframes()), np.int16).astype(np.float32) / 32768
    x = np.interp(np.arange(0, len(x), sr / 16000), np.arange(len(x)), x).astype(np.float32)
    seg, _ = m.transcribe(x, language='en' if n.startswith('ofen') else 'hi', word_timestamps=True); seg = list(seg)
    json.dump([[q.word, round(q.start, 3), round(q.end, 3)] for s in seg for q in s.words], open(w[:-4] + '.words.json', 'w'), ensure_ascii=False)
    open(w[:-4] + '.stt.txt', 'w').write('\n'.join(f'{s.start:6.1f} {s.text.strip()}' for s in seg)); print('stt', n, flush=True)
