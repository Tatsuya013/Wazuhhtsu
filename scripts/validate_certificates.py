
from pathlib import Path
from datetime import datetime, timezone

from cryptography import x509
from cryptography.hazmat.primitives import serialization


ROOT = Path(__file__).resolve().parent.parent

CERT_DIR = (
    ROOT / "wazuh" / "single-node"
    / "config" / "wazuh_indexer_ssl_certs"
)

CERTIFICATES = {
    "root-ca": (
        "root-ca.key",
        "root-ca"
    ),
    "root-ca-manager": (
        "root-ca-manager.key",
        "root-ca-manager"
    ),
    "admin": (
        "admin-key.pem",
        "root-ca"
    ),
    "wazuh.indexer": (
        "wazuh.indexer-key.pem",
        "root-ca"
    ),
    "wazuh.dashboard": (
        "wazuh.dashboard-key.pem",
        "root-ca"
    ),
    "wazuh.manager": (
        "wazuh.manager-key.pem",
        "root-ca-manager"
    ),
}


def load_certificate(name):
    path = CERT_DIR / f"{name}.pem"

    return x509.load_pem_x509_certificate(
        path.read_bytes()
    )


def validate_expiration(certificate):
    now = datetime.now(timezone.utc)

    if not (
        certificate.not_valid_before_utc
        <= now
        <= certificate.not_valid_after_utc
    ):
        raise ValueError("Certificate expired or not yet valid")


def validate_key(certificate, key_name):
    private_key = serialization.load_pem_private_key(
        (CERT_DIR / key_name).read_bytes(),
        password=None
    )

    def public_bytes(key):
        return key.public_bytes(
            serialization.Encoding.DER,
            serialization.PublicFormat.SubjectPublicKeyInfo
        )

    if public_bytes(certificate.public_key()) != public_bytes(
        private_key.public_key()
    ):
        raise ValueError("Private key does not match certificate")


def validate_signature(certificate, issuer):
    certificate.verify_directly_issued_by(issuer)


def validate_identity(certificate, name):
    if not name.startswith("wazuh."):
        return

    san = certificate.extensions.get_extension_for_class(
        x509.SubjectAlternativeName
    ).value

    dns_names = san.get_values_for_type(x509.DNSName)

    if name not in dns_names:
        raise ValueError(f"Expected DNS identity: {name}")


def main():
    failures = 0

    print("=== WazInho TLS Validation ===\n")

    for name, (key_name, issuer_name) in CERTIFICATES.items():
        try:
            certificate = load_certificate(name)
            issuer = load_certificate(issuer_name)

            validate_expiration(certificate)
            validate_key(certificate, key_name)
            validate_signature(certificate, issuer)
            validate_identity(certificate, name)

            print(f"[OK] {name}")
            print("     Signature: valid")
            print("     Private key: matches")
            print("     Validity: valid")
            print(
                f"     Expires: "
                f"{certificate.not_valid_after_utc}"
            )

        except Exception as error:
            failures += 1
            print(f"[FAIL] {name}: {error}")

    print()

    if failures:
        print(f"[FAIL] {failures} validation error(s)")
        raise SystemExit(1)

    print("[OK] All certificate checks passed")


if __name__ == "__main__":
    main()
