"""Create a source/evidence delivery without tools, builds, runtime data or secrets."""

import hashlib
import json
import re
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SKIP = {".tools", ".runtime", ".secrets", ".git", "bin", "obj", "__pycache__", "output"}


def main():
    output = ROOT / "output"
    output.mkdir(exist_ok=True)
    files = sorted(
        p
        for p in ROOT.rglob("*")
        if p.is_file()
        and not any(part in SKIP for part in p.relative_to(ROOT).parts)
        and p.suffix.lower() not in {".zip", ".key", ".pfx", ".pyc"}
        and p.name not in {".env"}
    )
    # Historical media are immutable evidence. Package English UI captures from
    # successful runs only; retain other observations in the workspace.
    readiness = ROOT / "evidence/final/final-readiness.json"
    current_mode = (
        json.loads(readiness.read_text(encoding="utf-8")).get("ui_mode")
        if readiness.exists()
        else None
    )

    def current_screenshot(path):
        if "evidence" not in path.parts or path.suffix.lower() not in {".png", ".webm"}:
            return True
        report = path.parent / "browser.json"
        if not report.exists():
            return False
        result = json.loads(report.read_text(encoding="utf-8"))
        return (
            result.get("ui_language") == "en"
            and (current_mode is None or result.get("ui_mode") == current_mode)
            and result.get("failure") is None
            and bool(result.get("tests"))
            and all(test.get("status") == "passed" for test in result["tests"])
        )

    files = [path for path in files if current_screenshot(path)]
    credentials = json.loads(
        (ROOT / ".secrets/credentials.json").read_text(encoding="utf-8-sig")
    )
    sensitive = [
        credentials["OperatorPassword"],
        credentials["OperatorPasswordHash"],
        credentials["DatabasePassword"],
        credentials["Backend"]["Password"],
    ]
    sensitive += [d["Password"] for d in credentials["Devices"]]
    patterns = [s.encode() for s in sensitive]
    manifest = []
    for path in files:
        data = path.read_bytes()
        if any(value in data for value in patterns) or re.search(
            rb"(?m)^-----BEGIN (?:RSA |EC )?PRIVATE KEY-----\r?$", data
        ):
            raise RuntimeError(
                f"Refusing export: sensitive content in {path.relative_to(ROOT)}"
            )
        manifest.append(
            {
                "path": path.relative_to(ROOT).as_posix(),
                "bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
            }
        )
    manifest_path = output / "source-manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "files": manifest,
                "secret_scan": "passed; generated credentials/private keys excluded",
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    archive = output / "Iaq_Role1_Role4_Source.zip"
    with zipfile.ZipFile(
        archive, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6
    ) as bundle:
        for path in files:
            bundle.write(path, path.relative_to(ROOT).as_posix())
        bundle.write(manifest_path, "source-manifest.json")
    with zipfile.ZipFile(archive) as bundle:
        assert bundle.testzip() is None
        assert not any(
            any(part in SKIP for part in Path(name).parts) for name in bundle.namelist()
        )
    print(
        json.dumps(
            {
                "archive": str(archive),
                "source_files": len(files),
                "archive_bytes": archive.stat().st_size,
                "sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
                "secret_scan": "passed",
            }
        )
    )


if __name__ == "__main__":
    main()
