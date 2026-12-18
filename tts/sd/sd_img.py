#!/usr/bin/env python3
"""Local SDXL-Turbo on CPU (free). REQ json [{name, scene, seeds?}] -> tts/gemini/img/<name>_s<seed>.png"""
import json, os, time, torch
from diffusers import AutoPipelineForText2Image
torch.set_num_threads(os.cpu_count())
M = os.environ.get('MODEL') or 'stabilityai/sdxl-turbo'
pipe = AutoPipelineForText2Image.from_pretrained(M, torch_dtype=torch.bfloat16, variant='fp16')
STY = os.environ.get('STY', ', 3d animated pixar style cartoon, cute stylized characters, indian, vibrant warm colours, soft cinematic lighting, high detail')
NEG = 'text, letters, words, watermark, logo, signature, blurry, deformed, extra fingers'
W, H = int(os.environ.get('W', 576)), int(os.environ.get('H', 1024)); STEPS = int(os.environ.get('STEPS', 4))
os.makedirs('tts/gemini/img', exist_ok=True)
for r in json.load(open(os.environ['REQ'])):
    for sd in r.get('seeds', [1, 2]):
        out = f"tts/gemini/img/{r['name']}_s{sd}.png"
        if os.path.exists(out): continue
        t = time.time(); g = torch.Generator().manual_seed(sd)
        im = pipe(prompt=r['scene'] + STY, negative_prompt=NEG, num_inference_steps=STEPS, guidance_scale=0.0, width=W, height=H, generator=g).images[0]
        im.save(out); print('ok', out, round(time.time() - t, 1), 's', flush=True)
