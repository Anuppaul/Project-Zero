"""Disposable HTTPS test origin and isolated certificate hierarchy. External tooling only."""
import layout44h
import socket,ssl,tempfile,threading,ipaddress
from pathlib import Path
from datetime import datetime,timedelta,timezone
from contextlib import contextmanager
from cryptography import x509
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization,hashes
from anchors44g import bundle
from unittest.mock import patch
import authority44g,native44g

def hierarchy():
    now=datetime.now(timezone.utc)
    def make(name,bits,issuer=None,depth=None):
        key=rsa.generate_private_key(public_exponent=65537,key_size=bits)
        subject=x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME,name)])
        ca=depth is not None
        b=(x509.CertificateBuilder().subject_name(subject).issuer_name(issuer[1].subject if issuer else subject)
           .serial_number(x509.random_serial_number()).public_key(key.public_key())
           .not_valid_before(now-timedelta(days=1)).not_valid_after(now+timedelta(days=7))
           .add_extension(x509.BasicConstraints(ca,depth),critical=True)
           .add_extension(x509.KeyUsage(not ca,False,not ca,False,False,ca,ca,False,False),critical=True))
        if not ca:
            b=b.add_extension(x509.ExtendedKeyUsage([x509.ExtendedKeyUsageOID.SERVER_AUTH]),critical=False)
            b=b.add_extension(x509.SubjectAlternativeName([x509.DNSName('www.'+name),x509.DNSName(name)]),critical=False)
        return key,b.sign(issuer[0] if issuer else key,hashes.SHA256())
    root=make('Zero private test root',4096,depth=1)
    issuer=make('Zero private test issuer',2048,root,0)
    key,leaf=make('atlas.test',2048,issuer)
    return bundle(root[1],[issuer[1]]),issuer[1],key,leaf

@contextmanager
def origin(site):
    policy,issuer,key,leaf=hierarchy()
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version=ctx.maximum_version=ssl.TLSVersion.TLSv1_3
    ctx.num_tickets=0
    ctx.set_ecdh_curve('prime256v1')
    with tempfile.TemporaryDirectory() as path:
        f=Path(path)/'server.pem'
        pem=serialization.Encoding.PEM
        f.write_bytes(key.private_bytes(pem,serialization.PrivateFormat.PKCS8,serialization.NoEncryption())+leaf.public_bytes(pem)+issuer.public_bytes(pem))
        ctx.load_cert_chain(f)
    requests=[]
    with socket.socket() as listener:
        listener.bind(('127.0.0.1',0));listener.listen(2);listener.settimeout(.25)
        done=threading.Event()
        def serve():
            while not done.is_set():
                try:conn,_=listener.accept()
                except TimeoutError:continue
                except OSError:return
                with conn:
                    conn.settimeout(10)
                    try:
                        with ctx.wrap_socket(conn,server_side=True) as peer:
                            data=b''
                            while not data.endswith(b'\r\n\r\n'):
                                piece=peer.recv(4096)
                                if not piece or len(data)>4096:break
                                data+=piece
                            if not data:continue
                            requests.append((peer.version(),peer.cipher()[0],data))
                            path=data.split(b' ')[1]
                            mime,page=site[path]
                            print('Origin',peer.version(),peer.cipher()[0],data.split(b'\r\n')[:2],len(page))
                            peer.sendall(b'HTTP/1.1 200 OK\r\nContent-Type: %s\r\nContent-Length: %d\r\nConnection: close\r\n\r\n'%(mime,len(page))+page)
                            peer.settimeout(.25)
                            peer.unwrap()
                    except OSError:pass
        t=threading.Thread(target=serve,daemon=True);t.start()
        try:
            with patch.object(native44g,"origin_ipv4",ipaddress.IPv4Address("10.0.2.2")),patch.object(authority44g,'ANCHORS',policy),patch.object(native44g,'direct_port',listener.getsockname()[1]):
                yield listener.getsockname()[1],requests
        finally:
            done.set()
            listener.close()
            t.join(.5)
