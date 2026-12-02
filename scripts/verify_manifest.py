"""Re-check provenance manifests: input hash, script hash, every output hash, and the chain between stages.

Run: python scripts/verify_manifest.py                       # all manifests in metadata/
     python scripts/verify_manifest.py metadata/preprocessing_manifest_pp3.json

The chain check confirms that every input a stage recorded is byte-identical to the output recorded by the
stage that produced it, so no stage was run on a stale file.

For Python files edited in the comment cleanup, verify the recorded hash against the original Git blob
and check that the current code differs only in comments or function docstrings.
"""
from __future__ import annotations

import ast
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOOKUP_DIRS = ("data/interim", "data/interim/relevance_audit_pp3", "reports", "scripts")
SOURCE_BEFORE_CLEANUP = "bf14651ccf1c5fee97effe43c6044a0a99e565ef"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def file_matches(path: Path, expected: str, text: bool = False) -> bool:
    """Whether a file matches its recorded hash."""
    data = path.read_bytes()
    return sha256(data) == expected or (text and sha256(data.replace(b"\r\n", b"\n")) == expected)


def python_structure(source: bytes) -> str:
    """Keep module help and type comments when comparing executable code."""
    tree = ast.parse(source, type_comments=True)
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and ast.get_docstring(node) is not None:
            node.body.pop(0)
    return ast.dump(tree)


def source_matches(path: Path, expected: str) -> bool:
    if file_matches(path, expected, text=True):
        return True
    if path.suffix != ".py":
        return False

    name = path.relative_to(ROOT).as_posix()
    try:
        original = subprocess.check_output(
            ["git", "show", f"{SOURCE_BEFORE_CLEANUP}:{name}"], cwd=ROOT, stderr=subprocess.DEVNULL,
        )
        lf = original.replace(b"\r\n", b"\n")
        if expected not in (sha256(lf), sha256(lf.replace(b"\n", b"\r\n"))):
            return False
        return python_structure(path.read_bytes()) == python_structure(original)
    except (OSError, SyntaxError, subprocess.CalledProcessError):
        return False


def locate(name: str) -> Path | None:
    """Find a file named in a manifest."""
    if (ROOT / name).exists():
        return ROOT / name
    for folder in LOOKUP_DIRS:
        if (ROOT / folder / name).exists():
            return ROOT / folder / name
    return None


def check(manifest_path: Path) -> list[str]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    problems: list[str] = []
    checks: list[tuple[str, str, bool, str]] = []
    if "pipeline" in manifest:
        pipe = manifest["pipeline"]
        script = pipe.get("path") or f"preprocessing/{pipe['script']}"
        checks.append(("script", script, True, pipe["script_sha256"]))
        for helper, digest in pipe.get("helpers", {}).items():
            checks.append(("helper", helper, True, digest))
        if "input" in manifest:
            checks.append(("input", f"data/raw/{manifest['input']['file']}", False, manifest["input"]["sha256"]))
        for name, digest in manifest.get("inputs", {}).items():
            checks.append(("input", name, False, digest))
    else:
        checks.append(("script", f"scripts/{manifest['script']}", True, manifest["script_sha256"]))
        for name, digest in manifest["inputs"].items():
            checks.append(("input", name, False, digest))
    for name, digest in manifest["outputs"].items():
        checks.append(("output", name, False, digest))
    for label, name, is_text, expected in checks:
        path = locate(name)
        if path is None:
            problems.append(f"{label} missing: {name}")
        elif not (source_matches(path, expected) if is_text else file_matches(path, expected)):
            problems.append(f"{label} hash differs: {name}")
    return problems


def chain_problems(paths: list[Path]) -> list[str]:
    """Inputs whose recorded hash differs from the hash recorded by the manifest that produced the file."""
    manifests = {p: json.loads(p.read_text(encoding="utf-8")) for p in paths}
    produced = {name: (digest, p.name) for p, m in manifests.items() for name, digest in m["outputs"].items()}
    problems = []
    for p, m in manifests.items():
        for name, digest in m.get("inputs", {}).items():
            if name in produced and produced[name][0] != digest:
                problems.append(f"{p.name}: input {name} differs from the output of {produced[name][1]}")
    return problems


def main() -> int:
    paths = [Path(a).resolve() for a in sys.argv[1:]] or sorted((ROOT / "metadata").glob("*manifest*.json"))
    failed = 0
    for path in paths:
        if "collection" in path.name:
            continue
        problems = check(path)
        print(f"{'OK  ' if not problems else 'FAIL'} {path.relative_to(ROOT).as_posix()}")
        for problem in problems:
            print(f"     - {problem}")
        failed += bool(problems)
    chain = chain_problems([p for p in paths if "collection" not in p.name])
    print(f"{'OK  ' if not chain else 'FAIL'} chain between stages")
    for problem in chain:
        print(f"     - {problem}")
    return 1 if failed or chain else 0


if __name__ == "__main__":
    sys.exit(main())
