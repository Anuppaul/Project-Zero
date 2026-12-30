"""Independent i440FX/IDE black-box replay. No guest monitor, debugger or debug port."""
from pathlib import Path
import gzip, hashlib, os, select, shutil, subprocess, tempfile, time

def read(count,limit):
    out=b''
    while len(out)<count:
        if not select.select([proc.stdout],[],[],max(0,limit-time.monotonic()))[0]:
            raise TimeoutError('serial deadline')
        part=os.read(proc.stdout.fileno(),count-len(out))
        if not part:raise RuntimeError('guest quit')
        out+=part
    return out

def transact():
    banner=b'Project Zero R31-B | resident ready | COM1 115200 8N1\r\n'
    seen=bytearray()
    deadline=time.monotonic()+60
    while not seen.endswith(banner):
        seen+=read(1,deadline)
        assert len(seen)<65536
    # Exercise the full byte domain twice before generating fresh challenges.
    stream=bytes(range(255,-1,-1))*2+os.urandom(512)
    total=stamp=0
    receipts=hashlib.sha256()
    for cmd in stream:
        proc.stdin.write(bytes([cmd]))
        packet=read(32,time.monotonic()+5)
        if cmd:
            total+=1
            stamp^=cmd
            stamp=((stamp*128)%(2**64)+stamp//(2**57)+total)%(2**64)
        want=b'PZACK002'+b''.join(n.to_bytes(8,'little') for n in (cmd,total,stamp))
        assert packet==want,(packet.hex(),want.hex())
        receipts.update(packet)
    assert not select.select([proc.stdout],[],[],.05)[0] and proc.poll() is None
    print('PASS i440FX/IDE 384 MiB serial-only replay',len(stream),'verified responses,',
          total,'accepted,',len(stream)-total,'denied')
    print('  input SHA256',hashlib.sha256(stream).hexdigest(),'response SHA256',receipts.hexdigest())

if __name__=='__main__':
    if not __debug__:raise RuntimeError('assertions required')
    folder=Path(__file__).resolve().parent
    code=os.getenv('OVMF_CODE','/usr/share/OVMF/OVMF_CODE_4M.fd')
    template=os.getenv('OVMF_VARS','/usr/share/OVMF/OVMF_VARS_4M.fd')
    args=[os.getenv('QEMU','qemu-system-x86_64')]
    if os.getenv('QEMU_DATA'):args+=['-L',os.environ['QEMU_DATA']]
    with tempfile.TemporaryDirectory() as td:
        disk=Path(td)/'media.img'
        disk.write_bytes(gzip.decompress((folder/'project-zero-r31b.img.gz').read_bytes()))
        nvram=shutil.copyfile(template,Path(td)/'vars.fd')
        args+=['-machine','pc,accel=tcg','-m','384','-nodefaults','-no-reboot','-nic','none',
               '-display','none','-monitor','none','-serial','stdio',
               '-drive',f'format=raw,if=pflash,unit=0,readonly=on,file={code}',
               '-drive',f'format=raw,if=pflash,unit=1,file={nvram}',
               '-drive',f'format=raw,if=ide,index=0,snapshot=on,file={disk}']
        with subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE,bufsize=0) as proc:
            try:transact()
            finally:
                proc.terminate()
                try:proc.wait(timeout=5)
                except subprocess.TimeoutExpired:proc.kill()
