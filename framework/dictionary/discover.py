"""Find candidate x86-64 ELF files at a pinned public GitHub revision."""
import argparse,json,re,sys,urllib.request
from zero import bridge,check,digest,ROOT,read

def discover(repo,commit,license_name,local=False):
    if not re.fullmatch(r'[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+',repo) or not re.fullmatch('[a-f0-9]{40}',commit):
        raise ValueError('expected owner/repo and full commit ID')
    if local:
        paths=[]
        for p in ROOT.rglob('*'):
            if p.is_symlink() or not p.is_file() or not p.resolve().is_relative_to(ROOT):continue
            if 64<=p.stat().st_size<=bridge.LIMIT:
                paths.append(p.relative_to(ROOT).as_posix())
    else:
        with urllib.request.urlopen(f'https://api.github.com/repos/{repo}/git/trees/{commit}?recursive=1',timeout=30) as response:
            tree=json.loads(response.read(8*1024*1024))
        if tree.get('truncated'):raise ValueError('incomplete tree')
        paths=[f['path'] for f in tree['tree'] if f['type']=='blob' and f['mode']=='100755' and 64<=f['size']<=bridge.LIMIT]
    found={}
    for index,path in enumerate(sorted(paths)):
        if not local and index>=64:
            print('Remote candidate cap reached',file=sys.stderr)
            break
        if not re.fullmatch(r'[\w./-]+',path) or '..' in path or path.startswith('/'):continue
        if local:
            data=read(ROOT/path)
        else:
            url=f'https://raw.githubusercontent.com/{repo}/{commit}/{urllib.parse.quote(path)}'
            with urllib.request.urlopen(url,timeout=20) as response:
                data=response.read(bridge.LIMIT+1)
        try:check(data)
        except ValueError:continue
        h=digest(data)
        if h not in found:
            found[h]=dict(repo=repo,commit=commit,path=path,sha256=h,license=license_name)
    return list(found.values())

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('repo')
    parser.add_argument('commit')
    parser.add_argument('license')
    parser.add_argument('--local',action='store_true')
    a=parser.parse_args()
    print(json.dumps(discover(a.repo,a.commit,a.license,a.local),indent=2))
