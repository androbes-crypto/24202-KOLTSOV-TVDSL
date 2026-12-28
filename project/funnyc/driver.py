import os
import re
import subprocess
from pathlib import Path

from . import ROOT, compile_ir
from .codegen import generate

OUT = ROOT / "build" / "out"
RUNTIME = ROOT / "build" / "runtime"


def compile_file(path, out=OUT, optimize=True):
    path = Path(path)
    name = path.stem
    if not re.fullmatch("[A-Za-z_][A-Za-z0-9_]*", name) or name in ("Run", "ImmutableIntArray"):
        raise ValueError(f"invalid or reserved class name: {name}")
    functions = [after for _, after, _ in compile_ir(path.read_text(encoding="utf-8"), optimize)]
    data = generate(name, functions)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    target = out / (name + ".class")
    target.write_bytes(data)
    return target


def runtime():
    sources = sorted((ROOT / "runtime").glob("*.java"))
    if any(not (RUNTIME / (p.stem + ".class")).exists() or
           (RUNTIME / (p.stem + ".class")).stat().st_mtime < p.stat().st_mtime for p in sources):
        RUNTIME.mkdir(parents=True, exist_ok=True)
        subprocess.run(["javac", "-d", RUNTIME, *sources], check=True)


def run(target, func, args):
    runtime()
    cp = os.pathsep.join([str(RUNTIME), str(target.parent)])
    return subprocess.run(["java", "-Xverify:all", "-cp", cp, "Run", target.stem, func, *args],
                          capture_output=True, text=True, timeout=15)
