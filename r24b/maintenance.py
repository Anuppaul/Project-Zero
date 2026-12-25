"""External evidence: exact byte replacement delta with original offsets."""
from pathlib import Path
from difflib import SequenceMatcher
import hashlib,json,sys
r=Path(__file__).resolve().parent
a=(r/'app/byteaudit-v1').read_bytes();b=(r/'app/byteaudit-v2').read_bytes()
edits=[dict(offset=i,old=a[i:j].hex(),new=b[k:l].hex()) for tag,i,j,k,l in SequenceMatcher(None,a,b,autojunk=False).get_opcodes() if tag!='equal']
x=bytearray(a)
for e in reversed(edits):
 i=e['offset'];old=bytes.fromhex(e['old']);assert x[i:i+len(old)]==old;x[i:i+len(old)]=bytes.fromhex(e['new'])
assert x==b
Path(sys.argv[1]).write_text(json.dumps(dict(before=hashlib.sha256(a).hexdigest(),after=hashlib.sha256(b).hexdigest(),before_size=len(a),after_size=len(b),edits=edits),indent=2)+'\n')
