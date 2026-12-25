"""External byte packing, exact frozen components and metadata."""
import hashlib,sys
from pathlib import Path
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'r25d'))
from patch_layout import crypto
sys.path.remove(str(R.parent/"r25d"))
# Standalone SysV write32(const void *digest): returns zero on full write, 1 on failure.
# Retries EINTR and advances partial writes. No external calls.
WRITER=bytes.fromhex('4889fe ba20000000 bf01000000 b801000000 0f05 4883f8fc 74f3 4885c0 7e0b 4801c6 4829c2 75e6 31c0 c3 b801000000 c3')
# Verify manually encoded local branches with a direct execution fixture.
CAT={1:crypto(),2:WRITER}
def digest(b):return hashlib.sha256(b).digest()
