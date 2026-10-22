import base64
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM


def _get_key():
    key_b64 = os.getenv("LIONEX_AES_KEY")

    if not key_b64:
        raise RuntimeError("LIONEX_AES_KEY is not configured")

    try:
        key = base64.urlsafe_b64decode(key_b64)
    except Exception as exc:
        raise RuntimeError("Invalid LIONEX_AES_KEY") from exc

    if len(key) != 32:
        raise RuntimeError("LIONEX_AES_KEY must be 256 bits")

    return key


def encrypt_text(plaintext):
    if plaintext is None:
        return None

    aes = AESGCM(_get_key())
    nonce = os.urandom(12)

    ciphertext = aes.encrypt(
        nonce,
        plaintext.encode("utf-8"),
        None
    )

    return base64.urlsafe_b64encode(
        nonce + ciphertext
    ).decode("ascii")


def decrypt_text(encrypted):
    if encrypted is None:
        return None

    raw = base64.urlsafe_b64decode(encrypted)

    nonce = raw[:12]
    ciphertext = raw[12:]

    aes = AESGCM(_get_key())

    plaintext = aes.decrypt(
        nonce,
        ciphertext,
        None
    )

    return plaintext.decode("utf-8")


# Versioned encrypted attachment format:
# magic marker || 12-byte nonce || AES-GCM ciphertext and authentication tag.
_ATTACHMENT_MAGIC = b"LXATT1"


def _get_attachment_key():
    key_b64 = os.getenv("LIONEX_ATTACHMENT_AES_KEY")
    if not key_b64:
        raise RuntimeError("LIONEX_ATTACHMENT_AES_KEY is not configured")

    try:
        key = base64.urlsafe_b64decode(key_b64)
    except Exception as exc:
        raise RuntimeError("Invalid LIONEX_ATTACHMENT_AES_KEY") from exc

    if len(key) != 32:
        raise RuntimeError(
            "LIONEX_ATTACHMENT_AES_KEY must be 256 bits"
        )

    return key


def encrypt_attachment(plaintext):
    if not isinstance(plaintext, (bytes, bytearray, memoryview)):
        raise TypeError("Attachment content must be bytes")

    nonce = os.urandom(12)
    ciphertext = AESGCM(_get_attachment_key()).encrypt(
        nonce, bytes(plaintext), _ATTACHMENT_MAGIC
    )
    return _ATTACHMENT_MAGIC + nonce + ciphertext


def is_encrypted_attachment(data):
    return isinstance(data, (bytes, bytearray)) and data.startswith(
        _ATTACHMENT_MAGIC
    )


def decrypt_attachment(payload):
    if not is_encrypted_attachment(payload):
        raise ValueError("Not a Lionex encrypted attachment")

    start = len(_ATTACHMENT_MAGIC)
    nonce = payload[start:start + 12]
    ciphertext = payload[start + 12:]

    if len(nonce) != 12 or len(ciphertext) < 16:
        raise ValueError("Invalid encrypted attachment format")

    return AESGCM(_get_attachment_key()).decrypt(
        nonce, ciphertext, _ATTACHMENT_MAGIC
    )
