"""Offline behavioral tests with synthetic images; no product claims."""
from pathlib import Path
from tempfile import TemporaryDirectory
from contextlib import redirect_stdout
from io import StringIO
import importlib.util
import subprocess, sys, json, hashlib
from PIL import Image
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
S = ROOT / '.agents/skills/pixel-perfect/scripts'

def main():
    spec = importlib.util.spec_from_file_location('visual_compare', S / 'visual_compare.py')
    visual = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(visual)
    with TemporaryDirectory(prefix='pm-community-test-') as tmp:
        t = Path(tmp)
        a = np.full((64,64,3),40,dtype=np.uint8)
        b = a.copy(); b[8:16,8:16] = 230
        c = b.copy(); c[50,50] = 250
        for n,v in [('a',a),('b',b),('c',c)]: Image.fromarray(v).save(t/(n+'.png'))
        Image.fromarray(a).save(t/'a.jpg')
        Image.fromarray(a[:32]).save(t/'small.png')
        Image.new('RGBA', (64,64), (40,40,40,128)).save(t/'alpha.png')
        env = {k:'synthetic-test' for k in visual.ENV_KEYS}
        env.update(viewport=[64,64],dpr=1,zoom=1)
        def write(n,x):
            (t/n).write_text(json.dumps(x),encoding='utf-8')
            return str(t/n)
        e = write('env.json',env)
        bad = write('bad-env.json',{**env,'browser_version':'other'})
        bad_view = write('bad-view.json',{**env,'viewport':[32,32]})
        missing = write('missing-field.json',{**env,'fonts':None})
        array_env = write('array-env.json',[])
        (t/'malformed.json').write_text('{',encoding='utf-8')
        cfg = {'protocol_id':'synthetic','approved':True,'mode':'replica',
               'image_size':[64,64],'strict_pixel_equal':True,
               'key_regions':[{'name':'header','rect':[0,0,32,32]}]}
        targeted = {**cfg,'mode':'targeted','strict_pixel_equal':False,
                    'target_regions':[{'name':'target','rect':[8,8,8,8]}]}
        cases = [
            ('equal','a.png','a.png',cfg,e,0),
            ('different','a.png','b.png',cfg,e,1),
            ('jpeg','a.png','a.jpg',cfg,e,2),
            ('size','a.png','small.png',cfg,e,2),
            ('environment-mismatch','a.png','a.png',cfg,bad,2),
            ('draft','a.png','a.png',{**cfg,'approved':False},e,2),
            ('target','a.png','b.png',targeted,e,0),
            ('outside-target','a.png','c.png',targeted,e,1),
            ('missing-environment','a.png','a.png',cfg,None,2),
            ('missing-field','a.png','a.png',cfg,missing,2),
            ('viewport','a.png','a.png',cfg,bad_view,2),
            ('alpha','a.png','alpha.png',cfg,e,2),
            ('out-of-bounds','a.png','a.png',{**cfg,'key_regions':[{'name':'bad','rect':[63,0,2,2]}]},e,2),
            ('invalid-threshold','a.png','a.png',{**cfg,'min_global_ssim':1.1},e,2),
            ('invalid-strict','a.png','a.png',{**cfg,'strict_pixel_equal':'true'},e,2),
            ('no-key-regions','a.png','a.png',{**cfg,'key_regions':[]},e,2),
            ('no-target-regions','a.png','a.png',{**targeted,'target_regions':[]},e,2),
            ('all-target','a.png','a.png',{**targeted,'target_regions':[{'name':'all','rect':[0,0,64,64]}]},e,2),
            ('targeted-strict','a.png','b.png',{**targeted,'strict_pixel_equal':True},e,2),
            ('invalid-mode','a.png','a.png',{**cfg,'mode':'unknown'},e,2),
            ('protocol-array','a.png','a.png',[],e,2),
            ('malformed-protocol','a.png','a.png','malformed.json',e,2),
            ('environment-array','a.png','a.png',cfg,array_env,2),
            ('malformed-environment','a.png','a.png',cfg,str(t/'malformed.json'),2),
            ('missing-image','missing.png','a.png',cfg,e,2),
            ('invalid-region','a.png','a.png',{**cfg,'key_regions':['bad']},e,2),
        ]
        for n,x,y,protocol,env2,expected in cases:
            protocol_path = str(t/protocol) if isinstance(protocol,str) else write('protocol-'+n+'.json',protocol)
            args = ['visual_compare.py',str(t/x),str(t/y),'--protocol',protocol_path,
                    '--reference-env',e,'--out',str(t/n)]
            if env2: args.extend(['--candidate-env',env2])
            old = sys.argv
            try:
                sys.argv = args
                with redirect_stdout(StringIO()): code = visual.main()
            finally: sys.argv = old
            result = json.loads((t/n/'result.json').read_text(encoding='utf-8'))
            assert code == expected, (n,code,result)
            assert result['status'] == {0:'PASS',1:'FAIL',2:'UNVERIFIED'}[expected], (n,result)
            if n == 'equal':
                assert result['global']['different_pixels'] == 0 and result['global']['ssim'] == 1
            if n == 'target':
                assert result['strict_non_target']['different_pixels'] == 0
                assert result['target_regions'][0]['different_pixels'] == 64
            if n == 'outside-target': assert result['strict_non_target']['different_pixels'] == 1
            if n in ('equal','different','target','outside-target'):
                with Image.open(t/n/'diff.png') as im: assert im.size == (64,64)
            print('PASS',n)

        cli = subprocess.run([sys.executable,str(S/'visual_compare.py'),str(t/'a.png'),str(t/'a.png'),
            '--protocol',write('cli.json',cfg),'--reference-env',e,'--candidate-env',e,
            '--out',str(t/'cli')],capture_output=True,text=True)
        assert cli.returncode == 0, cli.stderr
        old_result = (t/'cli/result.json').read_bytes()
        repeat = subprocess.run([sys.executable,str(S/'visual_compare.py'),str(t/'a.png'),str(t/'a.png'),
            '--protocol',str(t/'cli.json'),'--out',str(t/'cli')],capture_output=True)
        assert repeat.returncode != 0 and (t/'cli/result.json').read_bytes() == old_result
        print('PASS visual CLI and output no-overwrite')

        manifest = t/'manifest.json'
        cmd = [sys.executable,str(S/'lock_manifest.py'),'--root',str(t),'--out',str(manifest),'a.png','a.png']
        assert subprocess.run(cmd,capture_output=True).returncode == 0
        rows = json.loads(manifest.read_text(encoding='utf-8'))['files']
        assert len(rows) == 1 and rows[0]['path'] == 'a.png'
        assert rows[0]['sha256'] == hashlib.sha256((t/'a.png').read_bytes()).hexdigest()
        assert rows[0]['bytes'] == (t/'a.png').stat().st_size
        old_manifest = manifest.read_bytes()
        assert subprocess.run(cmd,capture_output=True).returncode != 0
        assert manifest.read_bytes() == old_manifest
        for n,source in [('traversal','../outside.png'),('absolute',str(t/'a.png')),('directory','equal')]:
            rejected = t/(n+'.json')
            run = subprocess.run([sys.executable,str(S/'lock_manifest.py'),'--root',str(t),'--out',str(rejected),source],capture_output=True)
            assert run.returncode != 0 and not rejected.exists(), n
        print('PASS manifest hash, size, deduplication, no-overwrite, traversal, absolute and directory rejection')
        print('PASS 26 image cases, visual CLI/no-overwrite, 7 manifest checks')

if __name__ == '__main__': main()
