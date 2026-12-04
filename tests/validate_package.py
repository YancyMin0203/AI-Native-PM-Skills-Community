"""Release allowlist, structure, links, hashes, and heuristic disclosure checks."""
from pathlib import Path
import ast, csv, hashlib, json, re

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ('design-system','figma-collaboration','html-first-design','pixel-perfect',
          'pm-workflow','product-acceptance','product-analysis','production-delivery','visual-design')
TEMPLATES = ('acceptance.json','baseline.json','components.spec.json','defects.csv',
             'design.tokens.json','environment.json','page-states.csv','prd.spec.json',
             'release-checklist.md','visual-protocol.json')
EXPECTED = {
    *(f'.agents/skills/{name}/SKILL.md' for name in SKILLS),
    *(f'templates/{name}' for name in TEMPLATES),
    '.agents/skills/pixel-perfect/scripts/visual_compare.py',
    '.agents/skills/pixel-perfect/scripts/lock_manifest.py',
    '.agents/skills/pixel-perfect/scripts/requirements.txt',
    '.gitattributes','.gitignore','VERSION','README.md','CHANGELOG.md','install.ps1',
    'docs/SOP.md','docs/VALIDATION.md','tests/README.md','tests/eval-cases.md',
    'tests/smoke_test.py','tests/installer_test.ps1','tests/validate_package.py','SHA256SUMS.txt',
}

def release_files():
    files = []
    for p in ROOT.rglob('*'):
        rel = p.relative_to(ROOT)
        if any(part in ('.git','.venv','venv','__pycache__','.pytest_cache') for part in rel.parts): continue
        if p.is_symlink() or (hasattr(p, 'is_junction') and p.is_junction()): raise ValueError(f'Linked path: {rel}')
        if p.is_file(): files.append(p)
    return files

def main():
    files = release_files()
    actual = {p.relative_to(ROOT).as_posix() for p in files}
    assert actual == EXPECTED, {'missing':sorted(EXPECTED-actual),'unexpected':sorted(actual-EXPECTED)}
    assert (ROOT/'VERSION').read_text(encoding='utf-8').strip() == '1.0.0'
    print('PASS explicit 36-file release allowlist and version')

    for name in SKILLS:
        text = (ROOT/f'.agents/skills/{name}/SKILL.md').read_text(encoding='utf-8')
        front = re.match(r'\A---\n(.*?)\n---\n', text, re.S)
        assert front, name
        assert re.search(r'^name: '+re.escape(name)+r'$',front[1],re.M), name
        assert re.search(r'^description: .+\S',front[1],re.M), name
    for p in files:
        if p.suffix == '.json': json.loads(p.read_text(encoding='utf-8'))
        if p.suffix == '.py': ast.parse(p.read_text(encoding='utf-8'), filename=p.name)
        if p.suffix == '.csv':
            rows = list(csv.reader(p.read_text(encoding='utf-8').splitlines()))
            assert len(rows)>1 and all(len(row)==len(rows[0]) for row in rows), p.name
    protocol = json.loads((ROOT/'templates/visual-protocol.json').read_text(encoding='utf-8'))
    assert protocol['approved'] is False
    assert json.loads((ROOT/'templates/acceptance.json').read_text(encoding='utf-8'))['status'] == 'DRAFT'
    print('PASS nine skill manifests, JSON/CSV/Python syntax and draft defaults')

    patterns = {
        'credential': r'(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9]{20,}|AKIA[A-Z0-9]{16})',
        'private-key': r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----',
        'email': r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}',
        'user-home': r'(?:[A-Za-z]:[\\/]+Users[\\/]+[^\s\\/]+|/(?:Users|home)/[A-Za-z0-9_.-]+)',
        'external-url': r'https?://[^\s<>"\x27)]+',
    }
    for p in files:
        text = p.read_text(encoding='utf-8')
        for label, pattern in patterns.items():
            assert not re.search(pattern,text), (p.relative_to(ROOT).as_posix(),label)
        if p.suffix == '.md':
            for target in re.findall(r'\[[^\]]+\]\(([^)]+)\)',text):
                local = target.split('#',1)[0]
                if not local: continue
                resolved = (p.parent/local).resolve()
                assert resolved.is_relative_to(ROOT) and resolved.exists(), (p.name,target)
    print('PASS heuristic credential/contact/path/link scan and local Markdown links')

    hashes = {}
    for line in (ROOT/'SHA256SUMS.txt').read_text(encoding='utf-8').splitlines():
        digest, name = line.split('  ',1)
        assert re.fullmatch('[a-f0-9]{64}',digest) and name not in hashes, line
        hashes[name] = digest
    assert set(hashes) == EXPECTED-{'SHA256SUMS.txt'}
    for name, digest in hashes.items():
        assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest() == digest, name
    print('PASS complete SHA-256 inventory (35 files; checksum file excludes itself)')
    print('LIMIT: heuristic scan requires human review; no client routing or production verification')

if __name__ == '__main__': main()
