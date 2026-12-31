"""Change one observation per suite and require rejection of every copy."""
from verify43f import COUNT,evidence,HERE,Path
import tempfile,contextlib,io,shutil

def negative(root=HERE):
    if not __debug__:raise RuntimeError('enable assertions')
    changes={'base':('DISK both same True','DISK both same False'),
             'before':('16896, 0, 16896','16896, 1, 0'),
             'after':('live False','live True'),
             'check':('1622528, 13, 14','1622528, 13, 12'),
             'power':('CUT pmbr (1024, 1, 512)','CUT pmbr (1024, 0, 1024)'),
             'deny':('TPM []','TPM unverified'),
             'binding':('ORDINARY 1 (16896, 1, 0)','ORDINARY 1 (16896, 0, 16896)'),
             'drill':('PASS repeatable copy drill','failed copy drill')}
    assert set(changes)==set(COUNT)
    with tempfile.TemporaryDirectory() as td:
        path=Path(td)
        for name in COUNT:shutil.copy(root/(name+'.log'),path)
        evidence(path)
        for name,(old,new) in changes.items():
            file=path/(name+'.log')
            text=file.read_text()
            assert old in text
            file.write_text(text.replace(old,new,1))
            try:
                with contextlib.redirect_stdout(io.StringIO()):evidence(path)
            except AssertionError:print('REJECT',name,old)
            else:raise AssertionError(name)
            file.write_text(text)

if __name__=='__main__':negative()
