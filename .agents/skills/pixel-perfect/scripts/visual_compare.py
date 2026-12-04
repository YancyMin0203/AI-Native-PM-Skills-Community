#!/usr/bin/env python3
"""Compare same-size RGB images; gate only with explicit matching environment and approved protocol."""
import argparse, json, math, hashlib
from pathlib import Path
import numpy as np
from PIL import Image
from skimage.metrics import structural_similarity

ENV_KEYS=('browser','browser_version','os','fonts','viewport','dpr','zoom','theme','locale','data_snapshot','animation_state','color_space','capture_method')

def read(p): return json.loads(Path(p).read_text(encoding='utf-8'))
def digest(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def image(p):
    with Image.open(p) as im:
        # Do not silently flatten transparency or normalize color profiles.
        if im.mode!='RGB': raise ValueError(f'{p}: supply an RGB image (got {im.mode})')
        return np.array(im),im.format,hashlib.sha256(im.info.get('icc_profile') or b'').hexdigest()
def score(a,b):
    d=np.abs(a.astype(np.int16)-b.astype(np.int16)); peak=d.max(axis=2)
    w=min(7,a.shape[0],a.shape[1]); w=w if w%2 else w-1
    s=float(structural_similarity(a,b,channel_axis=2,data_range=255,win_size=w)) if w>=3 else None
    return {'pixels':int(peak.size),'different_pixels':int(np.count_nonzero(peak)), 'different_fraction':float(np.mean(peak>0)),'strong_diff_fraction':float(np.mean(peak>25)), 'mean_absolute_rgb':float(d.mean()),'ssim':s}
def rectangle(r,w,h):
    coords=r['rect']
    if len(coords)!=4 or any(type(n)!=int for n in coords): raise ValueError('rect must be [x,y,width,height] integers')
    x,y,rw,rh=coords
    if min(x,y)<0 or min(rw,rh)<=0 or x+rw>w or y+rh>h: raise ValueError(f'Out of bounds: {r}')
    return x,y,rw,rh

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('reference');p.add_argument('candidate');p.add_argument('--protocol',required=True)
    p.add_argument('--reference-env');p.add_argument('--candidate-env');p.add_argument('--out',required=True,type=Path)
    a=p.parse_args()
    out=a.out; out.mkdir(parents=True,exist_ok=False)
    r,c=None,None
    reasons=[]; fails=[]
    try:
        cfg=read(a.protocol)
        if not isinstance(cfg,dict): raise ValueError('Protocol must be an object')
        if cfg.get('mode') not in ('replica','targeted'): raise ValueError('mode must be replica or targeted')
        r,rf,ri=image(a.reference); c,cf,ci=image(a.candidate)
        if r.shape!=c.shape: raise ValueError(f'Dimension mismatch: {r.shape} vs {c.shape}; no resize performed')
        h,w=r.shape[:2]
        if rf!='PNG' or cf!='PNG': reasons.append('Non-PNG evidence: diagnostic only')
        if ri!=ci: reasons.append('ICC profile mismatch')
        if cfg.get('approved') is not True or not isinstance(cfg.get('protocol_id'),str) or not cfg['protocol_id'].strip(): reasons.append('Protocol not approved or identified')
        if cfg.get('image_size')!=[w,h]: reasons.append('Protocol image size mismatch')
        if a.reference_env and a.candidate_env:
            ea,eb=read(a.reference_env),read(a.candidate_env)
            if not isinstance(ea,dict) or not isinstance(eb,dict): raise ValueError('Environment must be an object')
            for key in ENV_KEYS:
                if ea.get(key) in (None,'',[],{}) or eb.get(key) in (None,'',[],{}) or ea.get(key)!=eb.get(key): reasons.append('Environment missing/mismatch: '+key)
            vp=ea.get('viewport'); dpr=ea.get('dpr')
            if not (isinstance(vp,list) and len(vp)==2 and all(type(x) in (int,float) and math.isfinite(x) and x>0 for x in vp) and type(dpr) in (int,float) and math.isfinite(dpr) and dpr>0 and abs(vp[0]*dpr-w)<1 and abs(vp[1]*dpr-h)<1): reasons.append('Viewport/DPR inconsistent with pixels')
        else: reasons.append('Both environment records required')
        result=score(r,c); regions=[]
        def threshold(k,default):
            v=cfg.get(k,default)
            if not isinstance(v,(int,float)) or isinstance(v,bool) or not math.isfinite(v) or not 0<=v<=1: raise ValueError(f'Invalid threshold {k}')
            return v
        mode=cfg['mode']; min_global=threshold('min_global_ssim',.98); min_region=threshold('min_region_ssim',.98); max_non=threshold('max_non_target_diff_fraction',0)
        strict=cfg.get('strict_pixel_equal',False)
        if type(strict)!=bool: raise ValueError('strict_pixel_equal must be boolean')
        keys=cfg.get('key_regions',[]); targets=cfg.get('target_regions',[])
        if not isinstance(keys,list) or not isinstance(targets,list): raise ValueError('Regions must be lists')
        if any(not isinstance(item,dict) or not isinstance(item.get('name'),str) or not item['name'].strip() or not isinstance(item.get('rect'),list) for item in keys+targets): raise ValueError('Each region needs a name and rect list')
        if mode=='replica' and not keys: reasons.append('No predeclared key regions')
        if mode=='targeted' and not targets: reasons.append('No predeclared target regions')
        for item in keys:
            x,y,rw,rh=rectangle(item,w,h); m=score(r[y:y+rh,x:x+rw],c[y:y+rh,x:x+rw]); regions.append({'name':item['name'],**m})
            if mode=='replica' and (m['ssim'] is None or m['ssim']<min_region): fails.append('Key region SSIM: '+item['name'])
        diff=np.any(r!=c,axis=2); mask=np.ones((h,w),bool); target_stats=[]
        for item in targets:
            x,y,rw,rh=rectangle(item,w,h); mask[y:y+rh,x:x+rw]=False
            target_stats.append({'name':item['name'],**score(r[y:y+rh,x:x+rw],c[y:y+rh,x:x+rw])})
        n=int(mask.sum()); changed=int((diff&mask).sum()); non={'pixels':n,'different_pixels':changed,'different_fraction':changed/n if n else None}
        if mode=='replica':
            if result['ssim'] is None or result['ssim']<min_global: fails.append('Global SSIM')
            if strict and result['different_pixels']!=0: fails.append('Not pixel equal')
        else:
            if not n: reasons.append('No non-target pixels remain')
            elif non['different_fraction']>max_non: fails.append('Strict non-target region exceeds tolerance')
            if strict: reasons.append('strict_pixel_equal belongs to replica mode, not targeted changes')
        # Image gate only; expected target changes need separate semantic/DOM verification.
        status='UNVERIFIED' if reasons else ('FAIL' if fails else 'PASS')
        result={'status':status,'scope':'image gate only; does not verify expected target change, DOM, semantics or product release','mode':mode,'reference_sha256':digest(a.reference),'candidate_sha256':digest(a.candidate),'protocol_sha256':digest(a.protocol),'environment_hashes':{'reference':digest(a.reference_env) if a.reference_env else None,'candidate':digest(a.candidate_env) if a.candidate_env else None},'reference_format':rf,'candidate_format':cf,'image_size':[w,h],'global':result,'key_regions':regions,'target_regions':target_stats,'strict_non_target':non,'limitations':reasons,'failed_checks':fails}
        heat=np.abs(r.astype(np.int16)-c.astype(np.int16)).max(axis=2)
        viz=np.zeros((h,w,3),dtype=np.uint8); viz[:,:,0]=np.minimum(heat*4,255);viz[:,:,1]=np.where(heat>25,100,0)
        Image.fromarray(viz).save(out/'diff.png')
    except (ValueError,TypeError,KeyError,IndexError,OSError) as e:
        result={'status':'UNVERIFIED','error':str(e)};status='UNVERIFIED'
    (out/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(status, out/'result.json')
    return {'PASS':0,'FAIL':1,'UNVERIFIED':2}[status]
if __name__=='__main__': raise SystemExit(main())
