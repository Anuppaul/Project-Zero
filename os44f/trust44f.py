"""External lab provisioning from the local trust store. No server-provided anchors."""
import ssl,os
from urllib.parse import urlsplit
from cryptography import x509
from datetime import datetime,timezone

def trust():
    roots=[x509.load_der_x509_certificate(x) for x in ssl.create_default_context().get_ca_certs(binary_form=True)]
    roots=[c for c in roots if c.subject.rfc4514_string()=='CN=Flora ACS Production Proxy CA v1,O=OpenAI']
    if len(roots)!=1:raise ValueError('requires the managed lab trust store')
    root=roots[0]
    key=root.public_key().public_numbers()
    assert root.extensions.get_extension_for_class(x509.BasicConstraints).value.ca
    assert key.e==65537 and key.n.bit_length()==3072
    name=root.subject.public_bytes()
    assert len(name)<128
    return key.n.to_bytes(384,'little')+name.ljust(128,b'\0')+b''.join(dt.strftime('%y%m%d%H%M%S').encode().ljust(16,b'\0') for dt in (root.not_valid_before_utc,root.not_valid_after_utc))
def proxy():
    u=urlsplit(os.environ['HTTPS_PROXY'])
    if u.scheme!='http' or u.hostname not in ('127.0.0.1','localhost') or u.username or not u.port:
        raise ValueError('requires a managed loopback CONNECT endpoint')
    return u.port
def now():return datetime.now(timezone.utc).strftime('%y%m%d%H%M%S').encode()
