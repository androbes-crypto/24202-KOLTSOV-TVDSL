from .gen import CompileError, generate, check
from .opt import ALL_PASSES, optimize, parse_passes


def compile_program(source, passes, checker=check):
    result = []
    for f in generate(source, checker):
        after, stats = optimize(f, passes)
        result.append((f, after, stats))
    return result


__all__ = ["ALL_PASSES", "CompileError", "compile_program", "generate", "optimize", "parse_passes"]
