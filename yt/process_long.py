#!/usr/bin/env python3
"""Upload every yt/long/*.json (long-form) once; marker yt/done/long_<name>.json. GitHub Actions only."""
import json, os, glob, subprocess, sys
D=os.path.dirname(os.path.abspath(__file__)); R=os.path.dirname(D); ch=False
for q in sorted(glob.glob(os.path.join(D,'long','*.json'))):
    name=os.path.basename(q); done=os.path.join(D,'done','long_'+name)
    if os.path.exists(done): print('already done',name); continue
    j=json.load(open(q)); p=lambda k: os.path.join(R,j[k])
    if j.get('video_parts'):
        vf=os.path.join(R,'_join_'+name.replace('.json','.mp4'))
        with open(vf,'wb') as o:
            for part in j['video_parts']: o.write(open(os.path.join(R,part),'rb').read())
        j['video']=os.path.relpath(vf,R); print('joined',len(j['video_parts']),'parts',os.path.getsize(vf))
    r=subprocess.run([sys.executable,os.path.join(D,'yt.py'),'uploadlong',p('video'),j['title'],p('desc'),p('thumb'),j.get('publish_at',''),json.dumps(j['tags'],ensure_ascii=False) if j.get('tags') else ''],capture_output=True,text=True)
    print(r.stdout.strip(), r.stderr.strip()[-500:])
    if r.returncode!=0 or 'YT_UPLOADED' not in r.stdout: print('UPLOAD FAILED',name); continue
    a=r.stdout.split('YT_UPLOADED')[1].split(); extra=[]
    cfg=json.load(open(os.path.join(D,'config.json'))); pl=cfg.get('playlists',{}).get(j.get('playlist_key',''))
    for op in ([['plitem',pl,a[0]]] if pl else [])+([['caption',a[0],'en','English',p('srt')]] if j.get('srt') else []):
        x=subprocess.run([sys.executable,os.path.join(D,'yt.py')]+op,capture_output=True,text=True); print(op[0],x.stdout.strip() or x.stderr.strip()[-300:]); extra.append([op[0],x.stdout.strip()[:40]])
    rep=j.get('replace') or {}
    if rep.get('old'):
        for op in [['vunsched',rep['old']]]+([['plremove',pl,rep['old']]] if pl else [])+([['plpos',pl,a[0],str(rep['pos'])]] if pl and 'pos' in rep else []):
            x=subprocess.run([sys.executable,os.path.join(D,'yt.py')]+op,capture_output=True,text=True); print(op[0],x.stdout.strip() or x.stderr.strip()[-300:]); extra.append([op[0],x.stdout.strip()[:90] or x.stderr.strip()[-80:]])
    json.dump({**j,'yt':a[0],'privacy':a[1] if len(a)>1 else '','thumb_ok':'THUMB_OK' in r.stdout,'extra':extra,'url':f'https://youtu.be/{a[0]}'},open(done,'w'),ensure_ascii=False); ch=True
if ch:
    g=['git','-C',R,'-c','user.name=spider-bot','-c','user.email=spider-bot@users.noreply.github.com']
    subprocess.run(g+['add','yt/done']); subprocess.run(g+['-c','user.name=spider-bot','-c','user.email=spider-bot@users.noreply.github.com','commit','-qm','yt long uploaded [skip ci]'])
    for _ in range(3):
        if subprocess.run(g+['push','-q','origin','HEAD:main']).returncode==0: break
        subprocess.run(g+['pull','-q','--rebase','--autostash','origin','main'])
