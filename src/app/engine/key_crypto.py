from __future__ import annotations

import base64
import json
import os
from typing import Any

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

from app.config import KEY_FORMAT

ITERATIONS = 200_000


class KeyPasswordError(ValueError):
    pass


def _derive_key(password: str, salt: bytes) -> bytes:
    if not password:
        password = "123456"
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=ITERATIONS,
    )
    return kdf.derive(password.encode("utf-8"))


def encrypt_key_payload(payload: dict[str, Any], password: str) -> bytes:
    salt = os.urandom(16)
    nonce = os.urandom(12)
    key = _derive_key(password, salt)
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    cipher = AESGCM(key).encrypt(nonce, data, None)
    envelope = {
        "format": KEY_FORMAT,
        "kdf": "PBKDF2-SHA256",
        "iterations": ITERATIONS,
        "salt": base64.b64encode(salt).decode("ascii"),
        "nonce": base64.b64encode(nonce).decode("ascii"),
        "ciphertext": base64.b64encode(cipher).decode("ascii"),
    }
    return json.dumps(envelope, ensure_ascii=False, indent=2).encode("utf-8")


def decrypt_key_payload(blob: bytes, password: str) -> dict[str, Any]:
    try:
        envelope = json.loads(blob.decode("utf-8"))
        if envelope.get("format") != KEY_FORMAT:
            raise KeyPasswordError("Key 文件格式不正确或版本不支持")
        salt = base64.b64decode(envelope["salt"])
        nonce = base64.b64decode(envelope["nonce"])
        cipher = base64.b64decode(envelope["ciphertext"])
        key = _derive_key(password, salt)
        plain = AESGCM(key).decrypt(nonce, cipher, None)
        return json.loads(plain.decode("utf-8"))
    except InvalidTag as exc:
        raise KeyPasswordError("Key 密码错误，无法解密") from exc
    except KeyPasswordError:
        raise
    except Exception as exc:
        raise KeyPasswordError("Key 文件损坏或格式不正确") from exc
