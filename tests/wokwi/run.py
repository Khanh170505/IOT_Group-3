"""Build a clean, disposable Wokwi CI image without the local MQTT password."""

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def check_serial(name, output):
    if name == "queue.yaml":
        drops = re.findall(r"overflow_drop dropped=room-01-[0-9A-F]+-(\d+)", output)
        if list(map(int, drops)) != [1, 2, 3, 4, 5]:
            raise ValueError("Expected the five oldest reports to be discarded")
    else:
        samples = re.findall(r"\[(\d+)ms\] boot=(\w+) .*? disc=0 sampled", output)
        if len(samples) != 2 or samples[0][1] != samples[1][1]:
            raise ValueError("Expected two scheduled samples from one boot")
        delta = int(samples[1][0]) - int(samples[0][0])
        print(f"Offline acquisition interval: {delta} ms")
        # Allow up to 100 ms for loop scheduling in this disconnected fixture.
        if not 60000 <= delta <= 60100:
            raise ValueError("Unexpected offline acquisition interval")
        reset = re.findall(r"boot=(\w+) .*? q=0 disc=0 mqtt_connect_fail", output)
        if not reset or reset[-1] == samples[0][1]:
            raise ValueError("Expected a fresh boot and empty queue")


root = Path(__file__).resolve().parents[2]
cli = root / ".tools/wokwi-cli.exe"
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--build-only", action="store_true", help="Skip cloud simulation")
args = parser.parse_args()
if not args.build_only and not os.environ.get("WOKWI_CLI_TOKEN"):
    sys.exit("Set WOKWI_CLI_TOKEN before running this check.")

# Copy only the source and manifest files. Never reuse a private .pio build.
with tempfile.TemporaryDirectory(dir=root / ".tools") as work:
    project = Path(work)
    firmware = root / "firmware"
    for name in ("diagram.json", "platformio.ini", "src/main.cpp"):
        (project / name).parent.mkdir(exist_ok=True)
        shutil.copyfile(firmware / name, project / name)
    config = (firmware / "wokwi.toml").read_text()
    # Only the BIN is required for these serial checks.
    (project / "wokwi.toml").write_text(
        "".join(
            line for line in config.splitlines(True) if not line.startswith("elf =")
        )
    )
    (project / "include").mkdir()
    template = (firmware / "include/secrets.h.example").read_text(encoding="utf-8")
    if 'MQTT_PASS = "REPLACE_WITH_YOUR_DEVICE_PASSWORD";' not in template:
        sys.exit("Expected a placeholder MQTT password.")
    ca = (root / ".secrets/ca.crt").read_text(encoding="ascii")
    if "PRIVATE KEY" in ca or not ca.startswith("-----BEGIN CERTIFICATE-----"):
        sys.exit("Expected a public CA certificate.")
    header = template.replace("MQTT_PORT = 8883;", "MQTT_PORT = 28883;")
    (project / "include/secrets.h").write_text(
        header.split("-----BEGIN CERTIFICATE-----")[0] + ca.rstrip() + '\n)EOF";\n',
        encoding="utf-8",
    )
    subprocess.run(
        [sys.executable, "-m", "platformio", "run", "-j", "4"],
        cwd=project,
        check=True,
        env={k: v for k, v in os.environ.items() if k != "WOKWI_CLI_TOKEN"},
    )
    if args.build_only:
        sys.exit(0)
    for name, timeout in (("queue.yaml", "25000"), ("cadence.yaml", "175000")):
        shutil.copyfile(Path(__file__).with_name(name), project / name)
        result = subprocess.run(
            [cli, ".", "--scenario", name, "--timeout", timeout],
            cwd=project,
            check=False,
            timeout=600,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        print(result.stdout)
        result.check_returncode()
        check_serial(name, result.stdout)
