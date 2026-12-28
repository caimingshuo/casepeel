"""Load explicitly requested, trusted Python source files."""

import inspect
import os
import re
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path
from types import ModuleType
from uuid import uuid4


def split_target(spec):
    filename, sep, name = spec.rpartition(":")
    if not sep or not name.isidentifier() or not filename.endswith(".py"):
        raise ValueError(f"expected path.py:function, got {spec!r}")
    path = Path(filename).resolve(strict=True)
    return path, name


def read_revision(path, revision):
    if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_./~^-]*", revision):
        raise ValueError("expected a Git revision or path.py:function")

    def git(*args):
        result = subprocess.run(
            ["git", "-C", str(path.parent), *args], capture_output=True, check=False
        )
        if result.returncode:
            raise ValueError(result.stderr.decode(errors="replace").strip() or "Git failed")
        return result.stdout

    root = Path(os.fsdecode(git("rev-parse", "--show-toplevel").rstrip(b"\n"))).resolve()
    relative = path.relative_to(root).as_posix()
    return git("show", f"{revision}:{relative}")


@contextmanager
def load_function(path, name, revision=None):
    source = read_revision(path, revision) if revision else path.read_bytes()
    module = ModuleType("_casepeel_" + uuid4().hex)
    module.__file__ = str(path)
    sys.modules[module.__name__] = module
    saved = sys.path[:]
    sys.path.insert(0, str(path.parent))
    try:
        exec(compile(source, str(path), "exec"), module.__dict__)
        func = getattr(module, name, None)
        if not callable(func) or inspect.iscoroutinefunction(func):
            raise ValueError(f"{path.name}:{name} must be a synchronous function")
        yield func
    finally:
        sys.path[:] = saved
        sys.modules.pop(module.__name__, None)
