"""External live mapping inventory while both managers wait for the same lock."""
import csv,fcntl,os,runpy,subprocess as sp,sys,sysconfig,tempfile,time
from pathlib import Path
R=Path(__file__).resolve().parent
T=runpy.run_path(str(R/'test.py'));stage=T['stage']
with tempfile.TemporaryDirectory() as d:
    root=Path(d);root.chmod(0o700);a=stage(root).name
    with (R/'run/mapped-files.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(('implementation','file_basename','bytes','kind'))
        for k,head in (('G',[sys.executable,R.parent/'r23g/activate.py']),('KA',[R/'activate-native'])):
            fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY);fcntl.flock(fd,fcntl.LOCK_EX)
            p=sp.Popen(head+[root,'activate','0',a],stdout=sp.PIPE,stderr=sp.PIPE)
            try:
                time.sleep(.3);assert p.poll() is None
                files=set()
                for line in Path(f'/proc/{p.pid}/maps').read_text().splitlines():
                    fields=line.split(maxsplit=5)
                    if len(fields)==6 and fields[5].startswith('/'):files.add(Path(fields[5]))
                exe=Path(f'/proc/{p.pid}/exe').resolve()
                for file in sorted(files):
                    w.writerow((k,file.name,file.stat().st_size,'executable' if file==exe else 'shared/mapped'))
                print(k,len(files),sum(x.stat().st_size for x in files if x!=exe))
            finally:os.close(fd)
            out,err=p.communicate(timeout=15);assert p.returncode==0 and not err
            (root/'.pz-active').unlink()
print('Python executable bytes',Path(sys.executable).resolve().stat().st_size)
stdlib=Path(sysconfig.get_path('stdlib'))
files=[p for p in stdlib.rglob('*') if p.is_file() and not p.is_symlink() and not any(x in p.relative_to(stdlib).parts for x in ('__pycache__','site-packages','dist-packages'))]
print('Python stdlib regular files and bytes',len(files),sum(p.stat().st_size for p in files))
