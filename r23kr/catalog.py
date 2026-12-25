"""External frozen catalog loading only."""
import importlib.util,pathlib
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
s=importlib.util.spec_from_file_location('_kq_catalog',ROOT/'r23kq/catalog.py');KQ=importlib.util.module_from_spec(s);s.loader.exec_module(KQ)
STAGE,DEST=KQ.STAGE,KQ.DEST
NAMES=(STAGE,DEST,*('.pz-kr-retained-'+str(i) for i in range(3)))
MAGIC=b'PZKR001\0'
def bundle():return KQ.bundle()
def sha_body():return KQ.components()[2]
