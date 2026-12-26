"""Helpers shared by the tests. Not part of any Exercise; you never need to edit this."""

import ast
import importlib.util
import inspect
import re
import sys
from collections.abc import Callable, Iterable
from pathlib import Path
from types import ModuleType

_LOOP_NODES = (ast.For, ast.AsyncFor, ast.While, ast.ListComp, ast.SetComp, ast.DictComp,
               ast.GeneratorExp)
_LOOP_CALLS = {"map", "filter", "vectorize", "apply_along_axis", "apply_over_axes", "frompyfunc",
               "fromiter"}


def load_solution(test_file: str, name: str = "solution.py") -> ModuleType:
    """Import the `solution.py` that sits next to `test_file`, under a unique module name."""
    path = Path(test_file).resolve().with_name(name)
    module_name = "_solution_" + re.sub(r"\W", "_", str(path.parent))
    spec = importlib.util.spec_from_file_location(module_name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def _tree(obj: ModuleType | Callable) -> ast.AST:
    return ast.parse(inspect.getsource(obj).strip() if not isinstance(obj, ModuleType)
                     else inspect.getsource(obj))


def assert_no_loops(func: Callable) -> None:
    """Fail if `func` uses a Python-level loop: for/while, comprehensions, map/filter,
    np.vectorize and friends."""
    for node in ast.walk(_tree(func)):
        if isinstance(node, _LOOP_NODES):
            raise AssertionError(
                f"{func.__name__} must not use Python loops or comprehensions "
                f"(found `{type(node).__name__}` on line {node.lineno} of the function)")
        if isinstance(node, ast.Call):
            target = node.func
            called = target.attr if isinstance(target, ast.Attribute) else getattr(target, "id", "")
            if called in _LOOP_CALLS:
                raise AssertionError(
                    f"{func.__name__} must not call `{called}` (it loops in Python)")


def assert_not_imported(module: ModuleType, banned: Iterable[str]) -> None:
    """Fail if `module` imports any of `banned` (a module like "scipy" or a dotted name like
    "itertools.batched"), or reaches it through attribute access like `itertools.batched`."""
    banned = set(banned)
    for node in ast.walk(_tree(module)):
        names: list[str] = []
        if isinstance(node, ast.Import):
            names = [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module:
            names = [node.module] + [f"{node.module}.{a.name}" for a in node.names]
        elif isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
            names = [f"{node.value.id}.{node.attr}"]
        for name in names:
            for b in banned:
                if name == b or name.startswith(b + "."):
                    raise AssertionError(f"using `{b}` is not allowed in this Exercise")
