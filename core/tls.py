from datetime import datetime, timedelta, timezone
from ipaddress import IPv4Address
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID


def identity(root: Path, ip: str):
    address = IPv4Address(ip)
    folder = root / "tls" / str(address)
    folder.mkdir(parents=True, exist_ok=True)
    cert, key, ca = (
        folder / "server.pem",
        folder / "private.pem",
        folder / "PhoneBridge.cer",
    )
    now = datetime.now(timezone.utc)
    if all(p.is_file() for p in (cert, key, ca)):
        old = x509.load_pem_x509_certificate(cert.read_bytes())
        if old.not_valid_after_utc > now + timedelta(days=1):
            return cert, key, ca
    # A one-use issuer. Its signing key never goes to disk.
    issuer = ec.generate_private_key(ec.SECP256R1())
    leaf = ec.generate_private_key(ec.SECP256R1())

    def name(label):
        return x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, label)])

    subject = name("PhoneBridge Local " + ip)

    def base(pub, cn, is_ca):
        return (
            x509.CertificateBuilder()
            .subject_name(cn)
            .issuer_name(subject)
            .public_key(pub)
            .serial_number(x509.random_serial_number())
            .not_valid_before(now - timedelta(minutes=10))
            .not_valid_after(now + timedelta(days=365 if is_ca else 180))
            .add_extension(
                x509.BasicConstraints(ca=is_ca, path_length=0 if is_ca else None), True
            )
            .add_extension(
                x509.KeyUsage(
                    not is_ca, False, False, False, False, is_ca, is_ca, None, None
                ),
                True,
            )
            .add_extension(x509.SubjectKeyIdentifier.from_public_key(pub), False)
            .add_extension(
                x509.AuthorityKeyIdentifier.from_issuer_public_key(issuer.public_key()),
                False,
            )
        )

    root_cert = base(issuer.public_key(), subject, True).sign(issuer, hashes.SHA256())
    server = (
        base(leaf.public_key(), name(ip), False)
        .add_extension(x509.SubjectAlternativeName([x509.IPAddress(address)]), False)
        .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), False)
        .sign(issuer, hashes.SHA256())
    )
    pem = serialization.Encoding.PEM
    key.write_bytes(
        leaf.private_bytes(
            pem, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
        )
    )
    ca.write_bytes(root_cert.public_bytes(serialization.Encoding.DER))
    cert.write_bytes(server.public_bytes(pem))
    return cert, key, ca
