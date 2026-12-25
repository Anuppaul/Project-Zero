"""External human-readable view of fixed native inventory records."""
import json,struct,sys
KINDS={1:'STAGE',2:'LIVE_JOURNAL',3:'DONE_JOURNAL',4:'RECOVERED_JOURNAL',5:'KI_WORK',6:'KI_RETIRED',7:'KI_QUARANTINE',8:'PENDING',9:'UNKNOWN_RESERVED',10:'KL_QUARANTINE'}
def decode(b):
 if len(b)<256:raise ValueError('truncated header')
 magic,state,count,gen,flags,seen,c,p=struct.unpack_from('<8sIIQII44s44s',b)
 if magic not in (b'PZKK001\0',b'PZKM002\0') or count>256 or seen>256 or count>seen or len(b)!=256+160*count or state not in (0,1,2) or flags&~7 or any(b[120:256]):raise ValueError('invalid header')
 def name(s):return s.rstrip(b'\0').decode('ascii')
 rows=[]
 for off in range(256,len(b),160):
  kind,status,role,rflags,expect,n,r=struct.unpack_from('<IIIIQ64s44s',b,off)
  if kind not in KINDS or (magic==b'PZKK001\0' and kind==10) or any(b[off+132:off+160]):raise ValueError('invalid record')
  rows.append(dict(kind=kind,status=status,role=role,flags=rflags,expected=expect,name=name(n),receipt=name(r)))
 return dict(version=1 if magic==b'PZKK001\0' else 2,state=state,generation=gen,flags=flags,seen=seen,current=name(c),previous=name(p),records=rows)
def human(d):
 out=dict(d);out['state']=['EMPTY','CANONICAL','INVALID'][d['state']]
 out['current_missing']=bool(d['current'] and not d['flags']&1);out['previous_missing']=bool(d['previous'] and not d['flags']&2);out['ambiguity']=bool(d['flags']&4)
 out['records']=[]
 for x in d['records']:
  y=dict(x);y['kind']=KINDS[x['kind']]
  y['status']={1:'VALID',2:'UNIDENTIFIED',3:'INVALID',4:'BUSY',5:'UNEXAMINED'}[x['status']]
  y['role']=({1:'CURRENT',2:'PREVIOUS',3:'RECEIPT_REFERENCED',4:'ORPHAN',5:'UNRESOLVED'} if x['kind']==1 else {0:'NONE',1:'OBSERVED_CURRENT_MATCH',2:'NOT_CURRENT_MATCH',3:'UNKNOWN_STATE'}).get(x['role'],'NONE')
  if x['kind'] in (2,3,4):y['receipt_missing_stage']=bool(x['flags']&1)
  if d['version']==2:
   if x['kind']==10:
    y['role']={6:'RETAINED_NO_LOCAL_CONFLICT',7:'RETAINED_CONFLICTED'}[x['role']]
    y['original_stage']=x['receipt']
    y['encoded_generation']=x['expected']
    for bit,label in enumerate(('original_present','duplicate_nonce','current_ref','previous_ref','receipt_ref','future_generation','unknown_state')):y[label]=bool(x['flags']&(1<<bit))
   elif x['kind'] in (1,2,3,4):
    shift=0 if x['kind']==1 else 1
    y['quarantine_match']=bool(x['flags']&(1<<shift))
    y['multiple_quarantine_matches']=bool(x['flags']&(2<<shift))
  out['records'].append(y)
 return out
if __name__=='__main__':print(json.dumps(human(decode(sys.stdin.buffer.read())),indent=2))
