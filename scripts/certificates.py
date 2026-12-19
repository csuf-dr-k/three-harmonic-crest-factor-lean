#!/usr/bin/env python3
"""Verify and regenerate a declared certificate tree from exact local inputs."""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path, PurePosixPath


def digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def local_path(root, name):
    rel = PurePosixPath(name)
    if (not name or rel.is_absolute() or any(p in ("", ".", "..") for p in name.split("/"))
            or "\\" in name or any(ord(c) < 32 for c in name)):
        raise ValueError(f"Invalid relative path: {name!r}")
    path = root
    for part in rel.parts:
        path /= part
        if path.is_symlink():
            raise ValueError(f"Symbolic link in path: {path}")
    return path


def file_hashes(root, directory):
    if not directory.is_dir():
        raise ValueError(f"Certificate directory is missing: {directory}")
    paths = sorted(directory.rglob("*"))
    if any(p.is_symlink() or not (p.is_file() or p.is_dir()) for p in paths):
        raise ValueError("Certificate tree must contain only regular files and directories")
    result = {p.relative_to(root).as_posix(): digest(p) for p in paths if p.is_file()}
    if not result:
        raise ValueError("Certificate tree is empty")
    return result


def recipe(root, path):
    spec = json.loads(path.read_text())
    output = local_path(root, spec["output"])
    if output != path.parent / "generated":
        raise ValueError("The certificate output must be the generated/ directory next to the recipe")
    if not spec["inputs"] or len(set(spec["inputs"])) != len(spec["inputs"]):
        raise ValueError("List each generator input once, including the generator itself")
    for name in spec["inputs"]:
        source = local_path(root, name)
        if source.is_relative_to(output) or not source.is_file():
            raise ValueError(f"Missing or generated recipe input: {name}")
    if (not spec["command"] or not isinstance(spec["command"], list)
            or not all(isinstance(arg, str) for arg in spec["command"])):
        raise ValueError("The generation command must be a nonempty argument array")
    return spec, output


def inputs(root, spec):
    return {name: digest(local_path(root, name)) for name in spec["inputs"]}


def verified_recipe(root, path):
    spec, output = recipe(root, path)
    if inputs(root, spec) != spec.get("input_sha256"):
        raise ValueError("Generator inputs differ from the sealed certificate manifest")
    if file_hashes(root, output) != spec.get("output_sha256"):
        raise ValueError("Certificate bytes differ from the sealed certificate manifest")
    return spec


def seal(root, path):
    spec, output = recipe(root, path)
    spec["input_sha256"] = inputs(root, spec)
    spec["output_sha256"] = file_hashes(root, output)
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as out:
        out_path = Path(out.name)
        try:
            json.dump(spec, out, indent=2, sort_keys=True)
            out.write("\n")
            out.flush()
            os.fsync(out.fileno())
            os.replace(out_path, path)
        finally:
            out_path.unlink(missing_ok=True)


def reproduce(root, path):
    spec, output = recipe(root, path)
    if inputs(root, spec) != spec.get("input_sha256") or not spec.get("output_sha256"):
        raise ValueError("Seal the certificate recipe and restore its exact inputs first")
    # Generate in a fresh tree containing only declared inputs. An existing
    # output is never replaced or trusted without matching the sealed hashes.
    with tempfile.TemporaryDirectory(prefix=".regenerate-", dir=path.parent) as tmp:
        scratch = Path(tmp)
        for name in spec["inputs"]:
            dest = local_path(scratch, name)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(root / name, dest)
        staged = local_path(scratch, spec["output"])
        staged.mkdir(parents=True)
        subprocess.run(spec["command"], cwd=scratch, check=True, stdin=subprocess.DEVNULL)
        if file_hashes(scratch, staged) != spec["output_sha256"]:
            raise ValueError("Regenerated certificate differs from the sealed output")
        if output.exists():
            verified_recipe(root, path)
        else:
            os.rename(staged, output)
    print("PASS: reproduced exact certificate hashes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["seal", "verify", "reproduce"])
    parser.add_argument("recipe")
    args = parser.parse_args()
    try:
        root = Path.cwd()
        {"seal": seal, "verify": verified_recipe, "reproduce": reproduce}[args.action](
            root, local_path(root, args.recipe))
    except (OSError, KeyError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Certificate verification failed: {exc}\n")
