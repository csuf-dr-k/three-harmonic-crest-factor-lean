"""Compare reproduced Lean statements and axioms to the published audit."""
import datetime as dt
import hashlib
import json
import socket
import subprocess
import sys
from pathlib import Path

out, mode = Path(sys.argv[1]), sys.argv[2]
prior = json.loads(Path("verification/result.json").read_text())
current = json.loads((out / "audit-report.json").read_text())
expected = prior["declarations"]
actual = [{"file": target["file"], "name": decl["name"],
           "statement": decl["check_output"], "axioms": sorted(decl["axioms"])}
          for target in current["targets"] for decl in target["declarations"]]
if not current["pass"] or expected != actual:
    sys.exit("FAIL: reproduced declaration statements or axioms differ from the published record")
subprocess.run(["sha256sum", "--strict", "--quiet", "-c", "SHA256SUMS"], check=True)
commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True)
with Path("SHA256SUMS").open("rb") as source:
    manifest = hashlib.file_digest(source, "sha256").hexdigest()
receipt = {"commit": commit.stdout.strip() if commit.returncode == 0 else None,
           "sha256sums": manifest, "offline": bool(mode),
           "verified_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "pass": True}
if sys.argv[3:] == ["--record-verifier-host"]:
    receipt["machine"] = socket.gethostname()
(out / "verification-receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
