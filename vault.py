import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

from crypto import (
    KdfParams,
    b64decode,
    b64encode,
    decrypt_json_bytes,
    derive_key,
    encrypt_json_bytes,
    random_bytes,
)


VAULT_VERSION = 1
DEFAULT_VAULT_PATH = Path("passwords.vault")


def empty_vault_data() -> dict[str, Any]:
    return {"entries": {}}


def create_vault(path: Path, master_password: str) -> None:
    if path.exists():
        raise FileExistsError(f"Vault already exists: {path}")

    params = KdfParams()
    salt = random_bytes(16)
    key = derive_key(master_password, salt, params)
    nonce, ciphertext = encrypt_json_bytes(
        json.dumps(empty_vault_data(), separators=(",", ":")).encode("utf-8"),
        key,
    )

    envelope = {
        "version": VAULT_VERSION,
        "kdf": "argon2id",
        "kdf_params": asdict(params),
        "salt": b64encode(salt),
        "nonce": b64encode(nonce),
        "ciphertext": b64encode(ciphertext),
    }
    write_envelope(path, envelope)


def load_vault(path: Path, master_password: str) -> dict[str, Any]:
    envelope = read_envelope(path)
    key = derive_key_from_envelope(master_password, envelope)
    plaintext = decrypt_json_bytes(
        b64decode(envelope["ciphertext"]),
        key,
        b64decode(envelope["nonce"]),
    )
    data = json.loads(plaintext.decode("utf-8"))
    if "entries" not in data or not isinstance(data["entries"], dict):
        raise ValueError("Vault data is not valid.")
    return data


def save_vault(path: Path, master_password: str, data: dict[str, Any]) -> None:
    envelope = read_envelope(path)
    key = derive_key_from_envelope(master_password, envelope)
    nonce, ciphertext = encrypt_json_bytes(
        json.dumps(data, separators=(",", ":"), sort_keys=True).encode("utf-8"),
        key,
    )
    envelope["nonce"] = b64encode(nonce)
    envelope["ciphertext"] = b64encode(ciphertext)
    write_envelope(path, envelope)


def rewrite_vault_with_new_password(
    path: Path,
    old_master_password: str,
    new_master_password: str,
) -> None:
    data = load_vault(path, old_master_password)
    params = KdfParams()
    salt = random_bytes(16)
    key = derive_key(new_master_password, salt, params)
    nonce, ciphertext = encrypt_json_bytes(
        json.dumps(data, separators=(",", ":"), sort_keys=True).encode("utf-8"),
        key,
    )
    envelope = {
        "version": VAULT_VERSION,
        "kdf": "argon2id",
        "kdf_params": asdict(params),
        "salt": b64encode(salt),
        "nonce": b64encode(nonce),
        "ciphertext": b64encode(ciphertext),
    }
    write_envelope(path, envelope)


def derive_key_from_envelope(master_password: str, envelope: dict[str, Any]) -> bytes:
    if envelope.get("version") != VAULT_VERSION:
        raise ValueError(f"Unsupported vault version: {envelope.get('version')}")
    if envelope.get("kdf") != "argon2id":
        raise ValueError(f"Unsupported KDF: {envelope.get('kdf')}")

    raw_params = envelope["kdf_params"]
    params = KdfParams(
        memory_cost_kib=int(raw_params["memory_cost_kib"]),
        time_cost=int(raw_params["time_cost"]),
        parallelism=int(raw_params["parallelism"]),
        hash_len=int(raw_params["hash_len"]),
    )
    return derive_key(master_password, b64decode(envelope["salt"]), params)


def read_envelope(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"Vault does not exist: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def write_envelope(path: Path, envelope: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(envelope, indent=2, sort_keys=True), encoding="utf-8")

