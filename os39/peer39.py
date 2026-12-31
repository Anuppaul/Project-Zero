"""External interoperability witness. The DTLS server is the system OpenSSL."""
import ctypes as c, socket, struct, os
P,I,S=c.c_void_p,c.c_int,c.c_char_p
lib=c.CDLL('libssl.so.3')
def api(name,out,*args):
    fn=getattr(lib,name)
    fn.argtypes=args
    fn.restype=out
    return fn
callback=c.CFUNCTYPE(c.c_uint,P,S,P,c.c_uint)
method=api('DTLS_server_method',P)
context=api('SSL_CTX_new',P,P)
ciphers=api('SSL_CTX_set_cipher_list',I,P,S)
register=api('SSL_CTX_set_psk_server_callback',None,P,callback)
create=api('SSL_new',P,P)
dgram=api('BIO_new_dgram',P,I,I)
control=api('BIO_ctrl',c.c_long,P,I,c.c_long,P)
attach=api('SSL_set_bio',None,P,P,P)
accept=api('SSL_accept',I,P)
error=api('SSL_get_error',I,P,I)
read=api('SSL_read',I,P,P,I)
write=api('SSL_write',I,P,P,I)
release=api('SSL_free',None,P)
finish=api('SSL_CTX_free',None,P)
version=api('SSL_get_version',S,P)
suite=api('SSL_get_current_cipher',P,P)
cipher=api('SSL_CIPHER_get_name',S,P)
clear=api('ERR_clear_error',None)
def endpoint():
    s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
    s.bind(('127.0.0.1',0))
    s.setblocking(False)
    return s
class Peer:
    def __init__(self,key):
        self.key=key
        self.identities=[]
        self.sock=endpoint()
        self.addr=self.sock.getsockname()
        self.ctx=context(method())
        assert self.ctx and ciphers(self.ctx,b'PSK-AES128-CCM')==1
        @callback
        def lookup(ssl,identity,dst,size):
            if identity!=b'zero' or size<len(self.key):return 0
            self.identities.append(identity)
            c.memmove(dst,self.key,len(self.key))
            return len(self.key)
        self.lookup=lookup
        register(self.ctx,lookup)
        self.ssl=None
        self.accepted=self.refused=0
        self.inbox=[]
        self.online=False
        self.blocked=False
        self.reply=True
    def close(self):
        if self.ssl:release(self.ssl)
        finish(self.ctx)
        self.sock.close()
    def advance(self):
        try:data,src=self.sock.recvfrom(2048,socket.MSG_PEEK)
        except BlockingIOError:return
        if self.blocked:
            self.sock.recv(2048)
            return
        if data[:3]==b'\x16\xfe\xfd' and data[13:14]==b'\1':
            if self.ssl:release(self.ssl)
            self.online=False
            self.ssl=create(self.ctx)
            bio=dgram(self.sock.fileno(),0)
            assert self.ssl and bio
            # The socket is local and unconnected so a new client port can reconnect.
            sockaddr=struct.pack('H',socket.AF_INET)+struct.pack('!H',src[1])+socket.inet_aton(src[0])+bytes(8)
            assert control(bio,44,0,sockaddr)>0  # BIO_CTRL_DGRAM_SET_PEER
            attach(self.ssl,bio,bio)
        if not self.ssl:
            self.sock.recv(2048)
            return
        clear()
        buf=c.create_string_buffer(1500)
        n=read(self.ssl,buf,len(buf)) if self.online else accept(self.ssl)
        if n<=0:
            if error(self.ssl,n) not in (2,3):
                self.refused+=1
                release(self.ssl)
                self.ssl=None
                self.online=False
            return
        if not self.online:
            assert version(self.ssl)==b'DTLSv1.2' and cipher(suite(self.ssl))==b'PSK-AES128-CCM'
            self.online=True
            self.accepted+=1
            return
        self.inbox.append(buf.raw[:n])
        if self.reply:
            value=buf.raw[:n] if self.reply is True else self.reply
            assert write(self.ssl,value,len(value))==len(value)
