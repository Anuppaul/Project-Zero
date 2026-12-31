"""Corrupt copies of six observation logs and require independent rejection."""
from verify43e import evidence,HERE
from pathlib import Path
import contextlib,io,shutil,tempfile

def check():
    if not __debug__:raise RuntimeError('enable assertions')
    with tempfile.TemporaryDirectory() as td:
        path=Path(td)
        for src in HERE.glob('*.log'):shutil.copy(src,path)
        evidence(path)
        for name,old,new in [('power','15360, 6, 512','15360, 5, 512'),
                             ('full','1588224, 8, 8','1588223, 8, 8'),
                             ('trust','PASS pin unchanged','PASS pin changed'),
                             ('denial','TPM []','TPM active'),
                             ('drill','source unchanged','unknown state'),
                             ('signed','COMPLETE signed','failed signed')]:
            file=path/(name+'.log')
            text=file.read_text()
            assert old in text
            file.write_text(text.replace(old,new,1))
            try:
                with contextlib.redirect_stdout(io.StringIO()):evidence(path)
            except AssertionError:print('REJECT',name,old)
            else:raise AssertionError(name)
            file.write_text(text)

if __name__=='__main__':check()
