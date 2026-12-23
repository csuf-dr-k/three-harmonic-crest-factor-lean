#!/usr/bin/env python3
"""Check archived Lean targets: pinned dependencies, statements and axioms.

Uses only the Python standard library.
Run from the Lean project root (the directory containing lake-manifest.json):

  python3 scripts/verify_targets.py deps  --manifest lake-manifest.json [--json OUT]
  python3 scripts/verify_targets.py build --targets verification/targets.json
  python3 scripts/verify_targets.py audit --targets verification/targets.json --out DIR

`audit` never modifies a source file. For each target it compiles a temporary
copy (inside DIR) with appended `#check @Name` and `#print axioms Name`
commands, captures the complete Lean output, the exit status, the wall time and
the peak resident set size of the Lean process tree, and compares every
principal declaration's transitive axioms with its exact allowlist. Any Lean
error, warning, missing report, forbidden axiom or unexpected axiom is a FAIL.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import secrets
import shutil
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

STANDARD_AXIOMS = ("propext", "Classical.choice", "Quot.sound")
DEFAULT_FORBIDDEN = ("sorryAx", "Lean.ofReduceBool", "Lean.trustCompiler")
DECL_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_'.]*$")
LIB_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def utcnow() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def fail(msg: str, code: int = 1):
    print(f"FAIL: {msg}", flush=True)
    raise SystemExit(code)


def inside_root(rel: str) -> Path:
    """Resolve a project-relative path; reject escapes and symlinks."""
    if not rel or rel.startswith("/") or "\\" in rel or any(p in ("", ".", "..") for p in rel.split("/")):
        fail(f"unsafe path in targets file: {rel!r}", 2)
    root = Path.cwd().resolve()
    p = root / rel
    cur = root
    for part in rel.split("/"):
        cur = cur / part
        if cur.is_symlink():
            fail(f"symlink not allowed: {rel}", 2)
    rp = p.resolve()
    if root not in rp.parents:
        fail(f"path escapes project root: {rel}", 2)
    return rp


def load_targets(path: str) -> dict:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("schema") != "research-private-archive/verify-targets-v1":
        fail("unexpected verify-targets schema", 2)
    for lib in data.get("lean_libs", []):
        if not LIB_RE.fullmatch(lib):
            fail(f"invalid library name {lib!r}", 2)
    if not data.get("targets"):
        fail("no targets listed", 2)
    for t in data["targets"]:
        if not t.get("declarations"):
            fail(f"target without declarations: {t.get('file')}", 2)
        for d in t["declarations"]:
            if not DECL_RE.fullmatch(d.get("name", "")):
                fail(f"invalid declaration name {d.get('name')!r}", 2)
    return data


def run_measured(cmd: list[str], log_path: Path, timeout: int) -> dict:
    """Run cmd with stdout+stderr to log_path; return exit, wall, peak RSS."""
    start_utc = utcnow()
    t0 = time.monotonic()
    timed_out = False
    with log_path.open("wb") as out:
        proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT,
                                start_new_session=True)

        def on_timeout():
            nonlocal timed_out
            timed_out = True
            try:
                os.killpg(proc.pid, signal.SIGTERM)
                time.sleep(3)
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass

        timer = threading.Timer(timeout, on_timeout)
        timer.start()
        try:
            _, status, usage = os.wait4(proc.pid, 0)
        finally:
            timer.cancel()
        proc.returncode = os.waitstatus_to_exitcode(status)
    return {
        "command": cmd,
        "start_utc": start_utc,
        "end_utc": utcnow(),
        "wall_seconds": round(time.monotonic() - t0, 2),
        "exit_status": 124 if timed_out else proc.returncode,
        "timed_out": timed_out,
        # Linux reports ru_maxrss in KiB: the largest single process in the tree.
        "peak_process_rss_kib": usage.ru_maxrss,
    }


def cmd_deps(a) -> int:
    manifest = json.loads(Path(a.manifest).read_text(encoding="utf-8"))
    pkg_dir = Path(manifest.get("packagesDir", ".lake/packages"))
    packages = manifest.get("packages", [])
    if not packages:
        fail("lake-manifest.json lists no packages")
    results, ok = [], True
    for pkg in packages:
        name, expected = pkg.get("name"), pkg.get("rev")
        d = pkg_dir / name
        try:
            actual = subprocess.run(["git", "-C", str(d), "rev-parse", "HEAD"], check=True,
                                    capture_output=True, text=True).stdout.strip()
        except (subprocess.CalledProcessError, FileNotFoundError):
            actual = None
        lic = None
        for cand in ("LICENSE", "LICENSE.md", "LICENSE.txt", "COPYING"):
            if (d / cand).is_file():
                first = [ln.strip() for ln in (d / cand).read_text(errors="replace").splitlines() if ln.strip()]
                lic = {"file": cand, "first_line": first[0] if first else ""}
                break
        tracked_clean = actual is not None and not subprocess.run(
            ["git", "-C", str(d), "status", "--porcelain", "--untracked-files=no"],
            check=True, capture_output=True, text=True,
        ).stdout.strip()
        good = actual == expected and tracked_clean
        ok &= good
        results.append({"name": name, "url": pkg.get("url"), "pinned_rev": expected,
                        "actual_rev": actual, "match": good, "license_file": lic})
        print(f"{'PASS' if good else 'FAIL'}: {name} pinned {expected} actual {actual}", flush=True)
    if a.json:
        Path(a.json).write_text(json.dumps({"packages": results, "all_match": ok}, indent=2) + "\n")
    if not ok:
        fail("dependency revisions differ from lake-manifest.json")
    print(f"PASS: all {len(results)} pinned packages match lake-manifest.json")
    return 0


def cmd_build(a) -> int:
    data = load_targets(a.targets)
    libs = data.get("lean_libs", [])
    if not libs:
        print("PASS: no certificate libraries to build")
        return 0
    for lib in libs:
        print(f"=== lake build {lib}", flush=True)
        rc = subprocess.run(["lake", "build", lib], stdin=subprocess.DEVNULL).returncode
        if rc != 0:
            fail(f"lake build {lib} exited {rc}")
    print(f"PASS: built {len(libs)} librar{'y' if len(libs) == 1 else 'ies'}")
    return 0


def parse_axiom_report(name: str, text: str):
    """Return (axioms list | None, raw report text)."""
    q = re.escape(name)
    value = text.strip()
    m = re.fullmatch(rf"'{q}' does not depend on any axioms", value)
    if m:
        return [], m.group(0)
    m = re.fullmatch(rf"'{q}' depends on axioms:\s*\[(.*?)\]", value, re.S)
    if not m:
        return None, ""
    items = [x.strip() for x in m.group(1).replace("\n", " ").split(",") if x.strip()]
    return items, m.group(0)


def cmd_audit(a) -> int:
    data = load_targets(a.targets)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    tmp = out / "tmp"
    tmp.mkdir(exist_ok=True)
    forbidden = set(data.get("forbidden_axioms", DEFAULT_FORBIDDEN)) | set(DEFAULT_FORBIDDEN)
    report = {"schema": "research-private-archive/audit-report-v1", "started_utc": utcnow(),
              "cwd_note": "commands run from the Lean project root", "targets": [], "pass": False}
    statements, axioms_log, all_ok = [], [], True
    for idx, target in enumerate(data["targets"], 1):
        src = inside_root(target["file"])
        if not src.is_file() or src.suffix != ".lean":
            fail(f"target is not a Lean file: {target['file']}", 2)
        before = sha256_file(src)
        copy = tmp / f"target-{idx:03d}.lean"
        mark = "@@RPA-" + secrets.token_hex(12)
        appended = ["", "", "-- Verification commands appended to a temporary source copy.",
                    "set_option pp.deepTerms true", "set_option pp.proofs false"]
        for d in target["declarations"]:
            n = d["name"]
            appended += [f'#print "{mark}:CHECK:{n}"', f"#check @{n}",
                         f'#print "{mark}:AXIOMS:{n}"', f"#print axioms {n}",
                         f'#print "{mark}:END:{n}"']
        with copy.open("wb") as destination, src.open("rb") as source:
            shutil.copyfileobj(source, destination)
            destination.write(("\n".join(appended) + "\n").encode("utf-8"))
        log = out / f"target-{idx:03d}.log"
        cmd = ["lake", "env", "lean", str(copy)]
        print(f"=== [{idx}] {target['file']}", flush=True)
        run = run_measured(cmd, log, a.timeout)
        copy.unlink(missing_ok=True)
        text = log.read_text(encoding="utf-8", errors="replace")
        after = sha256_file(src)
        errors = [ln for ln in text.splitlines() if re.search(r"(^|:\s?)error:", ln)]
        warnings = [ln for ln in text.splitlines() if re.search(r"(^|:\s?)warning:", ln)]
        t_ok = run["exit_status"] == 0 and not errors and not warnings and before == after
        decls = []
        for d in target["declarations"]:
            n = d["name"]
            allowed = set(d.get("allowed_axioms", STANDARD_AXIOMS))
            required = set(d.get("required_axioms", []))
            segs = re.findall(
                rf"^{mark}:CHECK:{re.escape(n)}$\n(.*?)^{mark}:AXIOMS:{re.escape(n)}$\n"
                rf"(.*?)^{mark}:END:{re.escape(n)}$", text, re.S | re.M)
            seg = segs[0] if len(segs) == 1 else None
            check_out = seg[0].strip() if seg else ""
            ax, raw = parse_axiom_report(n, seg[1]) if seg else (None, "")
            problems = []
            if not seg:
                problems.append("missing #check/#print axioms output")
            if ax is None:
                problems.append("missing axiom report")
            else:
                actual = set(ax)
                if actual & forbidden:
                    problems.append(f"forbidden axioms {sorted(actual & forbidden)}")
                if actual - allowed:
                    problems.append(f"unexpected axioms {sorted(actual - allowed)}")
                if required - actual:
                    problems.append(f"required external axioms absent {sorted(required - actual)}")
            if not check_out:
                problems.append("empty #check output")
            d_ok = not problems and t_ok
            all_ok &= d_ok
            decls.append({"name": n, "allowed_axioms": sorted(allowed), "required_axioms": sorted(required),
                          "axioms": ax, "check_output": check_out, "axiom_report": raw,
                          "problems": problems, "pass": d_ok})
            statements.append(f"-- {n} ({target['file']})\n{check_out}\n")
            axioms_log.append(f"-- {n} ({target['file']})\n{raw or 'MISSING'}\n")
            print(f"{'PASS' if d_ok else 'FAIL'}: {n} axioms={ax} {'; '.join(problems)}", flush=True)
        all_ok &= t_ok
        if errors:
            print(f"FAIL: {len(errors)} Lean error line(s) in {log}", flush=True)
        if warnings:
            print(f"FAIL: {len(warnings)} Lean warning line(s) in {log} (zero-warning policy)", flush=True)
        if before != after:
            print(f"FAIL: source changed during audit: {target['file']}", flush=True)
        report["targets"].append({"file": target["file"], "sha256_before": before, "sha256_after": after,
                                  "log": log.name, "run": run, "error_lines": errors[:50],
                                  "warning_lines": warnings[:50], "declarations": decls, "pass": t_ok})
    report["finished_utc"] = utcnow()
    report["pass"] = all_ok
    (out / "audit-report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (out / "statements.log").write_text("\n".join(statements), encoding="utf-8")
    (out / "axioms.log").write_text("\n".join(axioms_log), encoding="utf-8")
    if not all_ok:
        fail("statement/axiom audit did not pass (see audit-report.json)")
    n = sum(len(t["declarations"]) for t in data["targets"])
    print(f"PASS: {n} declaration(s) elaborated; axioms within exact allowlists")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("deps")
    d.add_argument("--manifest", default="lake-manifest.json")
    d.add_argument("--json")
    d.set_defaults(func=cmd_deps)
    b = sub.add_parser("build")
    b.add_argument("--targets", required=True)
    b.set_defaults(func=cmd_build)
    au = sub.add_parser("audit")
    au.add_argument("--targets", required=True)
    au.add_argument("--out", required=True)
    au.add_argument("--timeout", type=int, default=6 * 3600)
    au.set_defaults(func=cmd_audit)
    a = p.parse_args()
    return a.func(a)


if __name__ == "__main__":
    sys.exit(main())
