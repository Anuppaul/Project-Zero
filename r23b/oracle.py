"""Independent ordinary extracted-tree oracle; quiescent input only."""
import hashlib,json,pathlib,stat,sys
R=pathlib.Path(__file__).resolve().parent
A=R.parent/'r23a'
PIN='313dacff9b778306ff370ef6486474259fa740344f9811c6067912193816288f'
raw=(A/'profile.json').read_bytes();assert hashlib.sha256(raw).hexdigest()==PIN
entries={e['path']:e for e in json.loads(raw)['entries']}
entries['profile.json']=dict(size=len(raw),mode=0o644,sha256=PIN)
dirs={'.'}
for k in entries:
    dirs.update(str(p) for p in pathlib.PurePosixPath(k).parents)
def baseline(root):
    root=pathlib.Path(root)
    actual=set();actual_dirs=set()
    def walk(p):
        s=p.lstat()
        if stat.S_ISDIR(s.st_mode):
            if stat.S_IMODE(s.st_mode)!=0o700:raise ValueError('directory mode')
            actual_dirs.add(str(p.relative_to(root)))
            for q in p.iterdir():walk(q)
        elif stat.S_ISREG(s.st_mode):
            k=str(p.relative_to(root));e=entries[k]
            if s.st_nlink!=1 or stat.S_IMODE(s.st_mode)!=e['mode'] or s.st_size!=e['size']:raise ValueError('metadata')
            if hashlib.sha256(p.read_bytes()).hexdigest()!=e['sha256']:raise ValueError('digest')
            actual.add(k)
        else:raise ValueError('type')
    try:walk(root);return actual==entries.keys() and actual_dirs==dirs
    except (ValueError,OSError,KeyError):return False

if __name__=='__main__':sys.exit(0 if baseline(sys.argv[1]) else 2)
