"""Literal native clock adapter, R22-D byte reuse, rel32 layout only."""
import importlib.util,pathlib,struct,sys,hashlib
ROOT=pathlib.Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('r22d_layout',ROOT.parent/'r22d'/'layout.py')
old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
Image=old.Image
def component():
 raw,entries=old.component();_,m=old.build('client')
 now=m['now']-m['policy']
 assert raw[now:now+9]==bytes.fromhex('4883ec18b8e4000000')
 a=Image();a.b.extend(raw);a.labels.update(entries)
 # Replace exactly the old entry instructions with rel32 detour and NOPs.
 a.b[now:now+9]=b'\xe9'+struct.pack('<i',len(raw)-now-5)+b'\x90'*4
 h,L,j=a.h,a.label,a.rel
 L('clock.adapter')
 j('488b05','clock.slot')  # immutable process-local pointer, zero by default
 h('4885c0');j('0f84','clock.syscall')
 # Align stack for SysV call regardless of original internal call alignment.
 h('55 4889e5 4883e4f0 4883ec10 bf01000000 4889e6 ffd0 85c0');j('0f85','clock.retry')
 h('4869042400ca9a3b 4803442408 4889ec 5d c3')
 L('clock.retry');h('4889ec 5d')
 L('clock.syscall');h('4883ec18 b8e4000000 bf01000000 4889e6 0f05 4885c0');j('0f85','clock.error')
 h('4869042400ca9a3b 4803442408 4883c418 c3')
 L('clock.error');h('4883c418 48c7c0ffffffff c3')
 while len(a.b)%8:h('90')
 L('clock.slot');h('0000000000000000')
 b=a.finish()
 return b,{**entries,'clock.slot':a.labels['clock.slot'],'clock.adapter':a.labels['clock.adapter']}
if __name__=='__main__':
 out=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else ROOT;out.mkdir(parents=True,exist_ok=True)
 b,m=component()
 (out/'network.bin').write_bytes(b);(out/'network.hex').write_text(b.hex(' ')+'\n')
 (out/'network.map').write_text(''.join(f'{v:04x} {k}\n' for k,v in m.items()))
 print(len(b),hashlib.sha256(b).hexdigest())
