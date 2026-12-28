import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for number in range(1, 5):
    sys.path.insert(0, str(ROOT / "vendor" / f"hw{number}"))

import ir
from sema.project import check_project


def compile_ir(text, optimize=True):
    return ir.compile_program(text, ir.ALL_PASSES if optimize else [], checker=check_project)
