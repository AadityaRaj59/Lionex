from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import os
import base64


def encrypt_data(plaintext: str, key: bytes) -> str:
    nonce = os.urandom(12)

    aes = AESGCM(key)

    ciphertext = aes.encrypt(
        nonce,
        plaintext.encode("utf-8"),
        None
    )

    encrypted = nonce + ciphertext

    return base64.b64encode(encrypted).decode("utf-8")


def decrypt_data(encrypted_data: str, key: bytes) -> str:
    encrypted = base64.b64decode(encrypted_data)

    nonce = encrypted[:12]
    ciphertext = encrypted[12:]

    aes = AESGCM(key)

    plaintext = aes.decrypt(
        nonce,
        ciphertext,
        None
    )

    return plaintext.decode("utf-8")


def generate_key() -> bytes:
    return AESGCM.generate_key(bit_length=256)
