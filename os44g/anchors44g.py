"""Offline provisioning of two constrained issuer profiles. No network or private keys."""
from pathlib import Path
from cryptography import x509
from cryptography.hazmat.primitives.asymmetric import padding,ec
from cryptography.hazmat.primitives import serialization,hashes
import json,hashlib

def bundle(root,intermediates):
    key=root.public_key()
    assert key.key_size==4096 and key.public_numbers().e==65537
    assert root.extensions.get_extension_for_class(x509.BasicConstraints).value.ca
    def valid(cert):
        return [x.strftime('%y%m%d%H%M%S') for x in (cert.not_valid_before_utc,cert.not_valid_after_utc)]
    profiles=[]
    for cert in intermediates:
        assert cert.issuer==root.subject
        assert cert.signature_algorithm_oid==x509.SignatureAlgorithmOID.RSA_WITH_SHA256
        key.verify(cert.signature,cert.tbs_certificate_bytes,padding.PKCS1v15(),hashes.SHA256())
        bc=cert.extensions.get_extension_for_class(x509.BasicConstraints).value
        assert bc.ca and bc.path_length==0
        assert cert.extensions.get_extension_for_class(x509.KeyUsage).value.key_cert_sign
        assert cert.public_key().key_size==2048 and cert.public_key().public_numbers().e==65537
        data=cert.public_bytes(serialization.Encoding.DER)
        point=cert.public_key().public_numbers().n.to_bytes(256,'big')
        profiles.append(dict(digest=hashlib.sha256(data).hexdigest(),size=len(data),subject=cert.subject.public_bytes().hex(),
                             tbs=data.index(cert.tbs_certificate_bytes),length=len(cert.tbs_certificate_bytes),
                             signature=data.index(cert.signature),point=data.index(point),valid=valid(cert)))
    return dict(root_sha256=root.fingerprint(hashes.SHA256()).hex(),valid=valid(root),
                modulus=key.public_numbers().n.to_bytes(512,'little').hex(),issuers=profiles)

if __name__=='__main__':
    import sys
    root=x509.load_pem_x509_certificate(Path(sys.argv[1]).read_bytes())
    assert root.fingerprint(hashes.SHA256()).hex()=='96bcec06264976f37460779acf28c5a7cfe8a3c0aae11a8ffcee05c0bddf08c6'
    obj=bundle(root,[x509.load_der_x509_certificate(Path(n).read_bytes()) for n in sys.argv[2:]])
    assert json.loads(Path(__file__).with_name('anchors.json').read_text())==obj
    print('PASS public RSA-4096 root fingerprint and signed RSA-2048 intermediate profiles',len(obj['issuers']))
