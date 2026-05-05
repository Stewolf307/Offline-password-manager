import base64
import secrets
from dataclasses import dataclass

from argon2.low_level import Type, hash_secret_raw
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


@dataclass(frozen=True)
class KdfParams:
    memory_cost_kib: int = 19456
    time_cost: int = 2
    parallelism: int = 1
    hash_len: int = 32


def b64encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("ascii")


def b64decode(data: str) -> bytes:
    return base64.urlsafe_b64decode(data.encode("ascii"))


def random_bytes(length: int) -> bytes:
    return secrets.token_bytes(length)


def derive_key(master_password: str, salt: bytes, params: KdfParams) -> bytes:
    return hash_secret_raw(
        secret=master_password.encode("utf-8"),
        salt=salt,
        time_cost=params.time_cost,
        memory_cost=params.memory_cost_kib,
        parallelism=params.parallelism,
        hash_len=params.hash_len,
        type=Type.ID,
    )


def encrypt_json_bytes(plaintext: bytes, key: bytes) -> tuple[bytes, bytes]:
    nonce = random_bytes(12)
    ciphertext = AESGCM(key).encrypt(nonce, plaintext, associated_data=None)
    return nonce, ciphertext


def decrypt_json_bytes(ciphertext: bytes, key: bytes, nonce: bytes) -> bytes:
    try:
        return AESGCM(key).decrypt(nonce, ciphertext, associated_data=None)
    except InvalidTag as exc:
        raise ValueError("Wrong master password or corrupted vault.") from exc

