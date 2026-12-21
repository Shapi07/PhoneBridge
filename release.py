"""Package a tested onedir build. Run from the PhoneBridge directory."""

import os
import hashlib
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path


def checksum(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest().upper()


def package():
    root = Path("dist/1.2.1").resolve()
    folder = root / "PhoneBridge"
    archive = root / "PhoneBridge-1.2.1-win64.zip"
    setup = root / "PhoneBridge-Setup-1.2.1.exe"
    if not os.environ.get("REUSE_ZIP"):
        for name in ["README.md", "README.kk.md", "README.ru.md", "LICENSE", "THIRD_PARTY.md"]:
            shutil.copy2(name, folder / name)
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED, compresslevel=3) as z:
            for p in sorted(folder.rglob("*")):
                if p.is_file():
                    z.write(p, p.relative_to(root))
    with zipfile.ZipFile(archive) as z:
        if z.testzip():
            raise RuntimeError("ZIP integrity check failed")
    csc = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    with tempfile.TemporaryDirectory() as tmp:
        constants = Path(tmp) / "Payload.cs"
        constants.write_text(
            'class Payload {public const string Hash="' + checksum(archive) + '";}'
        )
        subprocess.run(
            [
                str(csc),
                "/nologo",
                "/target:winexe",
                "/platform:x64",
                "/codepage:65001",
                "/win32icon:assets/logo/PhoneBridge.ico",
                "/reference:System.IO.Compression.dll",
                "/reference:Microsoft.CSharp.dll",
                f"/out:{setup}",
                f"/resource:{archive},payload.zip",
                "Setup.cs",
                str(constants),
            ],
            check=True,
        )
        result = subprocess.run(
            [setup, "--test-install", tmp], capture_output=True, timeout=180
        )
        if result.returncode:
            raise RuntimeError(result.stderr.decode(errors="replace"))
        installed = Path(tmp) / "1.2.1"
        for p in folder.rglob("*"):
            if p.is_file() and checksum(p) != checksum(
                installed / p.relative_to(folder)
            ):
                raise RuntimeError(p.name)
        subprocess.run(
            [installed / "PhoneBridge.exe", "--smoke"], check=True, timeout=90
        )
    sums = "".join(f"{checksum(p)}  {p.name}\n" for p in [archive, setup])
    (root / "SHA256SUMS.txt").write_text(sums, encoding="ascii")
    print(sums)


if __name__ == "__main__":
    package()
