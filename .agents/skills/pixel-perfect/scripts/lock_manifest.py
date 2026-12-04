#!/usr/bin/env python3
"""Hash explicit local files without altering them or sending them anywhere."""
import argparse, hashlib, json
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',required=True,type=Path)
    p.add_argument('--out',required=True,type=Path)
    p.add_argument('files',nargs='+',help='Explicit paths relative to root')
    a=p.parse_args(); root=a.root.resolve(strict=True); out=a.out.resolve()
    rows=[]; seen=set()
    for name in a.files:
        rel=Path(name)
        if rel.is_absolute() or '..' in rel.parts: p.error('Only relative paths inside root are allowed')
        f=(root/rel).resolve(strict=True)
        if not f.is_relative_to(root) or not f.is_file() or f==out: p.error(f'Invalid source: {name}')
        if f in seen: continue
        seen.add(f)
        h=hashlib.sha256()
        with f.open('rb') as stream:
            for chunk in iter(lambda:stream.read(1048576),b''): h.update(chunk)
        rows.append({'path':f.relative_to(root).as_posix(),'bytes':f.stat().st_size,'sha256':h.hexdigest()})
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('x',encoding='utf-8') as stream: json.dump({'schema_version':1,'files':sorted(rows,key=lambda x:x['path'])},stream,ensure_ascii=False,indent=2)
    print(out)
if __name__=='__main__': main()
