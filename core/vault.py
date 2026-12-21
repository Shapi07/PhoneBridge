import os
import secrets
import time
from pathlib import Path

from argon2.low_level import Type, hash_secret_raw
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from core.security import safe


class Vault:
    def __init__(self, root: Path):
        self.root = root
        if root.is_symlink() or root.is_junction():
            raise ValueError("Unsafe vault location")
        root.mkdir(parents=True, exist_ok=True)
        self.config = root / "vault.v1"
        self.lock()

    def lock(self):
        self._key = None
        self.deadline = 0

    def key(self):
        if time.monotonic() >= self.deadline:
            self.lock()
            raise PermissionError("Vault locked")
        return self._key

    def unlock(self, password: str):
        self.lock()
        existing = self.config.exists()
        if existing:
            data = self.config.read_bytes()
            salt = data[:16]
        else:
            if len(password) < 12:
                raise ValueError("Minimum 12 characters")
            if any(self.root.iterdir()):
                raise ValueError("Missing vault metadata")
            salt = os.urandom(16)
        key = hash_secret_raw(password.encode(), salt, 3, 65536, 2, 32, Type.ID)
        if existing:
            AESGCM(key).decrypt(data[16:28], data[28:], b"PhoneBridge Vault v1")
        else:
            nonce = os.urandom(12)
            with self.config.open("xb") as f:
                f.write(
                    salt
                    + nonce
                    + AESGCM(key).encrypt(nonce, b"", b"PhoneBridge Vault v1")
                )
        self._key = key
        self.deadline = time.monotonic() + 300

    def header(self, f, item):
        length = int.from_bytes(f.read(2), "big")
        if not 28 <= length <= 1024:
            raise ValueError("Invalid metadata")
        header = f.read(length)
        name = AESGCM(self.key()).decrypt(header[:12], header[12:], item.encode())
        return safe(name.decode()), header

    def entries(self):
        self.key()
        rows = []
        for p in self.root.glob("*.pbv"):
            with p.open("rb") as f:
                rows.append((p.name, self.header(f, p.name)[0]))
        return sorted(rows, key=lambda x: x[1])

    def add(self, p: Path):
        key = self.key()
        item = secrets.token_hex(16) + ".pbv"
        n = os.urandom(12)
        header = n + AESGCM(key).encrypt(n, safe(p.name).encode(), item.encode())
        nonce = os.urandom(12)
        enc = Cipher(algorithms.AES(key), modes.GCM(nonce)).encryptor()
        enc.authenticate_additional_data(header)
        temp = self.root / (item + ".part")
        try:
            with p.open("rb") as src, temp.open("xb") as out:
                out.write(len(header).to_bytes(2, "big") + header + nonce)
                while block := src.read(1048576):
                    self.key()
                    out.write(enc.update(block))
                out.write(enc.finalize() + enc.tag)
            temp.rename(self.root / item)
        finally:
            temp.unlink(missing_ok=True)
        return item

    def export(self, item: str, dest: Path):
        if not item.endswith(".pbv") or dest.resolve().is_relative_to(
            self.root.resolve()
        ):
            raise ValueError("Invalid destination")
        with (self.root / safe(item)).open("rb") as src:
            _, header = self.header(src, item)
            nonce = src.read(12)
            start = src.tell()
            length = src.seek(-16, 2) - start
            if length < 0:
                raise ValueError("Truncated file")
            tag = src.read(16)

            # Verify before creating any plaintext output, then authenticate again during export.
            def decrypt(out=None):
                dec = Cipher(
                    algorithms.AES(self.key()), modes.GCM(nonce, tag)
                ).decryptor()
                dec.authenticate_additional_data(header)
                src.seek(start)
                left = length
                while left:
                    self.key()
                    chunk = src.read(min(1048576, left))
                    if not chunk:
                        raise ValueError("Truncated file")
                    left -= len(chunk)
                    data = dec.update(chunk)
                    if out:
                        out.write(data)
                dec.finalize()

            decrypt()
            with dest.open("xb") as out:
                try:
                    decrypt(out)
                except BaseException:
                    out.close()
                    dest.unlink(missing_ok=True)
                    raise
