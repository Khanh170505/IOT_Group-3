"""Package a clean committed tree. Never walk local evidence or runtime state."""

import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SKIP = {".tools", ".runtime", ".secrets", ".git", ".pio", "bin", "obj",
        "__pycache__", "output", "evidence", "node_modules", ".venv"}
PRIVATE = {"secrets.h", "credentials.json", "compose.env", "access.md", "mosquitto.passwd"}


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def local_passwords():
    roots = [ROOT / ".secrets", ROOT / "output/demo/.secrets"]
    for path in (p for root in roots for p in root.rglob("credentials.json")):
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        for key in ("OperatorPassword", "OperatorPasswordHash", "DatabasePassword"):
            yield data[key].encode()
        for account in [data["Backend"], *data["Devices"]]:
            yield account["Password"].encode()


def main():
    if git("status", "--porcelain"):
        raise SystemExit("Commit changes or use a clean checkout before export.")
    revision = git("rev-parse", "HEAD").decode().strip()
    passwords = list(local_passwords())
    files = {}
    with zipfile.ZipFile(io.BytesIO(git("archive", "--format=zip", revision))) as source:
        for entry in source.infolist():
            if entry.is_dir():
                continue
            path = Path(entry.filename.lower())
            data = source.read(entry)
            if (SKIP.intersection(path.parts) or path.name in PRIVATE
                    or path.name.startswith(".env") and path.name != ".env.example"
                    or path.suffix in {".zip", ".key", ".pfx", ".pem", ".crt", ".p12", ".log", ".bin", ".elf"}
                    or any(password in data for password in passwords)
                    or re.search(rb"-----BEGIN [^-]*PRIVATE KEY-----", data)):
                raise SystemExit(f"Refusing sensitive or generated file: {entry.filename}")
            files[entry.filename] = data

    manifest = {
        "revision": revision,
        "status": "provisional simulator source",
        "files": [{"path": name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
                  for name, data in sorted(files.items())],
    }
    files["source-manifest.json"] = json.dumps(manifest, indent=2).encode()
    output = ROOT / "output"
    output.mkdir(exist_ok=True)
    archive = output / f"IAQ-provisional-{revision[:12]}.zip"
    with zipfile.ZipFile(archive, "w") as bundle:
        for name, data in sorted(files.items()):
            info = zipfile.ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            bundle.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(archive) as bundle:
        if bundle.namelist() != sorted(files) or any(bundle.read(k) != v for k, v in files.items()):
            raise RuntimeError("Archive verification failed")
    print(archive.name, len(manifest["files"]), hashlib.sha256(archive.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
