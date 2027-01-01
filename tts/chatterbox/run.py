import json, os, time, inspect, urllib.request, traceback
import numpy as np, torch, soundfile as sf
D=os.path.dirname(os.path.abspath(__file__)); O=D+'/out'; os.makedirs(O,exist_ok=True)
_l=torch.load
torch.load=lambda *a,**k: _l(*a,**{**k,'map_location':'cpu'})
from chatterbox.mtl_tts import ChatterboxMultilingualTTS as M
q=json.load(open(D+'/req.json')); print('sig',inspect.signature(M.from_pretrained))
m=M.from_pretrained(device=torch.device('cpu')); log={}
for v in q['variants']:
    try:
        t=time.time(); kw=dict(language_id='hi',exaggeration=v['ex'],cfg_weight=v['cfg'])
        if v.get('ref'):
            p='/tmp/ref_'+v['name']+os.path.splitext(v['ref'])[1]; urllib.request.urlretrieve(v['ref'],p); kw['audio_prompt_path']=p
        torch.manual_seed(7); out=[]
        for l in q['lines']:
            out+= [m.generate(l,**kw).squeeze().cpu().numpy(), np.zeros(int(m.sr*.3),dtype='float32')]
        a=np.concatenate(out); sf.write(f"{O}/{v['name']}.wav",a,m.sr); log[v['name']]={'audio_s':round(len(a)/m.sr,1),'took_s':round(time.time()-t)}
    except Exception as e: traceback.print_exc(); log[v['name']]={'error':str(e)[:300]}
    print(v['name'],log[v['name']],flush=True)
json.dump(log,open(O+'/log.json','w'),indent=1)
