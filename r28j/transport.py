"""Optional host JSON framing only. No byte expansion, instruction selection or execution."""
import json,sys
LIMIT=1048576
def frame(m):
 if type(m) is not dict or set(m)!= {'version','target','size','records'} or m['version']!='PZ-BGF/1' or m['target']!='linux-x86_64-elf':raise ValueError('manifest fields')
 if type(m['size']) is not int or not 64<=m['size']<=LIMIT:raise ValueError('size')
 records=m['records']
 if type(records) is not list or not 1<=len(records)<=8192:raise ValueError('record count')
 parts=[];total=len(b"PZ-BGF/1 linux-x86_64-elf\n")+len(str(m["size"]))+1
 for r in records:
  if type(r) is not str or not r or len(r)>2*LIMIT+1 or '\n' in r or '\r' in r or '\x00' in r:raise ValueError('record framing')
  value=r.encode('ascii')+b'\n';total+=len(value)
  if total>3*LIMIT:raise ValueError('wire size')
  parts.append(value)
 data=b'PZ-BGF/1 linux-x86_64-elf\n'+str(m['size']).encode()+b'\n'+b''.join(parts)
 if len(data)>3*LIMIT:raise ValueError('wire size')
 return data
def pairs(items):
 out={}
 for k,v in items:
  if k in out:raise ValueError('duplicate field')
  out[k]=v
 return out
def main():
 try:
  if len(sys.argv)!=2:raise ValueError('usage: transport.py manifest.json')
  with open(sys.argv[1],'rb') as f:raw=f.read(8*LIMIT+1)
  if len(raw)>8*LIMIT:raise ValueError('JSON size')
  sys.stdout.buffer.write(frame(json.loads(raw,object_pairs_hook=pairs)))
 except (ValueError,UnicodeError,OSError,RecursionError) as e:
  print('manifest framing refused:',e,file=sys.stderr);return 2
 return 0
if __name__=='__main__':sys.exit(main())

