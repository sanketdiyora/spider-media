"""Self-audit: transcribe new Gemini wavs with faster-whisper so leaked stage directions can be grepped."""
import glob, os
from faster_whisper import WhisperModel
m = WhisperModel('small', device='cpu', compute_type='int8')
for w in sorted(glob.glob('tts/gemini/out/*.wav')):
    t = w[:-4] + '.stt.txt'
    if os.path.exists(t) and os.path.getmtime(t) > os.path.getmtime(w): continue
    seg, _ = m.transcribe(w, language='hi', task='transcribe')
    open(t, 'w').write('\n'.join(f'{s.start:6.1f} {s.text.strip()}' for s in seg)); print('stt', w, flush=True)
