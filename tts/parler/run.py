"""Indic Parler-TTS (ai4bharat, Apache-2.0) on CPU: emotion via text description per line.
Reads tts/parler/req.json [{"text","desc"}...] -> tts/parler/out/NN.wav + done"""
import json, os, torch, soundfile as sf
from parler_tts import ParlerTTSForConditionalGeneration
from transformers import AutoTokenizer
torch.set_num_threads(os.cpu_count())
M = 'ai4bharat/indic-parler-tts'
model = ParlerTTSForConditionalGeneration.from_pretrained(M).eval()
tok = AutoTokenizer.from_pretrained(M); dtok = AutoTokenizer.from_pretrained(model.config.text_encoder._name_or_path)
req = json.load(open('tts/parler/req.json')); os.makedirs('tts/parler/out', exist_ok=True)
for i, r in enumerate(req):
    p = f'tts/parler/out/{i:02d}.wav'
    if os.path.exists(p): continue
    torch.manual_seed(7)
    d = dtok(r['desc'], return_tensors='pt'); t = tok(r['text'], return_tensors='pt')
    with torch.no_grad():
        a = model.generate(input_ids=d.input_ids, attention_mask=d.attention_mask, prompt_input_ids=t.input_ids, prompt_attention_mask=t.attention_mask)
    sf.write(p, a.cpu().numpy().squeeze(), model.config.sampling_rate); print('ok', i, flush=True)
open('tts/parler/out/done', 'w').write('ok')
