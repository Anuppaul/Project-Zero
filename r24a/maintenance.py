"""External byte diff evidence; no opcode selection, no runtime patch interpretation."""
import difflib,hashlib,json,pathlib,sys
R=pathlib.Path(__file__).resolve().parent
def evidence(a,b):
 edits=[]
 for tag,i,j,k,l in difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes():
  if tag!='equal':edits.append({'offset_in_v1':i,'remove_hex':a[i:j].hex(),'insert_hex':b[k:l].hex()})
 out=bytearray(a)
 for e in reversed(edits):
  i=e['offset_in_v1'];old=bytes.fromhex(e['remove_hex']);new=bytes.fromhex(e['insert_hex']);assert out[i:i+len(old)]==old;out[i:i+len(old)]=new
 assert out==b
 return {'request':'Recognize DEBUG prefix independently; add debug counter before other; retain all existing behavior.','v1_sha256':hashlib.sha256(a).hexdigest(),'v2_sha256':hashlib.sha256(b).hexdigest(),'v1_size':len(a),'v2_size':len(b),'edits':edits}
if __name__=='__main__':
 a=(R/'app/logcount-v1').read_bytes();b=(R/'app/logcount-v2').read_bytes();pathlib.Path(sys.argv[1]).write_text(json.dumps(evidence(a,b),indent=2)+'\n')
