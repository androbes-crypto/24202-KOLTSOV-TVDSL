import argparse
import subprocess
import sys
from pathlib import Path

from . import check_project, compile_ir, ir
from .driver import OUT, compile_file, run
from funny import dumps, to_text
from funny.project import parse_project, tokenize
from ir.cfg import build_cfg, cfg_text


def main():
    parser = argparse.ArgumentParser(prog="python3 -m funnyc")
    commands = parser.add_subparsers(dest="cmd", required=True)
    for cmd in ("tokens", "ast", "check", "ir", "compile", "run"):
        sub = commands.add_parser(cmd)
        sub.add_argument("file", type=Path)
        if cmd == "ast":
            sub.add_argument("--json", action="store_true")
        if cmd == "check":
            sub.add_argument("--types", action="store_true")
        if cmd == "ir":
            sub.add_argument("--cfg", action="store_true")
        if cmd in ("ir", "compile", "run"):
            sub.add_argument("--no-opt", action="store_true")
        if cmd in ("compile", "run"):
            sub.add_argument("-o", type=Path, default=OUT)
        if cmd == "run":
            sub.add_argument("func")
            sub.add_argument("args", nargs="*")
    a = parser.parse_args()
    try:
        if a.cmd in ("compile", "run"):
            target = compile_file(a.file, a.o, not a.no_opt)
            if a.cmd == "compile":
                print(target)
                return 0
            result = run(target, a.func, a.args)
            sys.stdout.write(result.stdout)
            sys.stderr.write(result.stderr)
            return result.returncode
        text = a.file.read_text(encoding="utf-8")
        if a.cmd == "ir":
            for before, after, stats in compile_ir(text, not a.no_opt):
                print("TAC", before.text(), sep="\n")
                if not a.no_opt:
                    print("Optimized", after.text(), sep="\n")
                if a.cfg:
                    print(cfg_text(build_cfg(after.body), show_live=True))
            return 0
        result, diagnostics, *extra = {"tokens": tokenize, "ast": parse_project,
                                        "check": check_project}[a.cmd](text)
        if diagnostics:
            raise ir.CompileError(diagnostics)
        if a.cmd == "tokens":
            print(*result, sep="\n")
        elif a.cmd == "ast":
            print(dumps(result) if a.json else to_text(result))
        else:
            if a.types:
                print(*extra[0], sep="\n")
            print("OK")
        return 0
    except ir.CompileError as e:
        for d in e.diagnostics:
            print(f"{a.file}:{d}", file=sys.stderr)
    except (ValueError, OSError, subprocess.SubprocessError) as e:
        print(f"{a.file}: {e}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
