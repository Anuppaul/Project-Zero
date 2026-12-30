"""External VM qualification of lab-only native signing.
Private exponent sent over live COM1 only after test guest requests it.
No private material in EFI, drive image, command arguments, files or logs.
"""
import hashlib, json, os, pathlib, re, select, struct, subprocess, sys, tempfile, time
from cryptography.hazmat.primitives.asymmetric import rsa,padding
from cryptography.hazmat.primitives import hashes
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'os31-boot'))
sys.path.insert(0,str(ROOT/'os31l'))
from build import Bytes
from release_media import make
from manager_n import pack
from crypto import emit
READY=b'PZNATIVE-SIGN-READY\r\n'
RESULT=b'PZNATIVE-SIGN-RESULT\r\n'

def efi_image(message,modulus):
    assert len(modulus)==256
    a=Bytes();h,L,r=a.h,a.l,a.r
    L('entry');h('fa 4883ec38 fc')
    r('e8','sign_uart_init')
    r('488d0d','sign_ready');h('ba'+struct.pack('<I',len(READY)).hex());r('e8','sign_tx')
    # Wait for 256 live COM1 bytes; private exponent is never part of the image.
    r('488d3d','sign_private');h('b900010000')
    L('sign_rx_wait');h('66bafd03 ec a801');r('0f84','sign_rx_wait')
    h('66baf803 ec aa ffc9');r('0f85','sign_rx_wait')
    r('488d0d','sign_message');h('ba'+struct.pack('<I',len(message)).hex())
    r('4c8d05','sign_private');r('4c8d0d','sign_modulus')
    r('488d05','sign_signature');h('4889442420');r('e8','n_sign')
    r('488905','sign_status')
    # Clear the private exponent's entire input area before returning anything.
    r('488d3d','sign_private');h('31c0 b920000000 f348ab');r('488d05','sign_private');r('488905','sign_address')
    r('488d0d','sign_result');h('ba'+struct.pack('<I',len(RESULT)).hex());r('e8','sign_tx')
    r('488d0d','sign_status');h('ba10000000');r('e8','sign_tx')
    r('488d0d','sign_signature');h('ba00010000');r('e8','sign_tx')
    L('sign_halt');h('fa f4 ebfd')
    L('sign_uart_init')
    h('66baf903 30c0 ee 66bafb03 b080 ee 66baf803 b001 ee 66baf903 30c0 ee 66bafb03 b003 ee 66bafa03 b0c7 ee 66bafc03 b00b ee c3')
    L('sign_tx');h('4189d1')
    L('sign_tx_next');h('448a01 66bafd03')
    L('sign_tx_wait');h('ec a820');r('0f84','sign_tx_wait')
    h('66baf803 4488c0 ee 48ffc1 41ffc9');r('0f85','sign_tx_next');h('c3')
    for name,value in [('sign_message',message),('sign_modulus',modulus),('sign_ready',READY),('sign_result',RESULT)]:
        L(name);a.raw.extend(value)
    emit(a,include_signer=True)
    return pack(a,b'PZNATIVE-SIGN-TEST',aliases={'sign_private':0x1000,'sign_signature':0x1100,'sign_status':0x1200,'sign_address':0x1208})

def memory_file(name,data):
    fd=os.memfd_create(name,os.MFD_CLOEXEC)
    with os.fdopen(os.dup(fd),'wb') as out:out.write(data)
    return fd

class SerialReader:
    def __init__(self,proc,fd):self.proc=proc;self.fd=fd;self.data=bytearray()
    def _read(self,until):
        if not select.select([self.fd],[],[],max(0,until-time.monotonic()))[0]:
            raise TimeoutError('VM serial timeout')
        block=os.read(self.fd,65536)
        if not block:raise RuntimeError('VM exited before complete receipt: '+self.proc.stderr.read(4096).decode(errors='replace'))
        self.data.extend(block)
    def marker(self,marker,timeout=45):
        until=time.monotonic()+timeout
        while marker not in self.data:self._read(until)
        del self.data[:self.data.index(marker)+len(marker)]
    def take(self,n,timeout=45):
        until=time.monotonic()+timeout
        while len(self.data)<n:self._read(until)
        result=bytes(self.data[:n]);del self.data[:n]
        return result

def qmp_command(proc,name,args=None):
    obj={'execute':name}
    if args:obj['arguments']=args
    proc.stdin.write(json.dumps(obj).encode()+b'\n')
    while True:
        if not select.select([proc.stdout],[],[],5)[0]:raise TimeoutError('QMP')
        result=json.loads(proc.stdout.readline())
        if 'event' not in result:
            assert 'return' in result
            return result['return']

def qmp_zero(proc,address):
    result=qmp_command(proc,'human-monitor-command',{'command-line':f'x /32gx {address:#x}'})
    words=[]
    for line in result.splitlines():
        if ':' in line:words += re.findall(r'0x([0-9a-fA-F]+)',line.split(':',1)[1])
    assert len(words)==32 and all(int(word,16)==0 for word in words),'private input area not zero'

def check():
    message=(ROOT/'os31k/BOOTX64.EFI').read_bytes()
    key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
    nums=key.private_numbers()
    modulus=nums.public_numbers.n.to_bytes(256,'little')
    disk=memory_file('pz-sign-test-disk',make(efi_image(message,modulus)))
    vars=memory_file('pz-sign-test-vars',pathlib.Path(os.environ['OVMF_VARS']).read_bytes())
    qemu=os.environ['QEMU']
    print(subprocess.check_output([qemu,'-version'],text=True).splitlines()[0],flush=True)
    qmpdir=tempfile.TemporaryDirectory();serial_path=qmpdir.name+'/serial'
    for suffix in ('.in','.out'):os.mkfifo(serial_path+suffix,0o600)
    tx=os.open(serial_path+'.in',os.O_RDWR|os.O_NONBLOCK);rx=os.open(serial_path+'.out',os.O_RDWR|os.O_NONBLOCK)
    args=[qemu,'-L',os.environ['QEMU_DATA'],'-machine','q35,accel=tcg','-cpu','qemu64,+nx','-m','256','-nodefaults','-display','none','-monitor','none','-qmp','stdio','-serial','pipe:'+serial_path,'-no-reboot','-nic','none',
      '-drive',f"if=pflash,unit=0,format=raw,readonly=on,file={os.environ['OVMF_CODE']}",
      '-drive',f'if=pflash,unit=1,format=raw,file=/proc/self/fd/{vars}',
      '-drive',f'if=none,format=raw,id=esp,readonly=on,file=/proc/self/fd/{disk}',
      '-device','virtio-blk-pci,drive=esp,bootindex=1']
    secret=bytearray(nums.d.to_bytes(256,'little'))
    proc=None
    try:
        proc=subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0,pass_fds=(disk,vars))
        assert 'QMP' in json.loads(proc.stdout.readline())
        qmp_command(proc,'qmp_capabilities')
        serial=SerialReader(proc,rx);serial.marker(READY)
        start=time.monotonic()
        sent=0
        while sent<len(secret):sent+=os.write(tx,memoryview(secret)[sent:])
        serial.marker(RESULT)
        status,address=struct.unpack('<qQ',serial.take(16))
        signature=serial.take(256)
        elapsed=time.monotonic()-start
        assert status==0,status
        reference=key.sign(message,padding.PKCS1v15(),hashes.SHA256())
        assert signature[::-1]==reference
        key.public_key().verify(signature[::-1],message,padding.PKCS1v15(),hashes.SHA256())
        print('PASS QEMU/OVMF native n_sign exact 256-byte COM1 signature; independent RSA reference verified',flush=True)
        print(f'PASS actual {len(message)}-byte R31-K EFI input; elapsed {elapsed:.3f}s; signature_sha256={hashlib.sha256(signature).hexdigest()}',flush=True)
        qmp_zero(proc,address)
        print('PASS independent QMP readback: all 32 qwords of private input area zero')
        print('PASS private exponent received through live COM1 after ready; guest input area cleared; EFI and disk contain no private key; no private data written to files',flush=True)
    finally:
        secret[:]=bytes(256)
        if proc:
            proc.terminate()
            try:proc.communicate(timeout=5)
            except subprocess.TimeoutExpired:proc.kill();proc.communicate()
        os.close(disk);os.close(vars);os.close(rx);os.close(tx);qmpdir.cleanup()

if __name__=='__main__':check()
